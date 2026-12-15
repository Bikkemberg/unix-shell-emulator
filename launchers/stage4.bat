@echo off
cd /d "%~dp0.."
python emulator.py --vfs "examples/nested.json" --log "logs/stage4.csv" --script "scripts/stage4.txt"
if errorlevel 1 pause
