@echo off
rem First run: virtual environment, dependencies, database, demo data, tests.
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."
set PYTHONUTF8=1

set "PY=python"
where py >nul 2>nul
if %errorlevel%==0 set "PY=py -3"

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo [!] Need Python 3.12 or newer: https://www.python.org/downloads/
  echo     During install tick "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo === Creating virtual environment .venv ===
  %PY% -m venv .venv || goto :fail
)
call ".venv\Scripts\activate.bat"

echo === Installing dependencies ===
python -m pip install --upgrade pip
pip install -r requirements.txt || goto :fail

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo === Created .env from .env.example ===
)

echo === Database ===
python manage.py makemigrations catalog --noinput || goto :fail
python manage.py migrate || goto :fail

echo === Hungary: cities, categories, demo businesses ===
python manage.py seed_hu --demo || goto :fail

echo === Tests ===
python manage.py test catalog bot web || goto :fail

echo.
echo === Create the admin login (username and password for /admin) ===
python manage.py createsuperuser

echo.
echo Done. Start the site with run_site.bat
pause
exit /b 0

:fail
echo.
echo [!] Something failed above. Copy the error text and send it to Claude.
pause
exit /b 1
