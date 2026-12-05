@echo off
REM Commits the AMOUR web app and pushes it to GitHub. Render redeploys automatically.
cd /d "%~dp0"
git add server.py accounts.py web requirements.txt render.yaml run_web.bat run_app.bat app.py ui.py push_web.bat
git commit -m "Redesign AMOUR: new brand and logo, landing page, guest mode, accounts, library, sharing, settings" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -m "Claude-Session: https://claude.ai/code/session_01CZ7m8d3biFmGXmBXdSsC8M"
git push origin main
echo.
echo Done. Render will redeploy in a few minutes. You can close this window.
pause
