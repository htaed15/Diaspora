@echo off
rem After a code update: dependencies, database changes, demo data, tests.
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."
set PYTHONUTF8=1
call ".venv\Scripts\activate.bat" || (echo Run setup.bat first & pause & exit /b 1)

echo === Dependencies ===
pip install -r requirements.txt || goto :fail

echo === Database changes ===
python manage.py makemigrations catalog --noinput || goto :fail
python manage.py migrate || goto :fail
python manage.py seed_hu --demo || goto :fail
python manage.py seed_europe || goto :fail

echo === Tests ===
python manage.py test catalog bot web || goto :fail

echo.
echo Done. Start the site with run_site.bat
pause
exit /b 0

:fail
echo.
echo [!] Something failed above. Copy the error text and send it to Claude.
pause
exit /b 1
