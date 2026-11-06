@echo off
setlocal
set "DIR=%~dp0"
if "%DIR:~-1%"=="\" set "DIR=%DIR:~0,-1%"

if exist "%DIR%\sajimora.exe" (
    "%DIR%\sajimora.exe" %*
    exit /b %ERRORLEVEL%
)
if exist "%DIR%\..\sajimora.exe" (
    "%DIR%\..\sajimora.exe" %*
    exit /b %ERRORLEVEL%
)

echo [ERROR] sajimora.exe not found.
exit /b 1
