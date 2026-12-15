@echo off
cd /d "%~dp0.."
python -m src.emulator --vfs "examples/minimal.json" ^
  --log "logs/vfs_minimal.csv" ^
  --script "scripts/stage3.txt"
if errorlevel 1 pause
