@echo off
cd /d "%~dp0"
python -m src.emulator %*
if errorlevel 1 pause
