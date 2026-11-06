@echo off
setlocal
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

if exist "%ROOT%\sajimora.exe" (
    "%ROOT%\sajimora.exe" %*
    exit /b %ERRORLEVEL%
)

echo [ERROR] sajimora.exe not found at %ROOT%\sajimora.exe
exit /b 1
