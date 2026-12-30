@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py -3 DCS-Settings-for-Dummies.py %* & goto end)
where python >nul 2>nul && (python DCS-Settings-for-Dummies.py %* & goto end)
echo Python is not installed. Get it from https://www.python.org/downloads/
echo or download the ready-made .exe from the Releases page of this project.
:end
if errorlevel 1 pause
