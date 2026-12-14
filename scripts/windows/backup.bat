@echo off
rem Copy the database and the uploaded photos from the server to this computer (folder backups\DATE).
rem The server keeps its own nightly copies too, but they live on the same server: if the server dies, so do they.
rem Run it once a week. How to restore a copy: see the file about the server (ZAPUSK_NA_SERVERE).
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."

where ssh >nul 2>&1 && goto :tools_ok
if exist "%ProgramFiles%\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%ProgramFiles%\Git\usr\bin"
if exist "%LocalAppData%\Programs\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%LocalAppData%\Programs\Git\usr\bin"
:tools_ok
where ssh >nul 2>&1 || (echo [!] ssh not found. Install Git for Windows. & pause & exit /b 1)

if not exist deploy.cfg (echo [!] No deploy.cfg yet. Run deploy.bat first. & pause & exit /b 1)
set /p SERVER=<deploy.cfg
if "%SERVER%"=="" (echo [!] deploy.cfg is empty. Delete it and run deploy.bat. & pause & exit /b 1)

for /f %%D in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set "TODAY=%%D"
set "TARGET=backups\%TODAY%"
if not exist "%TARGET%" mkdir "%TARGET%"

echo === Copying from %SERVER% to %TARGET% (the server password is asked twice) ===
echo --- database ---
ssh root@%SERVER% "cd /root/diaspora && docker compose exec -T db pg_dump -U community community | gzip" > "%TARGET%\db.sql.gz" || goto :fail
echo --- photos and videos ---
ssh root@%SERVER% "cd /root/diaspora && docker compose exec -T web tar -czf - -C /app media" > "%TARGET%\media.tar.gz" || goto :fail

for %%F in ("%TARGET%\db.sql.gz") do if %%~zF LSS 1000 goto :fail
echo.
echo Done: %TARGET%
dir "%TARGET%"
rem copies older than 8 weeks are removed
powershell -NoProfile -Command "Get-ChildItem backups -Directory | Where-Object { $_.Name -match '^\d{4}-\d{2}-\d{2}$' -and $_.CreationTime -lt (Get-Date).AddDays(-56) } | Remove-Item -Recurse -Force" >nul 2>&1
if "%1"=="auto" exit /b 0
pause
exit /b 0

:fail
echo.
echo [!] The copy did not work. Copy the error text above and send it to Claude.
if "%1"=="auto" exit /b 1
pause
exit /b 1
