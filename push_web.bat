@echo off
REM Commits the AMOUR web app files and pushes them to GitHub (sayedmansourfakhri/amour).
cd /d "%~dp0"
git add app.py ui.py requirements.txt server.py web render.yaml run_app.bat run_web.bat push_web.bat
git commit -m "Add custom AMOUR web app (server.py + web/), Render blueprint, restyled Streamlit UI" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -m "Claude-Session: https://claude.ai/code/session_01CZ7m8d3biFmGXmBXdSsC8M"
git push origin main
echo.
echo Done. You can close this window.
pause
