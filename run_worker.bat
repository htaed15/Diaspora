@echo off
rem Background worker: translations, channel posts, digests, owner reports  (stop with Ctrl+C)
cd /d "%~dp0"
set PYTHONUTF8=1
call ".venv\Scripts\activate.bat" || (echo Run setup.bat first & pause & exit /b 1)
python manage.py runworker
pause
