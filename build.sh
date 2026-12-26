#!/usr/bin/env bash
# Target-XS - builds the Smoketest app for one board, or for all with --all
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Needs ESP-IDF 5.5 (IDF_PATH set, idf.py on the PATH, e.g. after ". $IDF_PATH/export.sh").
# For each board: tgxs.py writes devcfg.h, sdkconfig.tgxs and devcfg.json into apps/smoketest/out/<id>/gen,
# the app is built in apps/smoketest/out/<id>/build, and out/<id> receives the three flash parts plus parts.json
# (for 'factory flash <id>'). One merged image per board goes to firmware/ with its SHA-256 and address.
# What the app needs is in apps/smoketest/requires.yaml: a board that lacks a requirement is skipped, with the
# reason, and has no image; --all writes the release list firmware/release_smoketest_<version>.json.
#
#   ./build.sh ws28b        one board
#   ./build.sh --all        both analyzers and every board in boards/esp32/devices/
#   ./build.sh --analyzers  the board analyzers only (one image per chip target)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VERSION="P1V1R1"
# tgxs.py needs PyYAML and jsonschema: the venv of factory.sh has them, else PYTHON or python3
PY="${PYTHON:-}"
[ -n "$PY" ] || { [ -x "$HERE/_local/venv/bin/python" ] && PY="$HERE/_local/venv/bin/python"; } || true
[ -n "$PY" ] || PY=python3
"$PY" -c "import yaml, jsonschema" 2>/dev/null || { echo "$PY lacks PyYAML/jsonschema: run ./factory.sh list once (makes _local/venv) or set PYTHON"; exit 1; }

command -v idf.py >/dev/null || { echo "idf.py not found: set up ESP-IDF 5.5 first (see README.md, 'Building')"; exit 1; }
[ $# -eq 1 ] || { echo "usage: $0 <device-id> | --all | --analyzers   (ids: $("$PY" "$HERE/tools/tgxs.py" list --ids | tr '\n' ' '))"; exit 2; }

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
    [ -f "$out/sdkconfig" ] || idf.py "${args[@]}" set-target "$target" >"$out/set-target.log" 2>&1 || { tail -20 "$out/set-target.log"; return 1; }
    idf.py "${args[@]}" build >"$out/build.log" 2>&1 || { tail -40 "$out/build.log"; echo "build of $id failed (log: $out/build.log)"; return 1; }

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
  "magic": "TGXS-$VERSION-20261225",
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
    echo "$id: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, write at $boot)"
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
    [ -f "$out/sdkconfig" ] || idf.py "${args[@]}" set-target "$target" >"$out/set-target.log" 2>&1 || { tail -20 "$out/set-target.log"; return 1; }
    idf.py "${args[@]}" build >"$out/build.log" 2>&1 || { tail -40 "$out/build.log"; echo "build of the $target analyzer failed (log: $out/build.log)"; return 1; }
    local boot=0x0
    [ "$target" = "esp32" ] && boot=0x1000
    mkdir -p "$HERE/firmware"
    local img="$HERE/firmware/analyzer_${target}_${VERSION}.bin"
    ( cd "$out/build" && python -m esptool --chip "$target" merge-bin --target-offset "$boot" -o "$img" @flash_args 2>&1 >/dev/null | { grep -v "Deprecated: Option" >&2 || true; } )
    ( cd "$HERE/firmware" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"analyzer": true, "target": "%s", "version": "%s", "address": "%s", "file": "%s"}\n' \
        "$target" "$VERSION" "$boot" "$(basename "$img")" > "$img.json"
    echo "analyzer $target: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, write at $boot)"
}

# the release list: every board in turn, built or skipped with the reason
release_list() {
    local f="$HERE/firmware/release_smoketest_${VERSION}.json" first=1 id
    mkdir -p "$HERE/firmware"
    {
        printf '{\n  "app": "smoketest",\n  "version": "%s",\n  "magic": "TGXS-%s-20261225",\n  "boards": [\n' "$VERSION" "$VERSION"
        for id in $("$PY" "$HERE/tools/tgxs.py" list --ids); do
            [ $first -eq 1 ] || printf ',\n'
            first=0
            if [ -f "$HERE/firmware/smoketest_${id}_${VERSION}.bin" ]; then
                printf '    {"board": "%s", "built": true, "file": "smoketest_%s_%s.bin", "sha256": "%s"}' "$id" "$id" "$VERSION" \
                    "$(cut -d' ' -f1 "$HERE/firmware/smoketest_${id}_${VERSION}.bin.sha256")"
            else
                printf '    {"board": "%s", "built": false, "reason": "%s"}' "$id" \
                    "$("$PY" "$HERE/tools/tgxs.py" match smoketest "$id" | sed 's/^.*skipped: //')"
            fi
        done
        printf '\n  ]\n}\n'
    } > "$f"
    echo "release list: firmware/$(basename "$f")"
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
