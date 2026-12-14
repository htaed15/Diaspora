@echo off
rem Site http://127.0.0.1:8000/ and admin http://127.0.0.1:8000/admin/  (stop with Ctrl+C)
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."
set PYTHONUTF8=1
call ".venv\Scripts\activate.bat" || (echo Run setup.bat first & pause & exit /b 1)
start "" "http://127.0.0.1:8000/"
start "" "http://127.0.0.1:8000/admin/"
python manage.py runserver
pause
