@echo off
cd /d "%~dp0"
set PY=
where py >nul 2>&1 && set PY=py -3
if not defined PY where python >nul 2>&1 && set PY=python
if not defined PY (
  echo Python 3.10+ not found. Install from python.org then reinstall. > install.log
  exit /b 1
)
%PY% -m venv venv >> install.log 2>&1
venv\Scripts\python.exe -m pip install --upgrade pip >> install.log 2>&1
venv\Scripts\python.exe -m pip install fastapi uvicorn yt-dlp imageio-ffmpeg librespot requests >> install.log 2>&1
exit /b %ERRORLEVEL%
