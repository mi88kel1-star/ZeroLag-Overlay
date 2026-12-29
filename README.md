\# ZeroLag Overlay v11.4 — Zero-Copy GPU Game Recorder \& Telemetry HUD



\*\*ZeroLag Overlay\*\* is a lightweight, zero-lag Windows 10/11 game \& screen recorder built in Python + WebView2 + FFmpeg. It uses \*\*DirectX Desktop Duplication (`ddagrab`)\*\* with \*\*True Zero-Copy GPU encoding (`av1\_nvenc` / `hevc\_nvenc` / `h264\_nvenc`)\*\* to preserve maximum in-game FPS while recording with \*\*320 kbps WASAPI Stereo Audio\*\*.



\## Key Features

\- \*\*Zero-Copy GPU Pipeline:\*\* Captures DirectX frames directly on the GPU without CPU/RAM roundtrips on native resolution, plus automatic resolution scaling (`8K`, `4K`, `2K`, `1080p`, `9:16 Shorts`).

\- \*\*Multi-Encoder Auto-Detection:\*\* Supports `av1\_nvenc` (RTX 40/50), `hevc\_nvenc`, `h264\_nvenc`, AMD AMF (`hevc\_amf`/`h264\_amf`), Intel QuickSync (`qsv`), and CPU fallback (`libx264`).

\- \*\*True Segment Pause \& Auto-Pause (`F10`):\*\* Pauses and resumes seamlessly into a single concatenated file. Automatically pauses when switching away from the game in `Game Only` mode or when Windows UAC / Login / Credential prompts appear.

\- \*\*Privacy Mode (`Game Only`):\*\* Hides the overlay panel, HUD badge, and Windows cursor from recordings using `SetWindowDisplayAffinity`.

\- \*\*Live Hardware Telemetry (`F7`):\*\* Displays real-time Refresh/FPS, Frame Time (`ms`), GPU Load / Temp / Power (`W`) / Clock (`MHz`), CPU Load / Clock (`GHz`) / Power (`W`), and System RAM usage + speed (`MHz`).

\- \*\*Audio \& Webcam PiP \*(Community Testing / PRs Welcome)\*:\*\* Supports `Game Audio Only (320k AAC)`, `Game + Mic (Mixed)`, `Game + Mic (2 Tracks)`, and auto-detected DirectShow Webcam Picture-in-Picture overlay.



\## Global Hotkeys



| Shortcut | Action |

| :--- | :--- |

| \*\*`F9`\*\* | Start Recording |

| \*\*`F8`\*\* | Stop \& Save Recording |

| \*\*`F10`\*\* | Pause / Resume Recording |

| \*\*`F11`\*\* | Instant PNG Screenshot |

| \*\*`F7`\*\* | Cycle Top-Right Telemetry HUD |

| \*\*`F6`\*\* | Mute / Unmute Microphone |

| \*\*`Alt + X`\*\* | Hide / Show Sidebar Overlay |

| \*\*`Ctrl + Shift + X`\*\* | Exit Application |



\## Requirements \& Running from Source

1\. \*\*Windows 10 / 11\*\* with \*\*FFmpeg\*\* installed and added to system `PATH`.

2\. Install Python dependencies:

&#x20;  ```bash

&#x20;  pip install -r requirements.txt

&#x20;  ```

3\. Run the application:

&#x20;  ```bash

&#x20;  python zerolag\_ui.py

&#x20;  ```

4\. Build standalone `.exe`:

&#x20;  ```bash

&#x20;  pyinstaller --windowed --noconsole --onefile --collect-all webview --collect-all keyboard --collect-all pyaudiowpatch --name ZeroLag\_Overlay zerolag\_ui.py

&#x20;  ```

\## License \& Terms of Use

This project is free and open-source for \*\*personal and educational use only\*\*. \*\*Commercial use, resale, or monetization of this software or its compiled binaries is strictly prohibited\*\* without explicit written permission from the author. See the `LICENSE` file for full terms.




## Windows SmartScreen / Smart App Control Note
- **Running the `.exe`:** If SmartScreen appears, click **More info** -> **Run anyway** (or right-click -> **Properties** -> check **Unblock**).
- **Windows 11 Smart App Control:** If unsigned `.exe` files are blocked, double-click **`START_ZEROLAG.bat`** to launch directly from source.
