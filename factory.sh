#!/usr/bin/env bash
# Target-XS - factory backup / restore / Smoketest flashing (Linux, macOS)
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#   ./factory.sh ports                    the serial ports; the board is marked
#   ./factory.sh backup                   the one board found, or: ./factory.sh backup --port /dev/ttyUSB0
#   ./factory.sh list
#   ./factory.sh flash ws43b              refused without a backup of exactly this board
#   ./factory.sh restore backups/<file>.bin
# Everything stays in this folder: the Python environment in _local/venv, backups in backups/. No sudo:
# if the port is not readable, it says which group to join.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VENV="$HERE/_local/venv"
READY="$VENV/tgxs-ready-P1V1R1.txt"
if [ ! -f "$READY" ]; then
    # an environment left half-made by an earlier attempt is made anew (only our own folder)
    [ -d "$VENV" ] && { echo "factory: the environment in $VENV is incomplete - making it anew"; rm -r -- "$VENV"; }
    PY="$(command -v python3 || true)"
    [ -n "$PY" ] || { echo "factory: python3 not found - install it with your package manager"; exit 1; }
    echo "factory: making the environment $VENV"
    "$PY" -m venv "$VENV"
    if ! "$VENV/bin/python" -m pip install -q --disable-pip-version-check \
            --only-binary=PyYAML,cryptography,cffi,tibs,rpds-py -r "$HERE/tools/requirements.txt"; then
        echo "factory: the packages could not be installed with $PY - no ready-made package for this Python version"
        rm -r -- "$VENV"
        exit 1
    fi
    echo "Target-XS P1V1R1: environment complete" > "$READY"
fi
for a in "$@"; do
    case "$a" in /dev/*) if [ -e "$a" ] && [ ! -r "$a" ]; then
        echo "factory: $a is not readable for $(id -un); join its group ($(stat -c %G "$a" 2>/dev/null || echo dialout)) and log in again"; exit 1; fi;; esac
done
exec "$VENV/bin/python" "$HERE/tools/factory.py" "$@"
