@echo off
cd /d "%~dp0"
pip install -q pywebview keyboard psutil pyaudiowpatch
start "" pythonw.exe zerolag_ui.py
