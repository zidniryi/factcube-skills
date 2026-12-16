@echo off
set PYTHONUTF8=1
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Python is not set up, run: python pasang.py
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0kubus.py" %*
