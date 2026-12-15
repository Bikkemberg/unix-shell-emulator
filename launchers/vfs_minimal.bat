@echo off
cd /d "%~dp0.."
python emulator.py --vfs "examples/minimal.json" --log "logs/vfs_minimal.csv" --script "scripts/stage3.txt"
if errorlevel 1 pause
