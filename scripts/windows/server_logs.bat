@echo off
rem Show what is running on the server: containers, memory and disk, the last messages of the bot and
rem the worker, form submissions and errors of the site, sign-in problems, errors of the web server (Caddy).
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."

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
rem Times in the messages are UTC (Budapest winter time minus one hour).
rem The answer is saved to server_logs.txt in the project root and shown here.
ssh root@%SERVER% "cd /root/diaspora && (date -u; uptime; docker compose ps -a; echo --- MEMORY AND DISK ---; free -m; df -h / | tail -1; dmesg -T 2>/dev/null | grep -i -E 'out of memory|killed process' | tail -5; echo --- BOT ---; docker compose logs --no-color --tail=40 bot; echo --- WORKER ---; docker compose logs --no-color --tail=25 worker; echo --- SITE: forms sent and errors, last 36 hours ---; docker compose logs --no-color --timestamps --since 36h web | grep -E 'POST /my/|HTTP/[0-9.]+. [45][0-9][0-9] |Traceback|Error|WORKER|Booting worker|Killed' | tail -80; echo --- SITE: sign-in problems, last 36 hours ---; docker compose logs --no-color --timestamps --since 36h web | grep -E 'web\.views_login|web\.google|web\.telegram' | cut -c1-500 | tail -30; echo --- CADDY: errors, last 36 hours ---; docker compose logs --no-color --timestamps --since 36h caddy | grep -i -E 'error|too large|aborted|reset' | cut -c1-600 | tail -30) 2>&1 | sed -E 's/[0-9]{8,10}:[A-Za-z0-9_-]{30,}/TOKEN-HIDDEN/g'" > server_logs.txt
type server_logs.txt

echo.
echo Saved to server_logs.txt in the project folder.
pause
