#!/usr/bin/env python3
# Target-XS - time zones: every zone of the database, worked out by the boards' C code, against Python's zoneinfo
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Needs a C compiler and the Python package tzdata (in tools/requirements.txt). For each zone every change
# until 2099 is found with zoneinfo, and the offset one second before it, at it, and once a month is compared.
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
KEEP = os.path.join(ROOT, "boards", "esp32", "timekeep")
FAILS = []
END = 4070908800            # 2099-01-01


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


C = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tz.h"
int main(void) {
    char name[64]; long long t; int m, want, bad = 0; long n = 0;
    const char* junk[] = {"", "CET", "CET-1CEST", "CET-1CEST,M3.5.0", "CET-1CEST,M13.5.0,M10.5.0", "CET-1CEST,M3.6.0,M10.5.0",
                          "CET-1CEST,M3.5.0,M10.5.0x", "<+01-1", "CET-999", "C1", "CET-1CEST,M3.5.7,M10.5.0", 0};
    for (int i = 0; junk[i]; i++) if (tz_rule_offset(junk[i], 1800000000, &m)) printf("JUNK taken: %s\n", junk[i]);
    if (tz_rule("Europe/Nowhere") || tz_offset("Europe/Nowhere", 1800000000, &m)) printf("JUNK zone taken\n");
    while (scanf("%63s %lld %d", name, &t, &want) == 3) {
        n++;
        if (!tz_offset(name, t, &m) || m != want) { if (bad++ < 20) printf("BAD %s %lld want %d got %d\n", name, t, want, m); }
    }
    printf("compared %ld bad %d\n", n, bad);
    return 0;
}
'''


def main():
    try:
        import tzdata
        import zoneinfo
    except ImportError:
        print("skip  the package tzdata is missing")
        return 0
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "mktz.py"), "--check"], capture_output=True, text=True)
    ok(r.returncode == 0, "the files made from the database are up to date (%s)" % (r.stdout + r.stderr).strip().splitlines()[-1])
    db = json.load(open(os.path.join(ROOT, "catalog", "timezones.json"), encoding="utf-8"))
    ok(len(db["zones"]) > 550 and {"Europe/Berlin", "Asia/Tokyo", "America/New_York", "UTC"} <= set(db["zones"]), "the database has the world's zones (%d)" % len(db["zones"]))
    ok(max(map(len, db["zones"])) < 40 and max(map(len, db["rules"])) < 64 and len(db["rules"]) < 256, "names, rules and their number fit the boards' limits")
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc or db["iana"] != tzdata.IANA_VERSION:
        print("skip  comparison: %s" % ("no C compiler" if not gcc else "tzdata here is IANA %s, the database %s" % (tzdata.IANA_VERSION, db["iana"])))
    else:
        zoneinfo.reset_tzpath(to=[])                    # the package, not the system's own files
        want = []
        changes = 0
        for name in db["zones"]:
            z = zoneinfo.ZoneInfo.no_cache(name)
            off = lambda t: int(datetime.fromtimestamp(t, timezone.utc).astimezone(z).utcoffset().total_seconds() // 60)
            t = db["since_utc"]
            o = off(t)
            want.append((name, t, o))
            while t < END:
                u = t + 5 * 86400                       # steps short enough for Ramadan-type changes
                p = off(u)
                if p != o:
                    lo, hi = t, u
                    while hi - lo > 1:
                        mid = (lo + hi) // 2
                        lo, hi = (mid, hi) if off(mid) == o else (lo, mid)
                    want += [(name, lo, o), (name, hi, p)]
                    changes += 1
                if (u // 86400) % 6 == 0:
                    want.append((name, u, p))
                t, o = u, p
        tmp = tempfile.mkdtemp()
        try:
            src = os.path.join(tmp, "t.c")
            open(src, "w").write(C)
            exe = os.path.join(tmp, "t")
            subprocess.check_call([gcc, "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(KEEP, "include"), src,
                                   os.path.join(KEEP, "tz.c"), os.path.join(KEEP, "tz_data.c"), "-o", exe])
            got = subprocess.run([exe], input="\n".join("%s %d %d" % w for w in want), capture_output=True, text=True).stdout.strip()
        finally:
            shutil.rmtree(tmp)
        ok(got == "compared %d bad 0" % len(want), "%d zones, %d changes until 2099, each to the second: %s" % (len(db["zones"]), changes, got))
    print("test_timezones: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
