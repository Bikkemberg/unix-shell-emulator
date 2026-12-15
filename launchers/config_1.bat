@echo off
cd /d "%~dp0.."
python emulator.py --vfs "examples/nested.json" --log "logs/config_1.csv" --script "scripts/stage2.txt"
if errorlevel 1 pause
