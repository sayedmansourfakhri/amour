@echo off
REM Starts the AMOUR custom web app at http://127.0.0.1:8600
cd /d "%~dp0"
call venv\Scripts\activate
python server.py
pause
