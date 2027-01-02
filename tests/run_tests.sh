#!/usr/bin/env bash
# Target-XS - runs every test; the QEMU test skips itself where QEMU or esptool are missing
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$HERE/.."
PY="${PYTHON:-}"
[ -n "$PY" ] || { [ -x "$ROOT/_local/venv-linux/bin/python" ] && PY="$ROOT/_local/venv-linux/bin/python"; } || true
[ -n "$PY" ] || { [ -x "$ROOT/_local/venv/bin/python" ] && PY="$ROOT/_local/venv/bin/python"; } || true
[ -n "$PY" ] || PY=python3
export FACTORY_PYTHON="${FACTORY_PYTHON:-$PY}"
rc=0
"$PY" "$ROOT/tools/tgxs.py" check || rc=1
for t in test_tgxs.py test_variants.py test_sbom.py test_boms.py test_live.py test_resolve.py test_cleaner.py test_idle.py test_clockapp.py test_datasheet.py test_buildtools.py test_smoketest_host.py test_imagecheck.py test_timezones.py test_clock.py test_options.py test_onboard.py test_site.py test_apps.py test_factory_qemu.py test_apps_qemu.py; do
    echo "== $t"
    "$PY" "$HERE/$t" || rc=1
done
[ $rc -eq 0 ] && echo "ALL PASS" || echo "FAIL"
exit $rc
