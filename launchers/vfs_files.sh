#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 -m src.emulator --vfs "examples/files.json" \
  --log "logs/vfs_files.csv" \
  --script "scripts/stage3.txt"
