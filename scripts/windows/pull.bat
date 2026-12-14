@echo off
rem Bring this folder up to date with GitHub (branch main).
rem Run it after a pull request is merged, then run update.bat and deploy.bat.
rem Nothing is changed if this folder has edits that are not on GitHub yet.
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."

where git >nul 2>&1 || (echo [!] git not found. Install Git for Windows: https://git-scm.com/download/win & pause & exit /b 1)
if not exist .git (echo [!] This folder is not a git repository. & pause & exit /b 1)

git diff --quiet || goto :dirty
git diff --cached --quiet || goto :dirty

echo === Getting the latest main from GitHub ===
git checkout main || goto :fail
git pull --ff-only origin main || goto :fail

echo.
echo Done. Now run update.bat, then deploy.bat.
pause
exit /b 0

:dirty
echo [!] This folder has changes that are not on GitHub yet. Nothing was changed.
git status --short
pause
exit /b 1

:fail
echo.
echo [!] Something failed above. The error text is right above this line.
pause
exit /b 1
