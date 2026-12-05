@echo off
REM Commits AMOUR (code, README, docs, report) and pushes it to GitHub.
cd /d "%~dp0"
git add -A server.py accounts.py web requirements.txt render.yaml run_web.bat run_app.bat app.py ui.py push_web.bat README.md docs .gitignore "Project Documentation" "AI LAB Proposal.pdf" AMOUR_Final_Report.docx AMOUR_Final_Report.pdf
git commit -m "Add README, diagrams, screenshots and final project report" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -m "Claude-Session: https://claude.ai/code/session_01CZ7m8d3biFmGXmBXdSsC8M"
git push origin main
echo.
echo Done. You can close this window.
pause
