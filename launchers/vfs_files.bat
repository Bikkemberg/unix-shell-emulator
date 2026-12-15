@echo off
cd /d "%~dp0.."
python emulator.py --vfs "examples/files.json" --log "logs/vfs_files.csv" --script "scripts/stage3.txt"
if errorlevel 1 pause
