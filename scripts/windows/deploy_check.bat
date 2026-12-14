@echo off
rem Pack the project exactly as deploy.bat does and list the files, without sending anything to the server.
call "%~dp0deploy.bat" check
