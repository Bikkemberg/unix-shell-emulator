@echo off
cd /d "%~dp0.."
python -m src.emulator --vfs "examples/nested.json" ^
  --log "logs/stage5.csv" ^
  --script "scripts/stage5.txt"
if errorlevel 1 pause
