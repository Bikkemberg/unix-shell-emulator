@echo off
cd /d "%~dp0.."
python emulator.py --vfs "examples/nested.json" --log "logs/vfs_nested.csv" --script "scripts/stage3.txt"
if errorlevel 1 pause
