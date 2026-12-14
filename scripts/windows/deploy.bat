@echo off
rem Upload the project to the server and (re)start it there.
rem First run asks for the server IP address (saved to deploy.cfg) and, on the server,
rem for the domain, bot token and admin login. Later runs just update the site.
rem "deploy.bat check" (or deploy_check.bat) only packs the project and lists the files: nothing is uploaded.
rem The scripts live in scripts\windows and work from the project root.
cd /d "%~dp0..\.."

rem ssh, scp and tar: Windows has them built in; if not, Git for Windows brings its own.
where ssh >nul 2>&1 && goto :tools_ok
for /f "delims=" %%G in ('where git 2^>nul') do set "GITCMD=%%~dpG" & goto :git_found
:git_found
if defined GITCMD if exist "%GITCMD%..\usr\bin\ssh.exe" set "PATH=%PATH%;%GITCMD%..\usr\bin"
if exist "%ProgramFiles%\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%ProgramFiles%\Git\usr\bin"
if exist "%LocalAppData%\Programs\Git\usr\bin\ssh.exe" set "PATH=%PATH%;%LocalAppData%\Programs\Git\usr\bin"
:tools_ok
where ssh >nul 2>&1 || (echo [!] ssh not found. Install Git for Windows or turn on: Windows Settings - Optional features - OpenSSH Client. & pause & exit /b 1)
where scp >nul 2>&1 || (echo [!] scp not found. Install Git for Windows or turn on: Windows Settings - Optional features - OpenSSH Client. & pause & exit /b 1)
where tar >nul 2>&1 || (echo [!] tar not found. Install Git for Windows. & pause & exit /b 1)

if exist deploy.cfg goto :have_server
set /p "SERVER=Server IP address: "
>deploy.cfg echo %SERVER%
:have_server
set /p SERVER=<deploy.cfg
if "%SERVER%"=="" (echo [!] deploy.cfg is empty. Delete it and run again. & pause & exit /b 1)

echo === Packing the project ===
rem The archive is written one folder up, with a relative name: scp and tar from Git
rem read a path with a drive letter (C:\...) as a server address.
set "PACK=../diaspora_deploy.tgz"
set "PACK_WIN=..\diaspora_deploy.tgz"
del "%PACK_WIN%" >nul 2>&1
tar -czf "%PACK%" --exclude=.venv --exclude=venv --exclude=.git --exclude=.env --exclude=*.sqlite3 --exclude=__pycache__ --exclude=staticfiles --exclude=media --exclude=backups --exclude=deploy.cfg --exclude=server_logs.txt --exclude=.idea --exclude=.vscode --exclude=.ruff_cache . || goto :fail
if /i "%~1"=="check" goto :check_only

echo === Uploading to %SERVER% (the server password is asked twice: upload, then start) ===
scp "%PACK%" root@%SERVER%:/root/diaspora.tgz || goto :fail

echo === Starting on the server ===
ssh -t root@%SERVER% "mkdir -p /root/diaspora && cd /root/diaspora && find . -mindepth 1 -maxdepth 1 ! -name .env ! -name backups -exec rm -rf {} + && tar -xzf /root/diaspora.tgz --no-same-owner -C /root/diaspora && sed -i 's/\r$//' deploy/server_setup.sh && bash deploy/server_setup.sh" || goto :fail

del "%PACK_WIN%" >nul 2>&1
echo.
echo Done.
pause
exit /b 0

:check_only
echo === Check only: these files would be sent to %SERVER%. Nothing was uploaded. ===
tar -tzf "%PACK%"
del "%PACK_WIN%" >nul 2>&1
echo.
echo Done (check only).
pause
exit /b 0

:fail
del "%PACK_WIN%" >nul 2>&1
echo.
echo [!] Something failed above. The error text is right above this line.
pause
exit /b 1
