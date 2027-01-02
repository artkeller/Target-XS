#!/usr/bin/env python3
# Target-XS - the data sheet and the test plan: both languages alike, numbers and references right
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS = os.path.join(ROOT, "docs")
fails = 0


def check(what, ok, more=""):
    global fails
    fails += not ok
    print("%s %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else ": %s" % (more,)))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


version = re.search(r"\*\*(P\d+V\d+R\d+)\*\*", read("VERSION.md")).group(1)
zones = json.loads(read("catalog", "timezones.json"))
sheet, sheet_de = read("docs", "DATASHEET.md"), read("docs", "DATASHEET.de.md")
plan, plan_de = read("docs", "TESTPLAN.md"), read("docs", "TESTPLAN.de.md")
boards = ["cyd2usb", "fnk0114b", "fnk0114s", "ws28b", "ws43b"]

for name, t in (("data sheet", sheet), ("Datenblatt", sheet_de), ("test plan", plan), ("Testplan", plan_de)):
    check("%s: of this release" % name, t.startswith("# Target-XS %s " % version), t[:60])
    gone = [l for l in re.findall(r"\]\(([^)#]+)", t) if not l.startswith("http") and not os.path.exists(os.path.join(DOCS, l))]
    check("%s: every link leads somewhere" % name, not gone, gone)

rows = [[l.count("◐") for l in t.splitlines() if l.startswith("| ")] for t in (sheet, sheet_de)]
check("data sheet: same features and marks in both languages", len(rows[0]) > 50 and rows[0] == rows[1], [len(r) for r in rows])
for t in (sheet, sheet_de):
    check("data sheet: one table, two columns", t.count("|---|") == 1 and all(l.count(" | ") == 1 for l in t.splitlines() if l.startswith("| ")))
    check("data sheet: the disclaimer stands under it", re.search(r"\|\n\n\*.*(without guarantee|ohne Gewähr)\.\*\n", t))
    check("data sheet: time zones", str(len(zones["zones"])) in t and zones["iana"] in t)
    check("data sheet: ESP-IDF and LVGL", "ESP-IDF 5.5.6" in t and "LVGL 9.4.0" in t)
    for app in ("clock", "smoketest"):
        want = [str(os.path.getsize(os.path.join(ROOT, "firmware", "%s_%s_%s.bin" % (app, b, version)))) for b in boards]
        check("data sheet: size of %s" % app, any(re.sub("[.,]", "", l).startswith("**%s**" % " / ".join(want))
                                                  for l in re.findall(r"^\| .* \| (\*\*.*) \|$", t, re.M)), want)

rows = [re.findall(r"^\| ([A-J]\d) \|.*?((?: \| [☐-])+) \|$", t, re.M) for t in (plan, plan_de)]
check("test plan: same tests and boards in both languages", rows[0] and rows[0] == rows[1])
ids = {r[0] for r in rows[0]}
used = [set(re.findall(r"\[([A-J]\d)\]", t)) for t in (sheet, sheet_de)]
check("data sheet: every test it names is in the plan", used[0] == used[1] and used[0] <= ids, sorted(used[0] - ids))
check("data sheet: what is not confirmed names its test",
      all("](TESTPLAN" in l for t in (sheet, sheet_de) for l in t.splitlines() if l.startswith("| ") and "◐" in l))
for f, s, p in (("README.md", "DATASHEET.md", "TESTPLAN.md"), ("README.de.md", "DATASHEET.de.md", "TESTPLAN.de.md")):
    t = read(f)
    check("%s: leads to both" % f, "docs/" + s in t and "docs/" + p in t)
for app in ("idle_app", "keys_app", os.path.join("cpp_app", "app")):
    check("test plan: %s is there" % app, os.path.exists(os.path.join(ROOT, "tests", app, "requires.yaml")) and app.replace(os.sep, "\\") in plan)
print("test_datasheet: %s" % ("%d FAIL" % fails if fails else "0 FAIL"))
sys.exit(1 if fails else 0)
