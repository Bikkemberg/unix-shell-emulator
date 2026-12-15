#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 -m src.emulator --vfs "examples/files.json" \
  --log "logs/config_2.csv" \
  --script "scripts/stage2_extra.txt"
