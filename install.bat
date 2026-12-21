@echo off
rem SPDX-License-Identifier: GPL-3.0-only
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto verify
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if errorlevel 1 goto launcher
python -m venv .venv
if errorlevel 1 goto failed
goto verify
:launcher
py -3 -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if errorlevel 1 goto missing
py -3 -m venv .venv
if errorlevel 1 goto failed
:verify
".venv\Scripts\python.exe" -c "import sys;sys.exit(sys.version_info < (3,11))"
if errorlevel 1 goto missing
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "import pygame,moderngl,numpy"
if errorlevel 1 goto failed
echo Installation complete. Open launch.bat to explore.
if /i not "%~1"=="quiet" pause
exit /b 0
:missing
echo Install 64-bit Python 3.11 or newer from https://www.python.org/downloads/
echo Choose Add Python to PATH during setup. Then reopen this installer.
goto stop
:failed
echo Installation failed. Check the network, Python version and write access.
:stop
pause
exit /b 1
