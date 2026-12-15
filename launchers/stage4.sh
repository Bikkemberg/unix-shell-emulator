#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 emulator.py --vfs "examples/nested.json" --log "logs/stage4.csv" --script "scripts/stage4.txt"
