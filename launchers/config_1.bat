@echo off
cd /d "%~dp0.."
python -m src.emulator --vfs "examples/nested.json" ^
  --log "logs/config_1.csv" ^
  --script "scripts/stage2.txt"
if errorlevel 1 pause
