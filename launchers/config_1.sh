#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 emulator.py --vfs "examples/nested.json" --log "logs/config_1.csv" --script "scripts/stage2.txt"
