@echo off
REM Runs AMOUR's watched-topic checks. Windows Task Scheduler starts this file.
cd /d "%~dp0"
call venv\Scripts\activate
python watcher.py >> watcher_output.txt 2>&1
