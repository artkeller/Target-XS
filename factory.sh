#!/usr/bin/env bash
# Target-XS - factory backup / restore / Smoketest flashing (Linux, macOS)
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#   ./factory.sh ports                    the serial ports; the board is marked
#   ./factory.sh backup                   the one board found, or: ./factory.sh backup --port /dev/ttyUSB0
#   ./factory.sh list
#   ./factory.sh flash ws43b              refused without a backup of exactly this board
#   ./factory.sh settime                  set the board's clock from this computer; says how it was found
#   ./factory.sh options                  look for parts added to the board, keep the result there
#   ./factory.sh recal                    erase the stored touch calibration; the board calibrates again
#   ./factory.sh restore backups/<file>.bin
# How much it says: -q / --quiet only errors and the exit code (questions are still asked); nothing: one line
# per step and the result; -v / --verbose also everything pip and esptool say, with progress bars.
# TGXS_VERBOSITY=quiet|normal|verbose sets it for a chain; -q / -v on the command line win.
# Everything stays in this folder: the Python environment in _local/venv, pip's download cache in
# _local/pip-cache, backups in backups/. No sudo: if the port is not readable, it says which group to join.
# Optional, set by you: TGXS_ENV=<folder> keeps the environment there (in <folder>/tgxs-venv), so a new
# release uses it again as long as tools/requirements.txt is the same. Without it nothing is kept outside
# this folder.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VB="${TGXS_VERBOSITY:-normal}"
for a in "$@"; do
    case "$a" in -q|--quiet) VB=quiet;; -v|--verbose) VB=verbose;; esac
done
say() { [ "$VB" = quiet ] || echo "$@"; }
if [ -n "${TGXS_ENV:-}" ]; then
    BASE="$TGXS_ENV"; VENV="$BASE/tgxs-venv"
else
    BASE="$HERE/_local"; VENV="$BASE/venv"
fi
[ -d "$VENV/Scripts" ] && VENV="$VENV-linux"      # one folder for Windows and WSL: that one is Windows' own
export PIP_CACHE_DIR="$BASE/pip-cache"
READY="$VENV/tgxs-requirements.txt"
if ! { [ -f "$READY" ] && cmp -s "$READY" "$HERE/tools/requirements.txt"; }; then
    say "factory: first start - setting up the Python environment for the tools (one time only)"
    say "         where:    $VENV"
    [ -n "${TGXS_ENV:-}" ] && say "         (TGXS_ENV is set: a later release with the same packages uses it again)"
    # an environment left half-made, or made for other packages, is made anew (only our own folder)
    if [ -d "$VENV" ]; then say "factory: the environment there is incomplete or for other packages - making it anew"; rm -r -- "$VENV"; fi
    say "factory: step 1 of 3 - looking for Python 3.10 or newer"
    PY="$(command -v python3 || true)"
    [ -n "$PY" ] || { echo "factory: python3 not found - install it with your package manager" >&2; exit 1; }
    "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "factory: $PY is older than 3.10" >&2; exit 1; }
    say "         found:    $PY"
    say "factory: step 2 of 3 - making the environment"
    mkdir -p "$BASE"
    "$PY" -m venv "$VENV"
    say "factory: step 3 of 3 - loading the packages from the internet (esptool, pyserial, PyYAML, jsonschema, tzlocal"
    say "         and what they need); this takes a minute or two, each package is shown as it comes"
    pipargs=(--disable-pip-version-check --only-binary=PyYAML,cryptography,cffi,tibs,rpds-py -r "$HERE/tools/requirements.txt")
    case "$VB" in
        verbose) "$VENV/bin/python" -m pip install "${pipargs[@]}" || true;;
        quiet)   "$VENV/bin/python" -m pip install -q "${pipargs[@]}" || true;;
        *)       { "$VENV/bin/python" -m pip install --progress-bar off "${pipargs[@]}" || true; } | { grep -E '^(Collecting|Successfully)' || true; };;
    esac
    if ! "$VENV/bin/python" -c "import esptool, serial, yaml, jsonschema, tzlocal, tzdata" 2>/dev/null; then
        echo "factory: the packages could not be installed with $PY - no ready-made package for this Python version" >&2
        rm -r -- "$VENV"
        exit 1
    fi
    cp "$HERE/tools/requirements.txt" "$READY"
    say "factory: environment ready - from now on this step is skipped"
fi
for a in "$@"; do
    case "$a" in /dev/*) if [ -e "$a" ] && [ ! -r "$a" ]; then
        echo "factory: $a is not readable for $(id -un); join its group ($(stat -c %G "$a" 2>/dev/null || echo dialout)) and log in again"; exit 1; fi;; esac
done
export TGXS_VERBOSITY="$VB"
exec "$VENV/bin/python" "$HERE/tools/factory.py" "$@"
