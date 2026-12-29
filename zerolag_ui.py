from zerolag_engine import ZeroLagEngine

HTML_UI = """<!DOCTYPE html>
<html lang='en'><head><meta charset='UTF-8'><style>
:root { --bg: #0d0f13; --card: #181c24; --hover: #222834; --border: rgba(255,255,255,0.09); --nv: #76b900; --red: #ff3b3b; --amber: #ffb700; --blue: #00b7ff; --text: #f1f5f9; --muted: #94a3b8; }
* { box-sizing: border-box; margin: 0; padding: 0; user-select: none; font-family: 'Segoe UI', sans-serif; }
html, body { width: 100%; height: 100%; background: var(--bg); overflow: hidden; color: var(--text); }
input, select, button, .card, .btn-set, .mic-btn { -webkit-app-region: no-drag; }
.shell { display: flex; height: 100vh; width: 100vw; background: var(--bg); border-right: 1px solid var(--border); }
.sidebar { width: 390px; min-width: 390px; height: 100%; padding: 18px 18px 46px 18px; display: flex; flex-direction: column; justify-content: space-between; border-right: 1px solid var(--border); overflow-y: auto; }
.brand { display: flex; align-items: center; justify-content: space-between; margin-bottom: 13px; }
.brand-left { display: flex; align-items: center; gap: 11px; }
.nv-dot { width: 14px; height: 14px; border-radius: 3px; background: var(--nv); box-shadow: 0 0 12px var(--nv); }
.brand-title { font-size: 17.5px; font-weight: 700; letter-spacing: 0.6px; }
.brand-sub { font-size: 12.5px; color: var(--nv); font-weight: 600; }
.pill { font-size: 12.5px; font-weight: 700; padding: 5px 12px; border-radius: 20px; background: rgba(118,185,0,0.14); color: var(--nv); border: 1px solid rgba(118,185,0,0.3); }
.pill.rec { background: rgba(255,59,59,0.18); color: var(--red); border-color: rgba(255,59,59,0.45); }
.pill.pause { background: rgba(255,183,0,0.18); color: var(--amber); border-color: rgba(255,183,0,0.45); }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 12px; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 13px; padding: 13px 14px; cursor: pointer; transition: 0.15s; display: flex; flex-direction: column; gap: 4px; }
.card:hover { background: var(--hover); border-color: rgba(118,185,0,0.55); }
.card.active-rec { background: rgba(255,59,59,0.18); border-color: var(--red); }
.card-icon { font-size: 19px; font-weight: 700; }
.card-title { font-size: 15px; font-weight: 700; }
.card-key { font-size: 12.5px; color: var(--muted); }
.telem { background: var(--card); border: 1px solid var(--border); border-radius: 13px; padding: 13px; margin-bottom: 10px; }
.telem-hdr { display: flex; justify-content: space-between; font-size: 12.5px; color: var(--muted); font-weight: 700; margin-bottom: 9px; text-transform: uppercase; }
.metric { margin-bottom: 8px; }
.metric:last-child { margin-bottom: 0; }
.m-top { display: flex; justify-content: space-between; font-size: 13.5px; margin-bottom: 4px; font-weight: 600; }
.bar-bg { height: 7px; background: rgba(255,255,255,0.07); border-radius: 4px; overflow: hidden; }
.bar-fill { height: 100%; width: 0%; background: var(--nv); border-radius: 4px; transition: width 0.35s; }
.bar-fill.cpu { background: var(--blue); }
.bar-fill.ram { background: #a855f7; }
.qinfo { background: rgba(255,255,255,0.03); border: 1px solid var(--border); border-radius: 10px; padding: 9px 12px; font-size: 13px; color: var(--muted); display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.mic-btn { color: var(--nv); font-weight: 700; cursor: pointer; padding: 2px 8px; border-radius: 6px; background: rgba(118,185,0,0.14); border: 1px solid rgba(118,185,0,0.4); }
.mic-btn.muted { color: var(--red); background: rgba(255,59,59,0.16); border-color: rgba(255,59,59,0.45); }
.top-controls { display: flex; flex-direction: column; gap: 9px; margin-bottom: 10px; }
.btn-set { background: var(--card); border: 1px solid var(--border); color: var(--text); padding: 11px 14px; border-radius: 10px; font-size: 14.5px; font-weight: 600; cursor: pointer; width: 100%; display: flex; justify-content: space-between; align-items: center; }
.btn-set:hover { border-color: var(--nv); background: var(--hover); }
.bottom-wrap { display: flex; flex-direction: column; gap: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.state-green { color: var(--nv) !important; border-color: rgba(118,185,0,0.55) !important; font-weight: 700; }
.state-red { color: var(--red) !important; border-color: rgba(255,59,59,0.55) !important; font-weight: 700; }
.footer-text { display: flex; justify-content: space-around; align-items: center; padding-top: 8px; color: #ffffff; font-size: 12.5px; font-weight: 700; letter-spacing: 0.4px; pointer-events: none; }
.drawer { flex: 1; height: 100%; padding: 20px 18px 46px 18px; overflow-y: auto; background: #11141a; display: none; flex-direction: column; gap: 11px; }
.d-title { font-size: 15px; font-weight: 700; color: var(--nv); display: flex; justify-content: space-between; }
.field { display: flex; flex-direction: column; gap: 4px; }
.field label { font-size: 11.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; }
select, input[type=text], input[type=number] { background: #1b202b; color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-size: 13.5px; outline: none; user-select: text; width: 100%; }
select:focus, input:focus { border-color: var(--nv); }
input[type=range] { accent-color: var(--nv); width: 100%; cursor: pointer; }
.row { display: flex; gap: 8px; }
.btn-sm { background: #262d3d; color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 0 13px; cursor: pointer; font-size: 13.5px; font-weight: 600; }
</style></head><body><div class='shell'><div class='sidebar'><div>
<div class='brand'><div class='brand-left'><div class='nv-dot'></div><div><div class='brand-title'>ZEROLAG OVERLAY</div><div class='brand-sub'>v11.4 PRO TELEMETRY</div></div></div><div id='pill' class='pill'>READY</div></div>
<div class='grid'>
<div id='cRec' class='card' onclick='toggleRec()'><div class='card-icon' style='color:#ff3b3b;'>REC</div><div id='tRec' class='card-title'>Record</div><div class='card-key'>F9 Start / F8 Stop</div></div>
<div class='card' onclick='pywebview.api.toggle_pause()'><div class='card-icon' style='color:#ffb700;'>II</div><div id='tPause' class='card-title'>Pause</div><div class='card-key'>F10 Pause / Resume</div></div>
<div class='card' onclick='pywebview.api.take_screenshot()'><div class='card-icon' style='color:#00b7ff;'>SNAP</div><div class='card-title'>Screenshot</div><div class='card-key'>F11 Instant Capture</div></div>
<div class='card' onclick='pywebview.api.cycle_stats_hud()'><div class='card-icon' style='color:#76b900;'>HUD</div><div class='card-title'>Stats HUD</div><div id='hudSub' class='card-key'>F7 Overlay OFF</div></div>
</div>
<div class='telem'><div class='telem-hdr'><span id='fpsLive'>FPS: -- (-- ms)</span><span id='gTemp'>--C | --W</span></div>
<div class='metric'><div class='m-top'><span>GPU Load</span><span id='gTxt'>0% | -- MHz</span></div><div class='bar-bg'><div id='gBar' class='bar-fill'></div></div></div>
<div class='metric'><div class='m-top'><span>CPU Load</span><span id='cTxt'>0%</span></div><div class='bar-bg'><div id='cBar' class='bar-fill cpu'></div></div></div>
<div class='metric'><div class='m-top'><span>System RAM</span><span id='rTxt'>0 / 0 GB</span></div><div class='bar-bg'><div id='rBar' class='bar-fill ram'></div></div></div>
</div>
<div class='qinfo'><span id='sumSpec'>AV1 NVENC | 120 FPS | 45 Mbps</span><span id='micPill' class='mic-btn' onclick='pywebview.api.toggle_mic()'>MIC: ON (F6)</span></div>
<div class='top-controls'>
  <div class='field'><label>Privacy Mode (Auto-Pause + Hide Mouse)</label><select id='sTgt' onchange='saveSet(false)'><option>Game Only (Hide Overlay + Badge)</option><option>Desktop + Overlay (Visible)</option></select></div>
  <div class='field'><label>Telemetry HUD</label><select id='sHud' onchange='saveSet(false)'><option>Overlay (OFF)</option><option>Basic (FPS + GPU + CPU)</option><option>Advanced (Full Hardware Telemetry)</option><option>NVIDIA DLSS 4 + MFG [LATEST]</option></select></div>
</div>
<button class='btn-set' onclick='toggleDrawer()'><span>Capture &amp; Video Settings</span><span id='dArr'>&gt;</span></button>
</div>
<div class='bottom-wrap'>
  <div class='two-col'>
    <div class='field'><label id='lblAud' style='color:var(--nv);'>Audio &amp; Mic</label><select id='sAud' class='state-green' onchange='saveSet(false)'><option value='Game Audio Only (320k AAC)'>Game Audio Only</option><option value='Game + Mic (Mixed)'>Game + Mic (Mixed)</option><option value='Game + Mic (2 Tracks - Edit)'>Game + Mic (2 Tracks)</option></select></div>
    <div class='field'><label id='lblCam' style='color:var(--red);'>Webcam Overlay</label><select id='sCam' class='state-red' onchange='saveSet(false)'><option>Camera: OFF</option><option>Bottom-Right</option><option>Bottom-Left</option><option>Top-Right</option><option>Top-Left</option></select></div>
  </div>
  <div class='footer-text'>
    <span>ALT + X &bull; HIDE / SHOW</span>
    <span>CTRL + SHIFT + X &bull; EXIT</span>
  </div>
</div>
</div>
<div id='drawer' class='drawer'>
<div class='d-title'><span>VIDEO &amp; AUDIO SETTINGS</span><span style='font-size:12.5px;color:var(--muted);'>Auto-Saved</span></div>
<div class='field'><label>Hardware Encoder</label><select id='sEnc' onchange='saveSet(true)'></select></div>
<div class='field'><label>Resolution (16:9 / 8K / Shorts 9:16)</label><select id='sRes' onchange='saveSet(true)'>
<option>Native (Full Screen)</option><option>7680x4320 (8K)</option><option>3840x2160 (4K)</option><option>3440x1440 (UWQHD)</option><option>2560x1440 (2K)</option><option>1920x1080 (FHD)</option><option>1600x900 (HD+)</option><option>1280x720 (HD)</option><option>1080x1920 (Shorts / TikTok 9:16)</option><option>2160x3840 (4K Shorts 9:16)</option>
</select></div>
<div class='field'><label>Framerate (FPS up to 520)</label><div class='row'>
<select id='sFps' style='flex:1;' onchange='document.getElementById("cFps").value="";saveSet(true)'><option>520</option><option>480</option><option>360</option><option>240</option><option>165</option><option>144</option><option selected>120</option><option>60</option><option>30</option></select>
<input id='cFps' type='number' min='1' max='520' placeholder='Custom' style='width:105px;' onfocus='this.select()' onchange='onCustomFps(this)'>
</div></div>
<div class='field'><label>Bitrate: <span id='bVal' style='color:var(--nv);'>45 Mbps</span></label><input id='rBr' type='range' min='10' max='400' value='45' onmousedown='event.stopPropagation()' oninput='document.getElementById("bVal").innerText=this.value+" Mbps";updSum()' onchange='saveSet(false)'></div>
<div class='field'><label>Format &amp; Capture API</label><div class='row'>
<select id='sFmt' style='flex:1;' onchange='saveSet(false)'><option>mkv (Crash-Safe)</option><option>mp4 (Universal)</option><option>mov (Pro Edit)</option><option>avi (Legacy)</option></select>
<select id='sCap' style='flex:1;' onchange='saveSet(false)'><option>DirectX GPU (ddagrab)</option><option>Windows GDI (gdigrab)</option></select>
</div></div>
<div class='field'><label>Output Folder</label><div class='row'><input id='tDir' type='text' readonly style='flex:1;'><button class='btn-sm' onclick='pickDir()'>Browse</button></div></div>
</div></div><script>
let dOpen=false, isRec=false, isMicMuted=false;
function toggleDrawer(){ dOpen=!dOpen; document.getElementById('drawer').style.display=dOpen?'flex':'none'; document.getElementById('dArr').innerText=dOpen?'<':'>'; pywebview.api.set_drawer_width(dOpen); }
function toggleRec(){ if(!isRec) pywebview.api.start_recording(); else pywebview.api.stop_recording(); }
function onCustomFps(el){ let v=parseInt(el.value); if(v>=1 && v<=520){ el.value=v; saveSet(true); } else { el.value=''; saveSet(true); } }
function refreshMediaColors(){
  let sa=document.getElementById('sAud'), la=document.getElementById('lblAud');
  let sc=document.getElementById('sCam'), lc=document.getElementById('lblCam');
  if(false){ sa.className='state-red'; la.style.color='var(--red)'; }
  else { sa.className='state-green'; la.style.color='var(--nv)'; }
  if(sc.value==='Camera: OFF'){ sc.className='state-red'; lc.style.color='var(--red)'; }
  else { sc.className='state-green'; lc.style.color='var(--nv)'; }
}
function updSum(){ let e=document.getElementById('sEnc').value.split(' ').shift().toUpperCase(); let f=document.getElementById('cFps').value||document.getElementById('sFps').value; let b=document.getElementById('rBr').value; document.getElementById('sumSpec').innerText=e+' | '+f+' FPS | '+b+' Mbps'; }
function saveSet(autoBr){ refreshMediaColors(); let f=document.getElementById('cFps').value||document.getElementById('sFps').value; let p={encoder:document.getElementById('sEnc').value,res:document.getElementById('sRes').value,fps:String(f),bitrate:parseInt(document.getElementById('rBr').value),fmt:document.getElementById('sFmt').value,cap:document.getElementById('sCap').value,target:document.getElementById('sTgt').value,stats:document.getElementById('sHud').value,audio:document.getElementById('sAud').value,webcam:document.getElementById('sCam').value,auto_br:autoBr}; pywebview.api.update_settings(p).then(r=>{ if(r&&r.bitrate){ document.getElementById('rBr').value=r.bitrate; document.getElementById('bVal').innerText=r.bitrate+' Mbps'; } document.getElementById('hudSub').innerText='F7 '+p.stats.split(' ').shift(); updSum(); }); }
function pickDir(){ pywebview.api.choose_folder().then(p=>{ if(p) document.getElementById('tDir').value=p; }); }
window.addEventListener('pywebviewready',()=>{ pywebview.api.get_init_state().then(st=>{ let s=document.getElementById('sEnc'); s.innerHTML=''; st.encoders.forEach(e=>{ let o=document.createElement('option'); o.value=e; o.text=e; if(e===st.settings.encoder) o.selected=true; s.appendChild(o); }); document.getElementById('sRes').value=st.settings.res; let fs=document.getElementById('sFps'), ok=false; for(let o of fs.options){ if(o.value===st.settings.fps){ o.selected=true; ok=true; } } if(!ok) document.getElementById('cFps').value=st.settings.fps; document.getElementById('rBr').value=st.settings.bitrate; document.getElementById('bVal').innerText=st.settings.bitrate+' Mbps'; document.getElementById('sFmt').value=st.settings.fmt; document.getElementById('sCap').value=st.settings.cap; document.getElementById('sTgt').value=st.settings.target; document.getElementById('sHud').value=st.settings.stats; document.getElementById('sAud').value=st.settings.audio||'Game Audio Only (320k AAC)'; document.getElementById('sCam').value=st.settings.webcam||'Camera: OFF'; if(!st.has_webcam){ document.getElementById('lblCam').innerText='Webcam (No Cam)'; document.getElementById('sCam').value='Camera: OFF'; } else { document.getElementById('lblCam').innerText='Webcam (Ready)'; } document.getElementById('tDir').value=st.settings.outdir; document.getElementById('hudSub').innerText='F7 '+st.settings.stats.split(' ').shift(); refreshMediaColors(); updSum(); }); });
function updateUIState(st){ isRec=st.is_recording; isMicMuted=!!st.mic_muted; let p=document.getElementById('pill'), cr=document.getElementById('cRec'), tr=document.getElementById('tRec'), tp=document.getElementById('tPause'); p.innerText=st.status_text; p.className='pill'+(st.paused?' pause':(st.is_recording?' rec':'')); if(st.is_recording){ cr.classList.add('active-rec'); tr.innerText='Stop & Save'; } else { cr.classList.remove('active-rec'); tr.innerText='Record'; } tp.innerText=st.paused?'Resume':'Pause'; let mp=document.getElementById('micPill'); if(mp){ mp.innerText=st.mic_muted?'MIC: MUTED (F6)':'MIC: ON (F6)'; mp.className='mic-btn'+(st.mic_muted?' muted':''); } refreshMediaColors(); if(st.stats_mode){ document.getElementById('sHud').value=st.stats_mode; document.getElementById('hudSub').innerText='F7 '+st.stats_mode.split(' ').shift(); } }
function updateTelemetryUI(t){ document.getElementById('fpsLive').innerText='FPS: '+t.fps+' ('+t.ms+'ms)'; document.getElementById('gTemp').innerText=t.gpu_t+'C | '+t.gpu_w; document.getElementById('gTxt').innerText=t.gpu_u+'% | '+t.gpu_mhz; document.getElementById('gBar').style.width=t.gpu_u+'%'; document.getElementById('cTxt').innerText=t.cpu_u+'% | '+t.cpu_ghz; document.getElementById('cBar').style.width=t.cpu_u+'%'; document.getElementById('rTxt').innerText=t.ram_str; document.getElementById('rBar').style.width=t.ram_pct+'%'; }
</script></body></html>"""

if __name__ == "__main__":
    app = ZeroLagEngine(app_folder_name="ZeroLag_NvidiaUI_v11", window_title="ZeroLag Overlay v11.4", base_width=390, drawer_width=780)
    app.start_ui(HTML_UI)
