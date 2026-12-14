@echo off
rem Open the server settings file (/root/diaspora/.env) in an editor on the server.
rem You type or paste the secret values yourself; nothing from this file is saved on this computer
rem and Claude never sees it.
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."

rem ssh: Windows has it built in; if not, Git for Windows brings its own.
where ssh >nul 2>&1 && goto :tools_ok
for /f "delims=" %%G in ('where git 2^>nul') do set "GITCMD=%%~dpG" & goto :git_found
:git_found
if defined GITCMD if exist "%GITCMD%..\usr\bin\ssh.exe" set "PATH=%PATH%;%GITCMD%..\usr\bin"
if exist "%ProgramFiles%\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%ProgramFiles%\Git\usr\bin"
if exist "%LocalAppData%\Programs\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%LocalAppData%\Programs\Git\usr\bin"
:tools_ok
where ssh >nul 2>&1 || (echo [!] ssh not found. Install Git for Windows. & pause & exit /b 1)

if not exist deploy.cfg (echo [!] No deploy.cfg yet. Run deploy.bat first. & pause & exit /b 1)
set /p SERVER=<deploy.cfg
if "%SERVER%"=="" (echo [!] deploy.cfg is empty. Delete it and run deploy.bat. & pause & exit /b 1)

echo === Settings file on %SERVER% (the server password is asked once) ===
echo.
echo   In the editor:
echo     find a line     Ctrl+W, type the name (for example ANTHROPIC), Enter
echo     paste           right mouse button
echo     save            Ctrl+O, then Enter
echo     exit            Ctrl+X
echo.
pause
ssh -t root@%SERVER% "nano /root/diaspora/.env"
if errorlevel 1 (echo. & echo [!] The editor did not open or closed with an error. Copy the text above and send it to Claude. & pause & exit /b 1)

echo.
echo Closed. If you changed something, run deploy.bat now so the server starts using it.
pause
