#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 emulator.py --vfs "examples/minimal.json" --log "logs/vfs_minimal.csv" --script "scripts/stage3.txt"
