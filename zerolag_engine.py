import sys
import os
import re
import json
import time
import wave
import ctypes
import threading
import subprocess
from datetime import datetime
import tkinter as tk
from tkinter import filedialog
import webview
import keyboard
import psutil
import pyaudiowpatch as pyaudio

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


class SafeWasapiAudioRecorder:
    def __init__(self, game_wav, mic_wav="", audio_mode="Game Audio Only (320k AAC)", mic_muted=False):
        self.game_wav = game_wav
        self.mic_wav = mic_wav
        self.audio_mode = audio_mode
        self.mic_muted = mic_muted
        self.running = False
        self.paused = False
        self.threads = []

    def start(self):
        self.running = True
        t1 = threading.Thread(target=self._record_loopback, daemon=True)
        t1.start()
        self.threads.append(t1)
        if "Mic" in self.audio_mode and self.mic_wav:
            t2 = threading.Thread(target=self._record_mic, daemon=True)
            t2.start()
            self.threads.append(t2)

    def _record_loopback(self):
        p = stream = wf = None
        try:
            p = pyaudio.PyAudio()
            w_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
            spkr = p.get_device_info_by_index(w_info["defaultOutputDevice"])
            if not spkr.get("isLoopbackDevice", False):
                for lb in p.get_loopback_device_info_generator():
                    if spkr["name"] in lb["name"]:
                        spkr = lb
                        break
            rate = int(spkr["defaultSampleRate"])
            ch = int(spkr["maxInputChannels"])
            stream = p.open(format=pyaudio.paInt16, channels=ch, rate=rate, frames_per_buffer=1024, input=True, input_device_index=spkr["index"])
            wf = wave.open(self.game_wav, "wb")
            wf.setnchannels(ch)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            while self.running:
                data = stream.read(1024, exception_on_overflow=False)
                if not self.paused:
                    wf.writeframes(data)
        except Exception:
            pass
        finally:
            for obj, m in [(wf, "close"), (stream, "stop_stream"), (stream, "close"), (p, "terminate")]:
                try:
                    if obj:
                        getattr(obj, m)()
                except Exception:
                    pass

    def _record_mic(self):
        p = stream = wf = None
        try:
            p = pyaudio.PyAudio()
            mic = p.get_default_input_device_info()
            rate = int(mic["defaultSampleRate"])
            ch = min(2, max(1, int(mic["maxInputChannels"])))
            stream = p.open(format=pyaudio.paInt16, channels=ch, rate=rate, frames_per_buffer=1024, input=True, input_device_index=mic["index"])
            wf = wave.open(self.mic_wav, "wb")
            wf.setnchannels(ch)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            silence = b"\x00" * (1024 * ch * 2)
            while self.running:
                data = stream.read(1024, exception_on_overflow=False)
                if not self.paused:
                    wf.writeframes(silence if self.mic_muted else data)
        except Exception:
            pass
        finally:
            for obj, m in [(wf, "close"), (stream, "stop_stream"), (stream, "close"), (p, "terminate")]:
                try:
                    if obj:
                        getattr(obj, m)()
                except Exception:
                    pass

    def stop(self):
        self.running = False
        for t in self.threads:
            t.join(timeout=2.0)


class ZeroLagEngine:
    def __init__(self, app_folder_name="ZeroLag_NvidiaUI_v11", window_title="ZeroLag Overlay v11.4", base_width=390, drawer_width=780):
        self.app_folder_name = app_folder_name
        self.window_title = window_title
        self.base_width = base_width
        self.drawer_width = drawer_width

        self.app_dir = os.path.join(os.path.expanduser("~"), "Desktop", self.app_folder_name)
        os.makedirs(self.app_dir, exist_ok=True)
        self.cfg_path = os.path.join(self.app_dir, "zerolag_settings.json")
        self.output_dir = os.path.join(os.path.expanduser("~"), "Videos", "ZeroLag_Records")
        os.makedirs(self.output_dir, exist_ok=True)

        self.has_ddagrab = self.check_ddagrab()
        self.available_encoders = self.detect_encoders()
        self.detected_webcam = self.detect_webcam()

        self.settings = {
            "stats": "Overlay (OFF)",
            "target": "Game Only (Hide Overlay + Badge)",
            "audio": "Game Audio Only (320k AAC)",
            "webcam": "Camera: OFF",
            "encoder": self.available_encoders[0],
            "cap": "DirectX GPU (ddagrab)" if self.has_ddagrab else "Windows GDI (gdigrab)",
            "res": "Native (Full Screen)",
            "fmt": "mkv (Crash-Safe)",
            "fps": "120",
            "bitrate": 45,
            "outdir": self.output_dir,
        }
        self.load_saved_settings()

        self.process = None
        self.audio_recorder = None
        self._err_fh = None
        self.is_recording = False
        self.paused = False
        self.manual_pause = False
        self.auto_paused = False
        self.mic_muted = False
        self.start_time = 0.0
        self.pause_start = 0.0
        self.paused_duration = 0.0
        self.rec_stamp = ""
        self.current_file = ""
        self.segments = []
        self.game_hwnd = None

        self.status_text = "READY"
        self.overlay_visible = True
        self.drawer_open = False
        self.window = None
        self.tk_root = None
        self.hud_win = self.hud_label = self.stats_win = self.stats_label = None
        self.hud_show_until = 0.0

        self.ram_speed_mhz = self._detect_ram_speed()
        self.real_fps = 0
        self.frame_ms = 0.0
    def check_ddagrab(self):
        try:
            out = subprocess.check_output(["ffmpeg", "-hide_banner", "-filters"], stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT, creationflags=0x08000000, timeout=3).decode("utf-8", errors="ignore")
            return "ddagrab" in out
        except Exception:
            return False

    def detect_webcam(self):
        try:
            out = subprocess.check_output(["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"], stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT, creationflags=0x08000000, timeout=3).decode("utf-8", errors="ignore")
            in_video = False
            for line in out.splitlines():
                if "DirectShow video devices" in line:
                    in_video = True
                    continue
                if "DirectShow audio devices" in line:
                    break
                if in_video and '"' in line and "Alternative name" not in line:
                    m = re.search(r'"([^"]+)"', line)
                    if m:
                        return m.group(1)
        except Exception:
            pass
        return ""

    def detect_encoders(self):
        cands = [
            ("av1_nvenc", "av1_nvenc (NVIDIA RTX 40 / 50)"),
            ("hevc_nvenc", "hevc_nvenc (NVIDIA GTX 900+ / RTX)"),
            ("h264_nvenc", "h264_nvenc (NVIDIA Universal)"),
            ("hevc_amf", "hevc_amf (AMD Radeon)"),
            ("h264_amf", "h264_amf (AMD Compatible)"),
            ("hevc_qsv", "hevc_qsv (Intel QuickSync)"),
            ("h264_qsv", "h264_qsv (Intel Compatible)"),
        ]
        sup = []
        try:
            out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT, creationflags=0x08000000, timeout=3).decode("utf-8", errors="ignore")
            for c, lbl in cands:
                if c in out:
                    sup.append(lbl)
        except Exception:
            pass
        sup.append("libx264 (CPU Fallback)")
        return sup

    def _detect_ram_speed(self):
        try:
            out = subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_PhysicalMemory | Select-Object -First 1 -ExpandProperty ConfiguredClockSpeed)"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=3).decode("utf-8").strip()
            if out.isdigit() and int(out) > 0:
                return f"{out}MHz"
        except Exception:
            pass
        return ""

    def _real_fps_sampler(self):
        class DEVMODEW(ctypes.Structure):
            _fields_ = [("dmDeviceName", ctypes.c_wchar * 32), ("dmSpecVersion", ctypes.c_ushort), ("dmDriverVersion", ctypes.c_ushort), ("dmSize", ctypes.c_ushort), ("dmDriverExtra", ctypes.c_ushort), ("dmFields", ctypes.c_ulong), ("dmPositionX", ctypes.c_long), ("dmPositionY", ctypes.c_long), ("dmDisplayOrientation", ctypes.c_ulong), ("dmDisplayFixedOutput", ctypes.c_ulong), ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short), ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short), ("dmFormName", ctypes.c_wchar * 32), ("dmLogPixels", ctypes.c_ushort), ("dmBitsPerPel", ctypes.c_ulong), ("dmPelsWidth", ctypes.c_ulong), ("dmPelsHeight", ctypes.c_ulong), ("dmDisplayFlags", ctypes.c_ulong), ("dmDisplayFrequency", ctypes.c_ulong)]
        dm = DEVMODEW()
        dm.dmSize = ctypes.sizeof(DEVMODEW)
        while True:
            try:
                if ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(dm)) and dm.dmDisplayFrequency > 0:
                    hz = int(dm.dmDisplayFrequency)
                    self.real_fps = hz
                    self.frame_ms = round(1000.0 / hz, 1)
            except Exception:
                pass
            time.sleep(1.5)

    def _estimate_cpu_watts(self, cpu_pct, freq_ghz):
        try:
            cores = psutil.cpu_count(logical=False) or 6
            base_w = 18.0 + (cores * 1.8)
            load_w = (float(cpu_pct) / 100.0) * (cores * 11.5) * (max(1.0, freq_ghz) / 3.8)
            return f"{int(round(base_w + load_w))}W"
        except Exception:
            return "--W"

    def load_saved_settings(self):
        try:
            if os.path.exists(self.cfg_path):
                with open(self.cfg_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                for k in self.settings:
                    if k in d:
                        if k == "encoder" and d[k] not in self.available_encoders:
                            continue
                        if k == "outdir" and not os.path.isdir(d[k]):
                            continue
                        self.settings[k] = d[k]
                self.output_dir = self.settings["outdir"]
        except Exception:
            pass

    def save_current_settings(self):
        try:
            os.makedirs(self.app_dir, exist_ok=True)
            with open(self.cfg_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

    def get_init_state(self):
        return {"encoders": self.available_encoders, "settings": self.settings, "has_webcam": bool(self.detected_webcam), "webcam_name": self.detected_webcam}

    def set_drawer_width(self, is_open):
        self.drawer_open = bool(is_open)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        if self.window:
            self.window.resize(self.drawer_width if self.drawer_open else self.base_width, sh)

    def update_settings(self, payload):
        for k in ("encoder", "res", "fps", "bitrate", "fmt", "cap", "target", "stats", "audio", "webcam"):
            if k in payload:
                self.settings[k] = payload[k]
        if payload.get("auto_br"):
            fps = int(self.settings["fps"]) if str(self.settings["fps"]).isdigit() else 120
            res, enc = self.settings["res"], self.settings["encoder"]
            base = (110 if fps >= 360 else (75 if fps >= 240 else (45 if fps >= 120 else (30 if fps >= 60 else 15)))) if "av1" in enc else ((125 if fps >= 360 else (85 if fps >= 240 else (50 if fps >= 120 else (35 if fps >= 60 else 20)))) if "hevc" in enc else (180 if fps >= 360 else (120 if fps >= 240 else (80 if fps >= 120 else (50 if fps >= 60 else 25)))))
            if "7680x4320" in res:
                base = int(base * 3.0)
            elif "3840x2160" in res or "2160x3840" in res:
                base = int(base * 2.0)
            elif "2560x1440" in res or "3440x1440" in res:
                base = int(base * 1.4)
            self.settings["bitrate"] = max(10, min(400, base))
        self.save_current_settings()
        if self.tk_root:
            self.tk_root.after(0, self.apply_visibility_and_stats)
        return {"bitrate": self.settings["bitrate"]}

    def choose_folder(self):
        holder = [None]
        ev = threading.Event()
        def _ask():
            f = filedialog.askdirectory(initialdir=self.output_dir)
            if f:
                self.output_dir = f
                self.settings["outdir"] = f
                self.save_current_settings()
                holder[0] = f
            ev.set()
        if self.tk_root:
            self.tk_root.after(0, _ask)
            ev.wait(timeout=60)
        return holder[0]

    def push_ui_state(self):
        if self.window:
            data = json.dumps({"is_recording": self.is_recording, "paused": self.paused, "status_text": self.status_text, "stats_mode": self.settings["stats"], "mic_muted": self.mic_muted})
            try:
                self.window.evaluate_js(f"updateUIState({data})")
            except Exception:
                pass

    def toggle_mic(self):
        self.mic_muted = not self.mic_muted
        if self.audio_recorder:
            self.audio_recorder.mic_muted = self.mic_muted
        self.push_ui_state()

    def get_webview_hwnd(self):
        return ctypes.windll.user32.FindWindowW(None, self.window_title)

    def apply_visibility_and_stats(self):
        u32 = ctypes.windll.user32
        aff = 0x00000011 if "Game Only" in self.settings["target"] else 0x00000000
        hwnd = self.get_webview_hwnd()
        if hwnd:
            u32.SetWindowDisplayAffinity(hwnd, aff)
        mode = self.settings["stats"]
        if "OFF" in mode:
            if self.stats_win:
                try:
                    self.stats_win.destroy()
                except Exception:
                    pass
            self.stats_win = self.stats_label = None
            return
        if not self.stats_win and self.tk_root:
            self.stats_win = tk.Toplevel(self.tk_root)
            self.stats_win.overrideredirect(True)
            self.stats_win.attributes("-topmost", True)
            self.stats_win.configure(bg="#0a0b0e")
            self.stats_label = tk.Label(self.stats_win, text="", font=("Consolas", 10, "bold"), fg="#ffffff", bg="#0a0b0e", padx=12, pady=5)
            self.stats_label.pack()
        if self.stats_win:
            s1 = self.stats_win.winfo_id()
            u32.SetWindowDisplayAffinity(s1, aff)
            u32.SetWindowDisplayAffinity(u32.GetAncestor(s1, 2) or s1, aff)

    def cycle_stats_hud(self):
        modes = ["Overlay (OFF)", "Basic (FPS + GPU + CPU)", "Advanced (Full Hardware Telemetry)", "NVIDIA DLSS 4 + MFG [LATEST]"]
        cur = self.settings["stats"]
        self.settings["stats"] = modes[(modes.index(cur) + 1) % len(modes)] if cur in modes else modes[0]
        self.save_current_settings()
        if self.tk_root:
            self.tk_root.after(0, self.apply_visibility_and_stats)
        self.push_ui_state()

    def toggle_overlay_panel(self):
        if not self.window:
            return
        if self.overlay_visible:
            self.window.hide()
            self.overlay_visible = False
        else:
            self.window.show()
            self.overlay_visible = True
            if self.tk_root:
                self.tk_root.after(100, self.apply_visibility_and_stats)

    def show_hud_badge(self):
        def _show():
            self.hide_hud_badge_sync()
            if not self.tk_root:
                return
            self.hud_win = tk.Toplevel(self.tk_root)
            self.hud_win.overrideredirect(True)
            self.hud_win.attributes("-topmost", True)
            self.hud_win.configure(bg="#0a0b0e")
            u32 = ctypes.windll.user32
            self.hud_win.geometry(f"185x36+{u32.GetSystemMetrics(0) - 205}+{u32.GetSystemMetrics(1) - 85}")
            self.hud_label = tk.Label(self.hud_win, text="REC 00:00:00", font=("Consolas", 11, "bold"), fg="#ff3b3b", bg="#0a0b0e")
            self.hud_label.pack(expand=True, fill="both")
            self.hud_win.update()
            u32.SetWindowDisplayAffinity(self.hud_win.winfo_id(), 0x00000011)
            u32.SetWindowDisplayAffinity(u32.GetAncestor(self.hud_win.winfo_id(), 2) or self.hud_win.winfo_id(), 0x00000011)
            self.hud_show_until = time.time() + 10.0
            self.hud_win.bind("<Enter>", lambda e: setattr(self, "hud_show_until", time.time() + 5.0))
            self.hud_win.bind("<Button-1>", lambda e: setattr(self, "hud_show_until", time.time() + 5.0))
            self._tick_hud_timer()
        if self.tk_root:
            self.tk_root.after(0, _show)

    def _tick_hud_timer(self):
        if not self.is_recording or not self.hud_win or not self.tk_root:
            return
        if not self.paused:
            el = int(time.time() - self.start_time - self.paused_duration)
            h, rem = divmod(max(0, el), 3600)
            m, s = divmod(rem, 60)
            self.hud_label.config(text=f"REC {h:02d}:{m:02d}:{s:02d}" if time.time() <= self.hud_show_until else "REC", fg="#ff3b3b")
        else:
            el = int(self.pause_start - self.start_time - self.paused_duration)
            h, rem = divmod(max(0, el), 3600)
            m, s = divmod(rem, 60)
            self.hud_label.config(text=f"PAUSE {h:02d}:{m:02d}:{s:02d}", fg="#ffb700")
        self.tk_root.after(250, self._tick_hud_timer)

    def hide_hud_badge_sync(self):
        if self.hud_win:
            try:
                self.hud_win.destroy()
            except Exception:
                pass
        self.hud_win = self.hud_label = None

    def _spawn_segment(self):
        idx = len(self.segments)
        ext = self.settings["fmt"].split(" ")[0]
        codec = self.settings["encoder"].split(" ")[0]
        fps = str(self.settings["fps"])
        res = self.settings["res"]
        br = int(self.settings["bitrate"])
        dm = 0 if "Game Only" in self.settings["target"] else 1
        cam_mode = self.settings.get("webcam", "Camera: OFF")
        use_cam = ("OFF" not in cam_mode) and bool(self.detected_webcam)

        tmp_dir = os.path.join(self.output_dir, "_temp_segments")
        os.makedirs(tmp_dir, exist_ok=True)
        seg_v = os.path.join(tmp_dir, f"_seg_{self.rec_stamp}_{idx}.{ext}")
        seg_a = os.path.join(tmp_dir, f"_seg_{self.rec_stamp}_{idx}.wav")
        seg_m = os.path.join(tmp_dir, f"_seg_{self.rec_stamp}_{idx}_m.wav")

        if use_cam:
            pos = "W-w-28:H-h-28"
            if "Bottom-Left" in cam_mode:
                pos = "28:H-h-28"
            elif "Top-Right" in cam_mode:
                pos = "W-w-28:28"
            elif "Top-Left" in cam_mode:
                pos = "28:28"
            wh = res.split(" ")[0].replace("x", ":") if "Native" not in res else ""
            if "ddagrab" in self.settings["cap"]:
                in_args = ["-f", "lavfi", "-i", f"ddagrab=framerate={fps}:draw_mouse={dm}:dup_frames=1", "-f", "dshow", "-i", f"video={self.detected_webcam}"]
                sc = f",crop=ih*9/16:ih,scale={wh}:flags=bilinear" if ("Native" not in res and "Shorts" in res) else (f",scale={wh}:flags=bilinear" if "Native" not in res else "")
                fc = f"[0:v]hwdownload,format=bgra{sc}[bg];[1:v]scale=320:-1[cam];[bg][cam]overlay={pos},format=yuv420p[vout]"
            else:
                in_args = ["-f", "gdigrab", "-draw_mouse", str(dm), "-framerate", fps, "-i", "desktop", "-f", "dshow", "-i", f"video={self.detected_webcam}"]
                sc = f"crop=ih*9/16:ih,scale={wh}:flags=bilinear" if ("Native" not in res and "Shorts" in res) else (f"scale={wh}:flags=bilinear" if "Native" not in res else "null")
                fc = f"[0:v]{sc}[bg];[1:v]scale=320:-1[cam];[bg][cam]overlay={pos},format=yuv420p[vout]"
            in_args += ["-filter_complex", fc, "-map", "[vout]"]
        else:
            if "ddagrab" in self.settings["cap"]:
                flt = f"ddagrab=framerate={fps}:draw_mouse={dm}:dup_frames=1"
                if "nvenc" in codec:
                    if "Native" not in res:
                        wh = res.split(" ")[0].replace("x", ":")
                        flt += f",hwdownload,format=bgra,crop=ih*9/16:ih,scale={wh}:flags=bilinear,format=yuv420p" if "Shorts" in res else f",hwdownload,format=bgra,scale={wh}:flags=bilinear,format=yuv420p"
                else:
                    if "Native" not in res:
                        wh = res.split(" ")[0].replace("x", ":")
                        flt += f",hwdownload,format=bgra,crop=ih*9/16:ih,scale={wh}:flags=bilinear,format=yuv420p" if "Shorts" in res else f",hwdownload,format=bgra,scale={wh}:flags=bilinear,format=yuv420p"
                    else:
                        flt += ",hwdownload,format=bgra,format=yuv420p"
                in_args = ["-f", "lavfi", "-i", flt]
            else:
                in_args = ["-f", "gdigrab", "-draw_mouse", str(dm), "-framerate", fps, "-i", "desktop"]
                if "Native" not in res:
                    wh = res.split(" ")[0].replace("x", ":")
                    in_args += ["-vf", f"crop=ih*9/16:ih,scale={wh}:flags=bilinear,format=yuv420p" if "Shorts" in res else f"scale={wh}:flags=bilinear,format=yuv420p"]

        enc_args = ["-c:v", codec, "-b:v", f"{br}M", "-maxrate", f"{br}M", "-bufsize", f"{br*2}M"]
        enc_args += (["-preset", "p1", "-tune", "ll", "-rc", "vbr"] if "nvenc" in codec else (["-quality", "balanced"] if "amf" in codec else (["-preset", "medium"] if "qsv" in codec else ["-preset", "ultrafast", "-crf", "20"])))

        self.audio_recorder = SafeWasapiAudioRecorder(seg_a, seg_m, self.settings["audio"], self.mic_muted)
        self.audio_recorder.start()
        err_log = os.path.join(self.output_dir, "ffmpeg_last_error.txt")
        self._err_fh = open(err_log, "w", encoding="utf-8")
        self.process = subprocess.Popen(["ffmpeg", "-y"] + in_args + enc_args + [seg_v], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self._err_fh, creationflags=0x08000000)
        self.segments.append((seg_v, seg_a, seg_m))

    def _finish_current_segment(self):
        if self.process is not None:
            try:
                if self.process.stdin:
                    self.process.stdin.write(b"q\n")
                    self.process.stdin.flush()
                    self.process.stdin.close()
                self.process.wait(timeout=4)
            except Exception:
                try:
                    self.process.terminate()
                    self.process.wait(timeout=2)
                except Exception:
                    try:
                        self.process.kill()
                    except Exception:
                        pass
            self.process = None
        if self._err_fh:
            try:
                self._err_fh.close()
            except Exception:
                pass
            self._err_fh = None
        if self.audio_recorder:
            self.audio_recorder.stop()
            self.audio_recorder = None

    def _is_credential_or_login_window(self, hwnd):
        if not hwnd:
            return True
        u32 = ctypes.windll.user32
        buf = ctypes.create_unicode_buffer(256)
        u32.GetWindowTextW(hwnd, buf, 256)
        title = buf.value.lower()
        cls_buf = ctypes.create_unicode_buffer(256)
        u32.GetClassNameW(hwnd, cls_buf, 256)
        cls_name = cls_buf.value.lower()
        sensitive = ("credential", "windows security", "securitate windows", "log in", "login", "sign in", "conectare", "autentificare", "password", "parol", "uac", "consent")
        return any(w in title for w in sensitive) or ("credential" in cls_name)

    def _game_focus_watcher(self):
        u32 = ctypes.windll.user32
        while self.is_recording:
            time.sleep(0.3)
            if not self.is_recording or self.manual_pause:
                continue
            fg = u32.GetForegroundWindow()
            if fg == self.get_webview_hwnd():
                continue
            is_sens = self._is_credential_or_login_window(fg)
            game_only = "Game Only" in self.settings["target"]
            if not self.paused:
                if is_sens or (game_only and self.game_hwnd and fg != self.game_hwnd):
                    self.auto_paused = True
                    self.pause_recording(is_auto=True)
            elif self.auto_paused:
                if not is_sens and (not game_only or fg == self.game_hwnd):
                    self.auto_paused = False
                    self.resume_recording()

    def start_recording(self):
        if self.is_recording:
            return
        self.save_current_settings()
        os.makedirs(self.output_dir, exist_ok=True)
        codec = self.settings["encoder"].split(" ")[0]
        ext = self.settings["fmt"].split(" ")[0]
        fps = str(self.settings["fps"])
        br = int(self.settings["bitrate"])

        self.rec_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_file = os.path.join(self.output_dir, f"Record_{codec}_{fps}fps_{br}M_{self.rec_stamp}.{ext}")
        self.segments = []
        self.manual_pause = False
        self.auto_paused = False

        u32 = ctypes.windll.user32
        fg = u32.GetForegroundWindow()
        self.game_hwnd = fg if (fg and fg != self.get_webview_hwnd()) else None

        try:
            self._spawn_segment()
            self.is_recording = True
            self.paused = False
            self.start_time = time.time()
            self.paused_duration = 0.0
            self.status_text = "REC"
            self.push_ui_state()
            self.show_hud_badge()
            threading.Thread(target=self._game_focus_watcher, daemon=True).start()
        except Exception:
            if self.audio_recorder:
                self.audio_recorder.stop()
            self.status_text = "ERROR"
            self.push_ui_state()

    def pause_recording(self, is_auto=False):
        if not self.is_recording or self.paused:
            return
        self.paused = True
        self.pause_start = time.time()
        self._finish_current_segment()
        self.status_text = "AUTO-PAUSE" if is_auto else "PAUSED"
        self.push_ui_state()

    def resume_recording(self):
        if not self.is_recording or not self.paused:
            return
        try:
            self._spawn_segment()
            self.paused = False
            self.paused_duration += time.time() - self.pause_start
            self.status_text = "REC"
            self.push_ui_state()
        except Exception:
            self.status_text = "ERROR"
            self.push_ui_state()

    def toggle_pause(self):
        if not self.is_recording:
            return
        if not self.paused:
            self.manual_pause = True
            self.auto_paused = False
            self.pause_recording(is_auto=False)
        else:
            self.manual_pause = False
            self.auto_paused = False
            self.resume_recording()

    def stop_recording(self):
        if not self.is_recording:
            return
        self.status_text = "SAVING..."
        self.push_ui_state()
        self.is_recording = False
        self.paused = False
        self.manual_pause = False
        self.auto_paused = False
        self._finish_current_segment()
        time.sleep(0.4)

        ext = self.settings["fmt"].split(" ")[0]
        amode = self.settings["audio"]
        tmp_dir = os.path.join(self.output_dir, "_temp_segments")
        valid = [(v, a, m) for (v, a, m) in self.segments if os.path.exists(v) and os.path.getsize(v) > 1000]

        def _mux_final(vid_in, game_a, mic_a):
            has_g = game_a and os.path.exists(game_a) and os.path.getsize(game_a) > 200
            has_m = ("Mic" in amode) and mic_a and os.path.exists(mic_a) and os.path.getsize(mic_a) > 200
            if has_g and has_m:
                if "2 Tracks" in amode:
                    cmd = ["ffmpeg", "-y", "-fflags", "+genpts", "-i", vid_in, "-i", game_a, "-i", mic_a, "-map", "0:v", "-map", "1:a", "-map", "2:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-avoid_negative_ts", "make_zero", "-shortest", self.current_file]
                else:
                    cmd = ["ffmpeg", "-y", "-fflags", "+genpts", "-i", vid_in, "-i", game_a, "-i", mic_a, "-filter_complex", "[1:a][2:a]amix=inputs=2:duration=first:dropout_transition=2[aout]", "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-avoid_negative_ts", "make_zero", "-shortest", self.current_file]
                subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=60)
            elif has_g:
                subprocess.run(["ffmpeg", "-y", "-fflags", "+genpts", "-i", vid_in, "-i", game_a, "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-avoid_negative_ts", "make_zero", "-shortest", self.current_file], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=60)
            else:
                os.replace(vid_in, self.current_file)

        if len(valid) == 1:
            _mux_final(valid[0][0], valid[0][1], valid[0][2])
        elif len(valid) > 1:
            os.makedirs(tmp_dir, exist_ok=True)
            mv = os.path.join(tmp_dir, f"_mv_{self.rec_stamp}.{ext}")
            ma = os.path.join(tmp_dir, f"_ma_{self.rec_stamp}.wav")
            mm = os.path.join(tmp_dir, f"_mm_{self.rec_stamp}.wav")
            lv = os.path.join(tmp_dir, f"_lv_{self.rec_stamp}.txt")
            la = os.path.join(tmp_dir, f"_la_{self.rec_stamp}.txt")
            lm = os.path.join(tmp_dir, f"_lm_{self.rec_stamp}.txt")

            with open(lv, "w", encoding="utf-8") as fv:
                for v, _, _ in valid:
                    fv.write("file '" + v.replace("\\", "/") + "'\n")
            subprocess.run(["ffmpeg", "-y", "-fflags", "+genpts", "-f", "concat", "-safe", "0", "-i", lv, "-c", "copy", "-avoid_negative_ts", "make_zero", mv], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=60)

            g_list = [a for _, a, _ in valid if os.path.exists(a) and os.path.getsize(a) > 200]
            if g_list:
                with open(la, "w", encoding="utf-8") as fa:
                    for a in g_list:
                        fa.write("file '" + a.replace("\\", "/") + "'\n")
                subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", la, "-c", "copy", ma], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=60)

            m_list = [m for _, _, m in valid if os.path.exists(m) and os.path.getsize(m) > 200]
            if m_list:
                with open(lm, "w", encoding="utf-8") as fm:
                    for m in m_list:
                        fm.write("file '" + m.replace("\\", "/") + "'\n")
                subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lm, "-c", "copy", mm], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=60)

            if os.path.exists(mv) and os.path.getsize(mv) > 1000:
                _mux_final(mv, ma if g_list else "", mm if m_list else "")

        for v, a, m in self.segments:
            for tf in (v, a, m):
                if tf and os.path.exists(tf):
                    try:
                        os.remove(tf)
                    except Exception:
                        pass
        if os.path.isdir(tmp_dir):
            for fn in os.listdir(tmp_dir):
                try:
                    os.remove(os.path.join(tmp_dir, fn))
                except Exception:
                    pass
            try:
                os.rmdir(tmp_dir)
            except Exception:
                pass

        err_f = os.path.join(self.output_dir, "ffmpeg_last_error.txt")
        if os.path.exists(self.current_file) and os.path.getsize(self.current_file) > 1000 and os.path.exists(err_f):
            try:
                os.remove(err_f)
            except Exception:
                pass

        if self.tk_root:
            self.tk_root.after(0, self.hide_hud_badge_sync)
        self.status_text = "SAVED"
        self.push_ui_state()
        try:
            subprocess.Popen(["explorer", self.output_dir], close_fds=True)
        except Exception:
            pass

    def take_screenshot(self):
        os.makedirs(self.output_dir, exist_ok=True)
        snap = os.path.join(self.output_dir, f"Screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", "ddagrab=framerate=1:draw_mouse=1", "-vf", "hwdownload,format=bgra", "-frames:v", "1", snap] if self.has_ddagrab else ["ffmpeg", "-y", "-f", "gdigrab", "-i", "desktop", "-frames:v", "1", snap]
        try:
            subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=5)
            self.status_text = "PHOTO OK"
        except Exception:
            self.status_text = "PHOTO ERR"
        self.push_ui_state()

    def telemetry_loop(self):
        while True:
            gpu_u, gpu_t, vram_u, vram_t, gpu_w, gpu_mhz = "0", "--", "--", "--", "--W", "--MHz"
            try:
                out = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total,power.draw,clocks.current.graphics", "--format=csv,noheader,nounits"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=1).decode("utf-8").strip()
                p = [x.strip() for x in out.split(",")]
                if len(p) >= 6:
                    gpu_u, gpu_t, vram_u, vram_t = p[0], p[1], p[2], p[3]
                    gpu_w = f"{float(p[4]):.0f}W" if p[4] not in ("", "[N/A]") else "--W"
                    gpu_mhz = f"{p[5]}MHz" if p[5] not in ("", "[N/A]") else "--MHz"
            except Exception:
                pass

            cpu_num = psutil.cpu_percent(interval=None)
            cpu_u = f"{cpu_num:.0f}"
            freq = psutil.cpu_freq()
            f_ghz = (freq.current / 1000.0) if (freq and freq.current) else 0.0
            cpu_ghz = f"{f_ghz:.2f}GHz" if f_ghz > 0 else ""
            cpu_w = self._estimate_cpu_watts(cpu_num, f_ghz)

            vm = psutil.virtual_memory()
            ram_spd = f" {self.ram_speed_mhz}" if self.ram_speed_mhz else ""
            ram_str = f"{vm.used / (1024**3):.1f}/{vm.total / (1024**3):.0f}GB{ram_spd}"

            disp_fps = self.real_fps if self.real_fps > 0 else int(self.settings["fps"] if str(self.settings["fps"]).isdigit() else 120)
            disp_ms = self.frame_ms if self.frame_ms > 0 else round(1000.0 / max(1, disp_fps), 1)

            if self.window and self.overlay_visible:
                payload = json.dumps({
                    "fps": disp_fps, "ms": disp_ms,
                    "gpu_u": gpu_u, "gpu_t": gpu_t, "gpu_w": gpu_w, "gpu_mhz": gpu_mhz,
                    "cpu_u": cpu_u, "cpu_ghz": f"{cpu_ghz} • {cpu_w}", "ram_str": ram_str, "ram_pct": f"{vm.percent:.0f}"
                })
                try:
                    self.window.evaluate_js(f"updateTelemetryUI({payload})")
                except Exception:
                    pass

            if self.stats_win and self.stats_label and self.tk_root:
                mode = self.settings["stats"]
                if "Basic" in mode:
                    txt = f"FPS: {disp_fps} ({disp_ms}ms)  |  GPU: {gpu_u}% {gpu_w} {gpu_mhz} ({gpu_t}C)  |  CPU: {cpu_u}% {cpu_w} {cpu_ghz}"
                elif "Advanced" in mode:
                    txt = f"FPS: {disp_fps} ({disp_ms}ms)  |  GPU: {gpu_u}% {gpu_t}C {gpu_w} {gpu_mhz} ({vram_u}/{vram_t}MB)  |  CPU: {cpu_u}% {cpu_w} {cpu_ghz}  |  RAM: {ram_str} ({vm.percent:.0f}%)"
                else:
                    txt = f"NVIDIA DLSS 4 + MFG  |  FPS: {disp_fps} ({disp_ms}ms)  |  GPU: {gpu_u}% {gpu_w} {gpu_mhz}  |  CPU: {cpu_u}% {cpu_w}"
                def _upd(t=txt):
                    if self.stats_win and self.stats_label:
                        self.stats_label.config(text=t)
                        self.stats_win.update_idletasks()
                        self.stats_win.geometry(f"+{max(10, ctypes.windll.user32.GetSystemMetrics(0) - self.stats_win.winfo_reqwidth() - 35)}+14")
                self.tk_root.after(0, _upd)

            time.sleep(1.0)

    def hotkey_watcher(self):
        u32 = ctypes.windll.user32
        try:
            keyboard.add_hotkey("f9", self.start_recording)
            keyboard.add_hotkey("f8", self.stop_recording)
            keyboard.add_hotkey("f10", self.toggle_pause)
            keyboard.add_hotkey("f11", self.take_screenshot)
            keyboard.add_hotkey("f7", self.cycle_stats_hud)
            keyboard.add_hotkey("f6", self.toggle_mic)
        except Exception:
            pass
        was_alt_x = False
        while True:
            win_k = ((u32.GetAsyncKeyState(0x5B) & 0x8000) != 0) or ((u32.GetAsyncKeyState(0x5C) & 0x8000) != 0)
            if win_k:
                time.sleep(0.05)
                continue
            ctrl = (u32.GetAsyncKeyState(0x11) & 0x8000) != 0
            shift = (u32.GetAsyncKeyState(0x10) & 0x8000) != 0
            alt = (u32.GetAsyncKeyState(0x12) & 0x8000) != 0
            x_key = (u32.GetAsyncKeyState(0x58) & 0x8000) != 0
            if ctrl and shift and x_key:
                self.close_app()
                break
            alt_x = alt and x_key and not ctrl and not shift
            if alt_x and not was_alt_x:
                self.toggle_overlay_panel()
            was_alt_x = alt_x
            time.sleep(0.04)

    def close_app(self):
        if self.is_recording:
            self.stop_recording()
        self.save_current_settings()
        os._exit(0)

    def on_webview_loaded(self):
        time.sleep(0.25)
        if self.tk_root:
            self.tk_root.after(0, self.apply_visibility_and_stats)
        threading.Thread(target=self._real_fps_sampler, daemon=True).start()
        threading.Thread(target=self.telemetry_loop, daemon=True).start()
        threading.Thread(target=self.hotkey_watcher, daemon=True).start()

    def start_ui(self, html_content):
        try:
            sys.stdout = open(os.devnull, "w")
            sys.stderr = open(os.devnull, "w")
        except Exception:
            pass
        def _tk_bg():
            self.tk_root = tk.Tk()
            self.tk_root.withdraw()
            self.tk_root.mainloop()
        threading.Thread(target=_tk_bg, daemon=True).start()
        time.sleep(0.2)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        self.window = webview.create_window(self.window_title, html=html_content, js_api=self, width=self.base_width, height=sh, x=0, y=0, frameless=True, on_top=True, transparent=False)
        webview.start(self.on_webview_loaded, gui="edgechromium")
