@echo off
cd /d "%~dp0.."
python -m src.emulator --vfs "examples/nested.json" ^
  --log "logs/stage4.csv" ^
  --script "scripts/stage4.txt"
if errorlevel 1 pause
