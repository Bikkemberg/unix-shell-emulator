@echo off
cd /d "%~dp0.."
python -m src.emulator --vfs "examples/files.json" ^
  --log "logs/config_2.csv" ^
  --script "scripts/stage2_extra.txt"
if errorlevel 1 pause
