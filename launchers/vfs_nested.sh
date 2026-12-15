#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 -m src.emulator --vfs "examples/nested.json" \
  --log "logs/vfs_nested.csv" \
  --script "scripts/stage3.txt"
