#!/usr/bin/env bash
# Target-XS - builds an app for one board, or for all with --all; without --app the Smoketest
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Builds with ESP-IDF 5.5.6, the version the released images are built with. It takes, in this order: idf.py on
# the PATH; IDF_PATH (its export.sh is sourced); an ESP-IDF this script installed before in _local/; else it
# installs ESP-IDF 5.5.6 into _local/esp-idf with its tools in _local/esp-tools (needs git, python3 and the
# internet; no sudo, nothing outside this folder; esp32 and esp32s3 only). Another ESP-IDF version builds too,
# with a warning: its images are not byte for byte the released ones.
# An app is a folder with requires.yaml and its C sources in main/ - no build files; the project around it is
# boards/esp32/app. For each board: tgxs.py writes devcfg.h, devapp.h (with the layout) and sdkconfig.tgxs into
# <app>/out/<id>/gen, the app is built in <app>/out/<id>/build. One merged image per board goes to the firmware/ of
# the app's home - this folder for the apps in apps/, the app's own folder for any other - with its SHA-256 and
# address, and a report of what it takes: flash, fixed memory, stacks (<image>.size.md, tools/sizes.py).
# Each image also gets its SBOM, <image>.cdx.json (tools/sbom.py), that of an app also its Integration BOM,
# <image>.<variant>.integration.cdx.json (tools/boardbom.py: the image together with the board), and --all a page to
# look at from each, .sbom.html (tools/sbom_report.py; its web libraries are fetched once into _local/webassets).
# An app with "ui: lvgl" gets LVGL, fetched once into _local/ (tools/lvgl.py).
# A board that lacks what the app requires is skipped, with the reason, and has no image; --all writes the release
# list firmware/release_<app>_<version>.json.
# The layout is judged by governance/ (an example); TGXS_GOVERNANCE=<folder> judges by another one.
#
# How much it says: -q / --quiet only errors (on stderr) and the exit code; nothing: one line per step and
# each image; -v / --verbose also everything git, the ESP-IDF installer and idf.py say (else they go to log
# files). TGXS_VERBOSITY=quiet|normal|verbose sets it for a chain; -q / -v on the command line win.
#
#   ./build.sh ws28b                          the Smoketest for one board
#   ./build.sh --all                          both analyzers, the Smoketest and the other apps of apps/ for every board
#   ./build.sh --app ../my-app ws28b          an app in its own folder, for one board
#   ./build.sh --app ../my-app --all          and for every board it fits
#   ./build.sh --look                         the look program only (docs/onboard.html loads it into the RAM of an ESP32)
#   ./build.sh --analyzers                    the board analyzers and the probes only (one image each per chip target)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VB="${TGXS_VERBOSITY:-normal}"
APP=smoketest
MANY=1                          # --all without --app: everything a release has
args=()
while [ $# -gt 0 ]; do
    case "$1" in
        -q|--quiet) VB=quiet;;
        -v|--verbose) VB=verbose;;
        --app) [ $# -gt 1 ] || { echo "build: --app needs a name or a folder" >&2; exit 2; }; APP="$2"; MANY=0; shift;;
        *) args+=("$1");;
    esac
    shift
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
VERSION="P1V1R20"
IDF_WANT="v5.5.6"
# tgxs.py needs PyYAML and jsonschema: the environment of factory.sh has them (made here if missing), or PYTHON
VENV="$HERE/_local/venv"
[ -n "${TGXS_ENV:-}" ] && VENV="$TGXS_ENV/tgxs-venv"
[ -d "$VENV/Scripts" ] && VENV="$VENV-linux"            # as in factory.sh: that one is Windows' own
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
    # ESP-IDF's installer tries its debugger, which we do not use, and gives up when this library is missing
    if [ "$(uname -s)" = Linux ] && ! PATH="$PATH:/usr/sbin:/sbin" ldconfig -p 2>/dev/null | grep -q 'libusb-1\.0\.so\.0'; then
        die "build: the library libusb-1.0 is missing (on Debian/Ubuntu: sudo apt install libusb-1.0-0) - install it, then run this again"
    fi
    mkdir -p "$HERE/_local"
    if [ "$(cat "$HERE/_local/esp-idf.cloned" 2>/dev/null)" = "$IDF_WANT" ] && [ -f "$idf/install.sh" ]; then
        say "build: step 1 of 2 - ESP-IDF ${IDF_WANT#v} is there from the last attempt"
    else
    # a copy left half-made by an earlier attempt is made anew (only our own folders); tools already loaded are kept
    if [ -e "$idf" ]; then say "build: the copy in $idf is incomplete - making it anew"; rm -rf -- "$idf"; fi
    say "build: step 1 of 2 - ESP-IDF ${IDF_WANT#v} from github.com/espressif/esp-idf (sources and submodules, some 100 MB)"
    git clone $([ "$VB" = verbose ] && echo --progress || echo -q) --depth 1 --branch "$IDF_WANT" --recursive --shallow-submodules -c advice.detachedHead=false \
        https://github.com/espressif/esp-idf.git "$idf" || die "build: loading ESP-IDF failed - run this again"
    echo "$IDF_WANT" > "$HERE/_local/esp-idf.cloned"
    fi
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
# the SBOM of an image: what the linker really put in (tools/sbom.py)
sbom() {
    local img="$1" out="$2"; shift 2
    local took
    took="$("$PY" "$HERE/tools/sbom.py" "$@" "$img" --build "$out/build" --idf "$IDF_PATH" --idf-python "$(command -v python)" "${SBOM_MORE[@]+"${SBOM_MORE[@]}"}")" || return 1
    say "$took"
}
# the pages to look at, for the images of this version in one folder; without the internet there are none, and the build goes on
sbom_pages() {
    "$PY" "$HERE/tools/sbom_report.py" "$@" || [ $? -eq 3 ]
}
command -v idf.py >/dev/null || die "build: idf.py still not found"
have="$(idf.py --version 2>/dev/null | grep -o 'v[0-9][0-9.]*' | head -1 || true)"
[ "$have" = "$IDF_WANT" ] || echo >&2 "build: WARNING - ESP-IDF ${have:-of unknown version}, the released images are built with $IDF_WANT: these images are not byte for byte the released ones"
[ $# -eq 1 ] || { echo >&2 "usage: $0 [-q|-v] [--app <name or folder>] <board> | --all | --analyzers   (ids: $("$PY" "$HERE/tools/tgxs.py" list --ids | tr '\n' ' '))"; exit 2; }

# what tgxs knows of the app: its folder, where its images go, its name and version, how it draws
{ read -r APP_DIR; read -r APP_HOME; read -r APP_NAME; read -r APP_VERSION; read -r APP_UI; } < <("$PY" "$HERE/tools/tgxs.py" app "$APP") \
    || die "build: no app $APP"
unset TGXS_UI_LVGL
LVGL=""
if [ "$APP_UI" = lvgl ]; then
    LVGL="$("$PY" "$HERE/tools/lvgl.py")"
    export TGXS_UI_LVGL=1
fi
FW="$APP_HOME/firmware"
# does the code go with requires.yaml? Asked once, before the compiler (tools/cleaner.py); what can be healed is, and is said
if [ "$1" != --analyzers ]; then
    notes="$("$PY" "$HERE/tools/cleaner.py" "$APP_DIR/" --build)" || exit 1
    [ -z "$notes" ] || say "$notes"
fi

# One image from the parts of a build, starting at the bootloader's address, with the esptool of the ESP-IDF environment.
# That is esptool 4 or 5, as ESP-IDF's own list of versions says at the time; 4 calls the command merge_bin, 5 merge-bin.
merge_image() {
    local build="$1" target="$2" boot="$3" img="$4" word=merge-bin said
    case "$(python -c 'import esptool; print(esptool.__version__)' 2>/dev/null)" in [0-4].*) word=merge_bin;; esac
    rm -f "$img" "$img.sha256" "$img.json"
    if ! said="$(cd "$build" && python -m esptool --chip "$target" "$word" --target-offset "$boot" -o "$img" @flash_args 2>&1)" || [ ! -s "$img" ]; then
        printf '%s\n' "$said" | tail -5 >&2
        echo >&2 "build: putting the parts together failed - no $(basename "$img")"
        return 1
    fi
}

build_one() {
    local id="$1" out="$APP_DIR/out/$1" common="$HERE/boards/esp32/app" target
    target="$("$PY" "$HERE/tools/tgxs.py" target "$id")"
    mkdir -p "$out"
    local rc=0 img="$FW/${APP_NAME}_${id}_${APP_VERSION}.bin"
    "$PY" "$HERE/tools/tgxs.py" gen "$id" "$out/gen" --app "$APP_DIR/" >/dev/null || rc=$?
    if [ $rc -eq 3 ]; then
        # the app does not fit this board (tgxs said why): no image, not in the release
        rm -f "$img"* "${img%.bin}".size.* "${img%.bin}".cdx.json "${img%.bin}".sbom.html "${img%.bin}".*.integration.*
        return 3
    fi
    [ $rc -eq 0 ] || return $rc
    # the settings: every app's, the board's, LVGL's, what the manifest asks for, then the app's own where it has some (a later file wins)
    local cfg="$common/sdkconfig.common;$out/gen/sdkconfig.tgxs"
    [ -n "$LVGL" ] && cfg="$cfg;$common/sdkconfig.lvgl"
    cfg="$cfg;$out/gen/sdkconfig.needs"
    [ -f "$APP_DIR/sdkconfig.app" ] && cfg="$cfg;$APP_DIR/sdkconfig.app"
    # a changed one must reach the build: the generated sdkconfig is made anew
    if [ -f "$out/sdkconfig" ]; then
        local f IFS=';'
        for f in $cfg; do [ "$f" -nt "$out/sdkconfig" ] && rm -f "$out/sdkconfig"; done
        unset IFS
    fi
    local args=(-C "$common" -B "$out/build" -D SDKCONFIG="$out/sdkconfig" -D SDKCONFIG_DEFAULTS="$cfg" -D TGXS_GEN="$out/gen"
                -D TGXS_APP_DIR="$APP_DIR" -D TGXS_APP_NAME="$APP_NAME" -D TGXS_APP_VERSION="$APP_VERSION" -D TGXS_LVGL="$LVGL")
    [ -f "$out/sdkconfig" ] || logrun "$out/set-target.log" idf.py "${args[@]}" set-target "$target" || { tail -20 "$out/set-target.log" >&2; return 1; }
    logrun "$out/build.log" idf.py "${args[@]}" build || { grep -E "error:|warning:" "$out/build.log" | sort -u | head -40 >&2 || true; echo >&2 "build of $APP_NAME for $id failed (log: $out/build.log)"; return 1; }

    local boot=0x0
    [ "$target" = "esp32" ] && boot=0x1000
    # one image for the release, starting at the bootloader's address (esptool from the ESP-IDF environment)
    mkdir -p "$FW"
    merge_image "$out/build" "$target" "$boot" "$img" || return 1
    ( cd "$FW" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"app": "%s", "device": "%s", "target": "%s", "version": "%s", "target_xs": "%s", "address": "%s", "file": "%s"}\n' \
        "$APP_NAME" "$id" "$target" "$APP_VERSION" "$VERSION" "$boot" "$(basename "$img")" > "$img.json"
    say "$id: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, write at $boot)"
    local took
    took="$(python "$HERE/tools/sizes.py" "$out/build" "$out/gen" "$out/sdkconfig" "$APP_NAME" "$id" "$APP_VERSION" "${img%.bin}")" && say "$took"
    local SBOM_MORE=(--app-dir "$APP_DIR" --board "$id" --lvgl "$LVGL")
    sbom "$img" "$out" "$APP_NAME" "$target" "$APP_VERSION" || return 1
    # with the board it runs on: the Integration BOM (tools/boardbom.py)
    took="$("$PY" "$HERE/tools/boardbom.py" integrate "${img%.bin}.cdx.json" --board "$id" --app "$APP_DIR/")" || return 1
    say "$took"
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
    merge_image "$out/build" "$target" "$boot" "$img" || return 1
    ( cd "$HERE/firmware" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"analyzer": true, "target": "%s", "version": "%s", "address": "%s", "file": "%s"}\n' \
        "$target" "$VERSION" "$boot" "$(basename "$img")" > "$img.json"
    say "analyzer $target: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, write at $boot)"
    local SBOM_MORE=()
    sbom "$img" "$out" analyzer "$target" "$VERSION"
}

# the look program: pictures on a display that cannot be asked, for docs/onboard.html; in the RAM only, for the ESP32
build_look() {
    local dir="$HERE/boards/esp32/look" out="$HERE/boards/esp32/look/out" img="$HERE/firmware/look_esp32_${VERSION}.bin"
    mkdir -p "$out" "$HERE/firmware"
    "$PY" "$HERE/tools/tgxs.py" boards esp32 "$out/gen" >/dev/null
    [ ! "$dir/sdkconfig.base" -nt "$out/sdkconfig" ] && [ ! "$dir/sdkconfig.esp32" -nt "$out/sdkconfig" ] || rm -f "$out/sdkconfig"
    local args=(-C "$dir" -B "$out/build" -D SDKCONFIG="$out/sdkconfig" -D SDKCONFIG_DEFAULTS="$dir/sdkconfig.base;$dir/sdkconfig.esp32" -D TGXS_GEN="$out/gen")
    [ -f "$out/sdkconfig" ] || logrun "$out/set-target.log" idf.py "${args[@]}" set-target esp32 || { tail -20 "$out/set-target.log" >&2; return 1; }
    logrun "$out/build.log" idf.py "${args[@]}" build || { grep -E "error:|undefined ref|overflowed" "$out/build.log" | sort -u | head -40 >&2 || true; echo >&2 "build of the look program failed (log: $out/build.log)"; return 1; }
    cp "$out/build/look.bin" "$img"
    ( cd "$HERE/firmware" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"look": true, "target": "esp32", "version": "%s", "address": "ram", "file": "%s"}\n' "$VERSION" "$(basename "$img")" > "$img.json"
    say "look program: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, for the RAM)"
    local SBOM_MORE=()
    sbom "$img" "$out" look esp32 "$VERSION"
}

# the probe: the analyzer as a program for the RAM, one image per chip target; loaded by "factory probe", never flashed
build_probe() {
    local target="$1" dir="$HERE/boards/esp32/probe" out="$HERE/boards/esp32/probe/out/$1"
    mkdir -p "$out"
    "$PY" "$HERE/tools/tgxs.py" boards "$target" "$out/gen" >/dev/null
    if [ -f "$out/sdkconfig" ] && { [ "$dir/sdkconfig.base" -nt "$out/sdkconfig" ] || [ "$dir/sdkconfig.$target" -nt "$out/sdkconfig" ]; }; then
        rm -f "$out/sdkconfig"
    fi
    local args=(-C "$dir" -B "$out/build" -D SDKCONFIG="$out/sdkconfig" -D SDKCONFIG_DEFAULTS="$dir/sdkconfig.base;$dir/sdkconfig.$target" -D TGXS_GEN="$out/gen")
    [ -f "$out/sdkconfig" ] || logrun "$out/set-target.log" idf.py "${args[@]}" set-target "$target" || { tail -20 "$out/set-target.log" >&2; return 1; }
    logrun "$out/build.log" idf.py "${args[@]}" build || { grep -E "error:|undefined ref|overflowed" "$out/build.log" | sort -u | head -40 >&2 || true; echo >&2 "build of the $target probe failed (log: $out/build.log)"; return 1; }
    mkdir -p "$HERE/firmware"
    local img="$HERE/firmware/probe_${target}_${VERSION}.bin"
    cp "$out/build/probe.bin" "$img"
    ( cd "$HERE/firmware" && sha256sum "$(basename "$img")" > "$(basename "$img").sha256" )
    printf '{"probe": true, "target": "%s", "version": "%s", "address": "ram", "boards": [%s], "file": "%s"}\n' "$target" "$VERSION" \
        "$(grep -o '/\*id\*/ "[^"]*"' "$out/gen/probeboards.h" | cut -d' ' -f2 | paste -sd, | sed 's/,/, /g')" "$(basename "$img")" > "$img.json"
    say "probe $target: firmware/$(basename "$img") ($(stat -c %s "$img") bytes, for the RAM)"
    local SBOM_MORE=()
    sbom "$img" "$out" probe "$target" "$VERSION"
}

# the release list: every board in turn, built or skipped with the reason
release_list() {
    local f="$FW/release_${APP_NAME}_${APP_VERSION}.json" first=1 id
    mkdir -p "$FW"
    {
        printf '{\n  "app": "%s",\n  "version": "%s",\n  "target_xs": "%s",\n  "magic": "%s",\n  "boards": [\n' "$APP_NAME" "$APP_VERSION" "$VERSION" "$("$PY" -c 'import sys; sys.path.insert(0, sys.argv[1]); import tgxs; print(tgxs.MAGIC)' "$HERE/tools")"
        for id in $("$PY" "$HERE/tools/tgxs.py" list --ids); do
            [ $first -eq 1 ] || printf ',\n'
            first=0
            if [ -f "$FW/${APP_NAME}_${id}_${APP_VERSION}.bin" ]; then
                printf '    {"board": "%s", "built": true, "file": "%s_%s_%s.bin", "sha256": "%s", "size": {"flash": %s, "ram": %s}, "layout": %s}' "$id" "$APP_NAME" "$id" "$APP_VERSION" \
                    "$(cut -d' ' -f1 "$FW/${APP_NAME}_${id}_${APP_VERSION}.bin.sha256")" \
                    $("$PY" -c 'import json, sys; r = json.load(open(sys.argv[1])); print(r["image"], r["ram"])' "$FW/${APP_NAME}_${id}_${APP_VERSION}.size.json") \
                    "$("$PY" "$HERE/tools/resolve.py" "$APP_DIR/" --summary "$id")"
            else
                printf '    {"board": "%s", "built": false, "reason": "%s"}' "$id" \
                    "$("$PY" "$HERE/tools/tgxs.py" gen "$id" "$APP_DIR/out/$id/gen" --app "$APP_DIR/" 2>&1 >/dev/null | sed 's/^.*skipped for [^:]*: //; s/"/\\"/g')"
            fi
        done
        printf '\n  ]\n}\n'
    } > "$f"
    say "release list: firmware/$(basename "$f")"
}

case "$1" in
    --all)
        [ "$MANY" = 0 ] || for t in esp32 esp32s3; do build_analyzer "$t"; build_probe "$t"; done
        [ "$MANY" = 0 ] || build_look
        for id in $("$PY" "$HERE/tools/tgxs.py" list --ids); do
            rc=0
            build_one "$id" || rc=$?
            [ $rc -eq 0 ] || [ $rc -eq 3 ] || exit $rc
        done
        release_list
        if [ "$MANY" = 1 ]; then sbom_pages "$FW"/*_"$VERSION".cdx.json "$FW"/*_"$VERSION".*.integration.cdx.json; else sbom_pages "$FW"/"$APP_NAME"_*_"$APP_VERSION".cdx.json "$FW"/"$APP_NAME"_*_"$APP_VERSION".*.integration.cdx.json; fi
        # the other apps of this folder, each on its own
        [ "$MANY" = 0 ] || for a in "$HERE"/apps/*/requires.yaml; do
            a="$(basename "$(dirname "$a")")"
            [ "$a" = "$APP_NAME" ] || "$HERE/build.sh" --app "$a" --all || exit 1
        done ;;
    --analyzers)
        for t in esp32 esp32s3; do build_analyzer "$t"; build_probe "$t"; done ;;
    --look)
        build_look ;;
    *)
        rc=0
        build_one "$1" || rc=$?
        exit $rc ;;
esac
