@echo off
cd /d "%~dp0.."
python emulator.py --vfs "examples/nested.json" --log "logs/stage5.csv" --script "scripts/stage5.txt"
if errorlevel 1 pause
