@echo off
rem SPDX-License-Identifier: GPL-3.0-only
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto start
call install.bat quiet
if errorlevel 1 exit /b 1
:start
set "mode="
if /i "%~1"=="--smoke" set "mode=--smoke"
".venv\Scripts\python.exe" -B main.py %mode%
if errorlevel 1 (
    echo The atlas stopped. See the message above or run install.bat again.
    pause
    exit /b 1
)
exit /b 0
