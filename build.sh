#!/usr/bin/env bash
# Target-XS - builds the Smoketest app for one board, or for all with --all
# Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Builds with ESP-IDF 5.5.6, the version the released images are built with. It takes, in this order: idf.py on
# the PATH; IDF_PATH (its export.sh is sourced); an ESP-IDF this script installed before in _local/; else it
# installs ESP-IDF 5.5.6 into _local/esp-idf with its tools in _local/esp-tools (needs git, python3 and the
# internet; no sudo, nothing outside this folder; esp32 and esp32s3 only). Another ESP-IDF version builds too,
# with a warning: its images are not byte for byte the released ones.
# For each board: tgxs.py writes devcfg.h, sdkconfig.tgxs and devcfg.json into apps/smoketest/out/<id>/gen,
# the app is built in apps/smoketest/out/<id>/build, and out/<id> receives the three flash parts plus parts.json
# (for 'factory flash <id>'). One merged image per board goes to firmware/ with its SHA-256 and address.
# What the app needs is in apps/smoketest/requires.yaml: a board that lacks a requirement is skipped, with the
# reason, and has no image; --all writes the release list firmware/release_smoketest_<version>.json.
# The layout is judged by governance/ (an example); TGXS_GOVERNANCE=<folder> judges by another one.
#
# How much it says: -q / --quiet only errors (on stderr) and the exit code; nothing: one line per step and
# each image; -v / --verbose also everything git, the ESP-IDF installer and idf.py say (else they go to log
# files). TGXS_VERBOSITY=quiet|normal|verbose sets it for a chain; -q / -v on the command line win.
#
#   ./build.sh ws28b        one board
#   ./build.sh --all        both analyzers and every board in boards/esp32/devices/
#   ./build.sh --analyzers  the board analyzers only (one image per chip target)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VB="${TGXS_VERBOSITY:-normal}"
args=()
for a in "$@"; do
    case "$a" in -q|--quiet) VB=quiet;; -v|--verbose) VB=verbose;; *) args+=("$a");; esac
done
set -- "${args[@]+"${args[@]}"}"
export TGXS_VERBOSITY="$VB"
say() { [ "$VB" = quiet ] || echo "$@"; }
die() { echo "$@" >&2; exit 1; }
# run a command into a log file; with -v also on the screen
logrun() {
    local log="$1"; shift
    if [ "$VB" = verbose ]; then "$@" 2>&1 | tee "$log"; else "$@" > "$log" 2>&1; fi
}
VERSION="P1V1R8"
IDF_WANT="v5.5.6"
# tgxs.py needs PyYAML and jsonschema: the environment of factory.sh has them (made here if missing), or PYTHON
VENV="$HERE/_local/venv"
[ -n "${TGXS_ENV:-}" ] && VENV="$TGXS_ENV/tgxs-venv"
PY="${PYTHON:-}"
if [ -z "$PY" ]; then
    if ! [ -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -c "import yaml, jsonschema" 2>/dev/null; then
        say "build: the Python environment of the tools is missing - factory.sh makes it"
        "$HERE/factory.sh" list >/dev/null
    fi
    PY="$VENV/bin/python"
fi
"$PY" -c "import yaml, jsonschema" 2>/dev/null || die "build: $PY lacks PyYAML/jsonschema"

idf_install() {
    local idf="$HERE/_local/esp-idf" tools="$HERE/_local/esp-tools"
    say "build: ESP-IDF not found - installing ESP-IDF ${IDF_WANT#v} into $idf (one time only)"
    command -v git >/dev/null || die "build: git is missing - install it with your package manager, then run this again"
    command -v python3 >/dev/null || die "build: python3 is missing - install it with your package manager, then run this again"
    python3 -c "import venv, ensurepip" 2>/dev/null || die "build: python3 has no venv/ensurepip (on Debian/Ubuntu: the package python3-venv) - install it, then run this again"
    # a copy left half-made by an earlier attempt is made anew (only our own folders)
    if [ -e "$idf" ]; then say "build: the copy in $idf is incomplete - making it anew"; rm -rf -- "$idf"; fi
    [ -e "$tools" ] && rm -rf -- "$tools"
    mkdir -p "$HERE/_local"
    say "build: step 1 of 2 - ESP-IDF ${IDF_WANT#v} from github.com/espressif/esp-idf (sources and submodules, some 100 MB)"
    git clone $([ "$VB" = verbose ] && echo --progress || echo -q) --depth 1 --branch "$IDF_WANT" --recursive --shallow-submodules -c advice.detachedHead=false \
        https://github.com/espressif/esp-idf.git "$idf"
    say "build: step 2 of 2 - its tools for esp32 and esp32s3 (compiler, cmake, ninja, Python packages; several 100 MB)"
    IDF_TOOLS_PATH="$tools" logrun "$HERE/_local/esp-idf-install.log" "$idf/install.sh" esp32,esp32s3 \
        || { tail -20 "$HERE/_local/esp-idf-install.log" >&2; die "build: installing the tools failed (log: _local/esp-idf-install.log)"; }
    # on Linux ESP-IDF expects cmake and ninja from the system; where they are missing, its own copies
    for t in cmake ninja; do
        command -v "$t" >/dev/null && continue
        say "build: $t is missing - taking ESP-IDF's own"
        IDF_TOOLS_PATH="$tools" python3 "$idf/tools/idf_tools.py" install "$t" >> "$HERE/_local/esp-idf-install.log" 2>&1 \
            || die "build: installing $t failed (log: _local/esp-idf-install.log)"
    done
    echo "$IDF_WANT" > "$HERE/_local/esp-idf.ready"
    say "build: ESP-IDF ${IDF_WANT#v} installed"
}

idf_env() {
    command -v idf.py >/dev/null && return 0
    if [ -n "${IDF_PATH:-}" ] && [ -f "$IDF_PATH/export.sh" ]; then
        . "$IDF_PATH/export.sh" >/dev/null 2>&1 || die "build: $IDF_PATH/export.sh failed - run it by hand to see why"
        return 0
    fi
    [ -f "$HERE/_local/esp-idf.ready" ] || idf_install
    export IDF_TOOLS_PATH="$HERE/_local/esp-tools"
    . "$HERE/_local/esp-idf/export.sh" >/dev/null 2>&1 || die "build: _local/esp-idf/export.sh failed - delete _local/esp-idf.ready to install anew"
}
idf_env
command -v idf.py >/dev/null || die "build: idf.py still not found"
have="$(idf.py --version 2>/dev/null | grep -o 'v[0-9][0-9.]*' | head -1 || true)"
[ "$have" = "$IDF_WANT" ] || echo >&2 "build: WARNING - ESP-IDF ${have:-of unknown version}, the released images are built with $IDF_WANT: these images are not byte for byte the released ones"
[ $# -eq 1 ] || { echo >&2 "usage: $0 [-q|-v] <device-id> | --all | --analyzers   (ids: $("$PY" "$HERE/tools/tgxs.py" list --ids | tr '\n' ' '))"; exit 2; }

build_one() {
    local id="$1" out="$HERE/apps/smoketest/out/$1" target
    target="$("$PY" "$HERE/tools/tgxs.py" target "$id")"
    mkdir -p "$out"
    local rc=0
    "$PY" "$HERE/tools/tgxs.py" gen "$id" "$out/gen" --app smoketest >/dev/null || rc=$?
    if [ $rc -eq 3 ]; then
        # the app does not fit this board (tgxs said why): no image, not in the release
        rm -f "$HERE/firmware/smoketest_${id}_${VERSION}".bin*
        return 3
    fi
    [ $rc -eq 0 ] || return $rc
    # a changed device file must reach the build: the generated sdkconfig is made anew from it
    if [ -f "$out/sdkconfig" ] && { [ "$out/gen/sdkconfig.tgxs" -nt "$out/sdkconfig" ] || [ "$HERE/apps/smoketest/sdkconfig.base" -nt "$out/sdkconfig" ]; }; then
        rm -f "$out/sdkconfig"
    fi
    local args=(-C "$HERE/apps/smoketest" -B "$out/build" -D SDKCONFIG="$out/sdkconfig"
                -D SDKCONFIG_DEFAULTS="$HERE/apps/smoketest/sdkconfig.base;$out/gen/sdkconfig.tgxs" -D TGXS_GEN="$out/gen")
    [ -f "$out/sdkconfig" ] || logrun "$out/set-target.log" idf.py "${args[@]}" set-target "$target" || { tail -20 "$out/set-target.log" >&2; return 1; }
    logrun "$out/build.log" idf.py "${args[@]}" build || { tail -40 "$out/build.log" >&2; echo >&2 "build of $id failed (log: $out/build.log)"; return 1; }

    local boot=0x0
    [ "$target" = "esp32" ] && boot=0x1000
    cp "$out/build/bootloader/bootloader.bin" "$out/bootloader.bin"
    cp "$out/build/partition_table/partition-table.bin" "$out/partition-table.bin"
    cp "$out/build/smoketest.bin" "$out/smoketest.bin"
    cat > "$out/parts.json" <<JSON
{
  "device": "$id",
  "target": "$target",
  "version": "$VERSION",
  "magic": "TGXS-$VERSION-20261226",
  "parts": [
    {"address": "$boot", "file": "bootloader.bin"},
    {"address": "0x8000", "file": "partition-table.bin"},
    {"address": "0x10000", "file": "smoketest.bin"}
  ]
}
JSON
    # one image for the release, starting at the bootloader's address (esptool from the ESP-IDF environment)
    mkdir -p "$HERE/firmware"
    local img="$HERE/firmware/smoketest_${id}_${VERSION}.bin"
    ( cd "$out/build" && python -m esptool --chip "$target" merge-bin --target-offset "$boot" -o "$img" @flash_args 2>&1 >/dev/null | { grep -v "Deprecated: Option" >&2 || true; } )
    ( cd "$HERE/firmware" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"device": "%s", "target": "%s", "version": "%s", "address": "%s", "file": "%s"}\n' \
        "$id" "$target" "$VERSION" "$boot" "$(basename "$img")" > "$img.json"
    say "$id: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, write at $boot)"
}

# the board analyzer: one image per chip target with the guards of all boards of that target
build_analyzer() {
    local target="$1" out="$HERE/boards/esp32/analyzer/out/$1"
    mkdir -p "$out"
    "$PY" "$HERE/tools/tgxs.py" boards "$target" "$out/gen" >/dev/null
    if [ -f "$out/sdkconfig" ] && { [ "$HERE/boards/esp32/analyzer/sdkconfig.base" -nt "$out/sdkconfig" ] || [ "$HERE/boards/esp32/analyzer/sdkconfig.$target" -nt "$out/sdkconfig" ]; }; then
        rm -f "$out/sdkconfig"
    fi
    local args=(-C "$HERE/boards/esp32/analyzer" -B "$out/build" -D SDKCONFIG="$out/sdkconfig"
                -D SDKCONFIG_DEFAULTS="$HERE/boards/esp32/analyzer/sdkconfig.base;$HERE/boards/esp32/analyzer/sdkconfig.$target" -D TGXS_GEN="$out/gen")
    [ -f "$out/sdkconfig" ] || logrun "$out/set-target.log" idf.py "${args[@]}" set-target "$target" || { tail -20 "$out/set-target.log" >&2; return 1; }
    logrun "$out/build.log" idf.py "${args[@]}" build || { tail -40 "$out/build.log" >&2; echo >&2 "build of the $target analyzer failed (log: $out/build.log)"; return 1; }
    local boot=0x0
    [ "$target" = "esp32" ] && boot=0x1000
    mkdir -p "$HERE/firmware"
    local img="$HERE/firmware/analyzer_${target}_${VERSION}.bin"
    ( cd "$out/build" && python -m esptool --chip "$target" merge-bin --target-offset "$boot" -o "$img" @flash_args 2>&1 >/dev/null | { grep -v "Deprecated: Option" >&2 || true; } )
    ( cd "$HERE/firmware" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"analyzer": true, "target": "%s", "version": "%s", "address": "%s", "file": "%s"}\n' \
        "$target" "$VERSION" "$boot" "$(basename "$img")" > "$img.json"
    say "analyzer $target: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, write at $boot)"
}

# the release list: every board in turn, built or skipped with the reason
release_list() {
    local f="$HERE/firmware/release_smoketest_${VERSION}.json" first=1 id
    mkdir -p "$HERE/firmware"
    {
        printf '{\n  "app": "smoketest",\n  "version": "%s",\n  "magic": "TGXS-%s-20261226",\n  "boards": [\n' "$VERSION" "$VERSION"
        for id in $("$PY" "$HERE/tools/tgxs.py" list --ids); do
            [ $first -eq 1 ] || printf ',\n'
            first=0
            if [ -f "$HERE/firmware/smoketest_${id}_${VERSION}.bin" ]; then
                printf '    {"board": "%s", "built": true, "file": "smoketest_%s_%s.bin", "sha256": "%s", "layout": %s}' "$id" "$id" "$VERSION" \
                    "$(cut -d' ' -f1 "$HERE/firmware/smoketest_${id}_${VERSION}.bin.sha256")" \
                    "$("$PY" "$HERE/tools/resolve.py" smoketest --summary "$id")"
            else
                printf '    {"board": "%s", "built": false, "reason": "%s"}' "$id" \
                    "$("$PY" "$HERE/tools/tgxs.py" match smoketest "$id" | sed 's/^.*skipped: //')"
            fi
        done
        printf '\n  ]\n}\n'
    } > "$f"
    say "release list: firmware/$(basename "$f")"
}

case "$1" in
    --all)
        for t in esp32 esp32s3; do build_analyzer "$t"; done
        for id in $("$PY" "$HERE/tools/tgxs.py" list --ids); do
            rc=0
            build_one "$id" || rc=$?
            [ $rc -eq 0 ] || [ $rc -eq 3 ] || exit $rc
        done
        release_list ;;
    --analyzers)
        for t in esp32 esp32s3; do build_analyzer "$t"; done ;;
    *)
        rc=0
        build_one "$1" || rc=$?
        exit $rc ;;
esac
