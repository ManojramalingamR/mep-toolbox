@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 launch_gui.py
) else (
  python launch_gui.py
)
if errorlevel 1 pause
