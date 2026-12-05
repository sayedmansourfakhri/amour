@echo off
REM Starts the AMOUR web app. Double-click this file.
cd /d "%~dp0"
call venv\Scripts\activate
python -m streamlit run app.py
pause
