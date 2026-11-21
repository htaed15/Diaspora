@echo off
rem Telegram bot. Needs TELEGRAM_BOT_TOKEN and TELEGRAM_ADMIN_IDS in .env  (stop with Ctrl+C)
cd /d "%~dp0"
set PYTHONUTF8=1
call ".venv\Scripts\activate.bat" || (echo Run setup.bat first & pause & exit /b 1)
python manage.py runbot
pause
