@echo off
rem Send the current code to GitHub: stage everything new, commit, push.
rem Secrets (.env), the local database and deploy.cfg are in .gitignore and never leave this computer.
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."
where git >nul 2>&1 || (echo [!] git not found. Install Git for Windows: https://git-scm.com/download/win & pause & exit /b 1)
if not exist .git (echo [!] This folder is not a git repository. Send this text to Claude. & pause & exit /b 1)

rem If one of these was ever added by mistake, take it out of the repository (the file itself stays on disk).
git rm -r --cached --quiet --ignore-unmatch .env db.sqlite3 deploy.cfg >nul 2>&1

echo === What is new ===
git add -A || goto :fail
git status --short
git diff --cached --quiet && (echo Nothing new to commit. & goto :push)

echo === Commit ===
git commit -q -m "Update %DATE% %TIME:~0,5%" || goto :fail

:push
echo === Sending to GitHub (a browser window may ask you to sign in the first time) ===
git push -u origin main || goto :fail

echo.
echo Done. The code is on GitHub.
pause
exit /b 0

:fail
echo.
echo [!] Something failed above. Copy the error text and send it to Claude.
pause
exit /b 1
