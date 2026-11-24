@echo off
rem Show what is running on the server and the last messages of the bot and the worker.
cd /d "%~dp0"

rem ssh: Windows has it built in; if not, Git for Windows brings its own.
where ssh >nul 2>&1 && goto :tools_ok
if exist "%ProgramFiles%\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%ProgramFiles%\Git\usr\bin"
if exist "%LocalAppData%\Programs\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%LocalAppData%\Programs\Git\usr\bin"
:tools_ok
where ssh >nul 2>&1 || (echo [!] ssh not found. Install Git for Windows. & pause & exit /b 1)

if not exist deploy.cfg (echo [!] No deploy.cfg yet. Run deploy.bat first. & pause & exit /b 1)
set /p SERVER=<deploy.cfg
if "%SERVER%"=="" (echo [!] deploy.cfg is empty. Delete it and run deploy.bat. & pause & exit /b 1)

echo === Server %SERVER% (the server password is asked once) ===
rem A bot token, if one ever shows up in the messages, is replaced with TOKEN-HIDDEN.
ssh root@%SERVER% "cd /root/diaspora && (docker compose ps -a; echo --- BOT ---; docker compose logs --no-color --tail=40 bot; echo --- WORKER ---; docker compose logs --no-color --tail=25 worker) 2>&1 | sed -E 's/[0-9]{8,10}:[A-Za-z0-9_-]{30,}/TOKEN-HIDDEN/g'"

echo.
echo Copy the text above and send it to Claude.
pause
