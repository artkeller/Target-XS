#!/usr/bin/env python3
# Target-XS - time zone database: made from the IANA time zone data, for the PC tools, the boards and the web page
# Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/mktz.py            write catalog/timezones.json, boards/esp32/timekeep/tz_data.c and docs/settime.html
    python tools/mktz.py --check    nothing is written; exit code 1 if one of them is not what this would write
    python tools/mktz.py --update   as without an option, but only if the installed tzdata is another IANA release

Source: the Python package tzdata (the compiled IANA time zone database, published by the Python project). No
rule is typed in by hand here. For every zone name the package lists, the rule for the time from the date of
the database on is taken over: the POSIX TZ string at the end of the zone's file, which says the offset and,
where there is daylight saving time, on which days it starts and ends. A zone whose file has changes after that
date which the rule does not cover gets these changes as a list (for 2026f: Cuba, Gaza, Hebron).
Times before the date of the database are not covered: a clock that shows one is not set.
"""
import argparse
import datetime
import importlib.resources
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
JSON = os.path.join(ROOT, "catalog", "timezones.json")
CDATA = os.path.join(ROOT, "boards", "esp32", "timekeep", "tz_data.c")
PAGE = os.path.join(ROOT, "docs", "settime.html")
TEMPLATE = os.path.join(HERE, "settime.template.html")
VERSION = "P1V1R16"
MAGIC = "TGXS-P1V1R16-20261229"
COPYRIGHT = "(C) 2026 Thomas Walloschke, secon trust consult"


def _tzif(data):
    """transitions [(utc, offset in seconds)], the offset before the first one, and the rule at the end"""
    def head(o):
        return struct.unpack(">6l", data[o + 20:o + 44])
    isut, isstd, leap, n, types, chars = head(0)
    o = 44 + n * 5 + types * 6 + chars + leap * 8 + isstd + isut          # past the 32-bit part
    isut, isstd, leap, n, types, chars = head(o)
    o += 44
    at = struct.unpack(">%dq" % n, data[o:o + 8 * n])
    idx = data[o + 8 * n:o + 9 * n]
    tt = [struct.unpack(">lbb", data[o + 9 * n + 6 * i:o + 9 * n + 6 * i + 6])[0] for i in range(types)]
    return [(t, tt[i]) for t, i in zip(at, idx)], tt[0], data.rstrip(b"\n").rsplit(b"\n", 1)[-1].decode("ascii")


def build(since):
    """the database for the time from <since> (a date, UTC) on"""
    import tzdata
    base = importlib.resources.files("tzdata")
    names = sorted((base / "zones").read_text(encoding="ascii").split())
    t0 = int(datetime.datetime(since.year, since.month, since.day, tzinfo=datetime.timezone.utc).timestamp())
    zones, fixed = {}, {}
    for name in names:
        trans, before, rule = _tzif((base / "zoneinfo").joinpath(*name.split("/")).read_bytes())
        if not rule:
            sys.exit("mktz: %s has no rule at its end" % name)
        zones[name] = rule
        later = [(t, o) for t, o in trans if t > t0]
        if later:
            now = [o for t, o in trans if t <= t0]
            fixed[name] = [[t0, (now[-1] if now else before) // 60]] + [[t, o // 60] for t, o in later]
    rules = sorted(set(zones.values()))
    return {"$note": "made by tools/mktz.py - not edited by hand", "version": VERSION, "magic": MAGIC, "copyright": COPYRIGHT,
            "iana": tzdata.IANA_VERSION, "since": since.isoformat(), "since_utc": t0, "rules": rules,
            "zones": {n: rules.index(r) for n, r in zones.items()}, "fixed": fixed}


def as_json(db):
    out = ["{"]
    for k in ("$note", "version", "magic", "copyright", "iana", "since", "since_utc"):
        out.append("  %s: %s," % (json.dumps(k), json.dumps(db[k])))
    out.append('  "rules": [\n%s\n  ],' % ",\n".join("    " + json.dumps(r) for r in db["rules"]))
    out.append('  "zones": {\n%s\n  },' % ",\n".join("    %s: %d" % (json.dumps(n), i) for n, i in db["zones"].items()))
    out.append('  "fixed": {\n%s\n  }' % ",\n".join("    %s: %s" % (json.dumps(n), json.dumps(v, separators=(",", ":"))) for n, v in db["fixed"].items()))
    return "\n".join(out + ["}", ""])


def as_c(db):
    q = json.dumps
    out = ["// Target-XS - time zone database IANA %s for the boards: made by tools/mktz.py, not edited by hand" % db["iana"],
           "// Version: %s | Magic: %s | ID: P=TGXS O=SECON-TC U=<login at runtime>" % (VERSION, MAGIC),
           "// " + COPYRIGHT, '#include "tz.h"', "",
           "const char* const TZ_IANA = %s;" % q(db["iana"]),
           "const int64_t TZ_SINCE = %d;     // %s, UTC" % (db["since_utc"], db["since"]),
           "const int TZ_ZONES_N = %d;" % len(db["zones"]), "",
           "const char* const TZ_RULES[] = {"]
    out += ["    %s," % q(r) for r in db["rules"]] + ["};", "",
           "// the zone names in order, each ended by a zero byte; TZ_RULE_OF has the rule of each", "const char TZ_NAMES[] ="]
    out += ['    "%s\\0"' % n for n in db["zones"]]
    out[-1] += ";"
    ix = list(db["zones"].values())
    out += ["", "const uint8_t TZ_RULE_OF[] = {"] + ["    %s," % ", ".join(map(str, ix[i:i + 24])) for i in range(0, len(ix), 24)] + ["};", ""]
    # zones with the same list share it
    lists = {}
    for n, v in db["fixed"].items():
        lists.setdefault(json.dumps(v), []).append(n)
    for k, (v, ns) in enumerate(lists.items()):
        items = ["{%d, %d}" % (t, o) for t, o in json.loads(v)]
        out += ["// %s" % ", ".join(ns), "static const tz_change_t CH%d[] = {" % k]
        out += ["    %s," % ", ".join(items[i:i + 6]) for i in range(0, len(items), 6)] + ["};"]
    out += ["", "const tz_fixed_t TZ_FIXED[] = {"]
    for k, (v, ns) in enumerate(lists.items()):
        out += ["    {%s, CH%d, %d}," % (q(n), k, len(json.loads(v))) for n in ns]
    out += ["    {0, 0, 0},", "};", ""]
    return "\n".join(out)


def as_page(db):
    d = {k: db[k] for k in ("iana", "since_utc", "rules", "zones", "fixed")}
    t = open(TEMPLATE, encoding="utf-8").read()
    return t.replace("/*TZDB*/null", json.dumps(d, separators=(",", ":"))).replace("<!--MADE-->", "<!-- made by tools/mktz.py from tools/settime.template.html, not edited by hand -->")


def main():
    ap = argparse.ArgumentParser(description="time zone database (Target-XS %s)" % VERSION)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true")
    a = ap.parse_args()
    try:
        import tzdata
    except ImportError:
        sys.exit("mktz: the Python package tzdata is missing (tools/requirements.txt has it)")
    have = json.load(open(JSON, encoding="utf-8")) if os.path.isfile(JSON) else None
    if a.update and have and have["iana"] == tzdata.IANA_VERSION:
        print("mktz: IANA %s is in the repository already" % have["iana"])
        return 0
    if a.check and have and have["iana"] != tzdata.IANA_VERSION:
        print("mktz: the repository has IANA %s, the installed tzdata is %s - only the files made from the JSON are compared"
              % (have["iana"], tzdata.IANA_VERSION))
        db = have
    else:
        # the date of the database stays as long as the IANA release does
        since = datetime.date.fromisoformat(have["since"]) if have and have["iana"] == tzdata.IANA_VERSION else datetime.datetime.now(datetime.timezone.utc).date()
        db = build(since)
    rc = 0
    for path, text in ((JSON, as_json(db)), (CDATA, as_c(db)), (PAGE, as_page(db))):
        old = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        rel = os.path.relpath(path, ROOT)
        if a.check:
            if old != text:
                print("mktz: %s is not what tools/mktz.py writes" % rel)
                rc = 1
        elif old != text:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print("mktz: %s written" % rel)
    print("mktz: IANA %s from %s on: %d zones, %d rules, %d zones with their own list of changes%s"
          % (db["iana"], db["since"], len(db["zones"]), len(db["rules"]), len(db["fixed"]), "" if rc or not a.check else " - up to date"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
