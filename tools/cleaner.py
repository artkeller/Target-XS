#!/usr/bin/env python3
# Target-XS - the cleaner: does the code of an app go with its requires.yaml? Asked before the compiler, answered in plain words
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/cleaner.py <app> [--de]        what does not go together; exit code 1 when there is something
    python tools/cleaner.py <app> --build       the same as notes before a build, which goes on (build.sh)

requires.yaml is the place where an app is changed: a region moved, taken away, bound to a part of the board (when:). The code
knows the regions by name, and so do the parts of the board. Between resolver and compiler the cleaner reads the code and

    heals    what can be healed: a region the code uses and the design has not any more becomes an empty one, so the app builds and
             simply shows nothing there. (A region a board lacks because of when: is empty by the resolver itself, tools/resolve.py)
    says     what nobody else would: a region nothing writes into, a new name for an old region, a part the code uses and
             requires.yaml does not ask for - all of it with file and line.

It only reads the sources. What it heals stands in devapp.h, which is written anew for each build; so nothing is left behind when
requires.yaml is changed back. What it cannot heal is a region with a duty: code that calculates with its place goes on without it,
and that is said."""
import difflib
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tgxs                                                         # noqa: E402

# the functions of a part, by the capability an app asks for them with
PARTS = {"sound": ("snd_pattern", "snd_beep", "snd_default_on"), "led": ("led_rgb", "led_set"), "imu": ("imu_read",), "multitouch": ("touch_points",)}
TOKEN = re.compile(r"\b(APP_(?:HAS|[RFKZ])_|APP_ROW_)([A-Z][A-Z0-9_]*)\b")
ROWS_ONLY = re.compile(r"\bAPP_(?:SCALE|LINE_H|FLEX_Y[01]|COPYRIGHT_(?:LINES|1|2))\b")


def bare(text):
    """C or C++ without comments and texts; every line stays where it is"""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', blank, text, flags=re.S)


def sources(m):
    top = os.path.dirname(m["_path"])
    files, dirs = tgxs.app_sources(m)
    ext = (".c", ".cpp", ".h", ".hpp")
    fs = {os.path.join(d, f) for d, _, xs in os.walk(os.path.join(top, "main")) for f in xs if f.endswith(ext)}
    own = tgxs.fonts_dir(m) if m.get("fonts") else None
    fs |= {f for f in files if os.path.dirname(f) != own} | {f for d in dirs if d != own for e in ext for f in glob.glob(os.path.join(d, "*" + e))}
    return [(os.path.relpath(f, top).replace(os.sep, "/"), f) for f in sorted(fs)]


def uses(m):
    """what the code names: {"regions"|"rows": {name: [(file, line, does it calculate with the place?, macro)]}, "parts": {...}, "page1": [...]}"""
    out = {"regions": {}, "rows": {}, "parts": {}, "page1": []}
    for name, path in sources(m):
        with open(path, encoding="utf-8", errors="replace") as f:
            t = bare(f.read())
        for n, line in enumerate(t.split("\n"), 1):
            for x in TOKEN.finditer(line):
                calc = x.group(1) == "APP_R_" and (line[x.end():].startswith(".") or re.search(r"(?<![=!<>])=\s*$", line[:x.start()]) is not None)
                if x.group(0) == "APP_F_BASE":           # the font of everything else, no region
                    continue
                if x.group(1) == "APP_ROW_":
                    out["rows"].setdefault(x.group(2).lower(), []).append((name, n, False, x.group(0)))
                else:
                    out["regions"].setdefault(x.group(2).lower(), []).append((name, n, calc, x.group(0)))
            if ROWS_ONLY.search(line):
                out["page1"].append((name, n, False, ROWS_ONLY.search(line).group(0)))
            for cap, fs in PARTS.items():
                for x in re.finditer(r"\b(%s)\s*\(" % "|".join(fs), line):
                    out["parts"].setdefault(cap, []).append((name, n, False, x.group(1)))
    return out


def _design(m):
    g = m.get("design") or {}
    return g if g.get("kind") == "regions" else {}


def _rows(m):
    g = m.get("design_rows") or (m.get("design") if not _design(m) else None)
    return {b["name"] for b in g["bottom"]} if g else None


def heal(m):
    """macros for the regions and rows the code uses and the design has not"""
    import resolve
    u, L = uses(m), []
    g = _design(m)
    if g:
        have = {r["name"] for s in ("portrait", "landscape") for r in g.get(s, [])}
        for n in sorted(set(u["regions"]) - have):
            L += ["#define %-28s 0" % ("APP_HAS_" + n.upper())] + resolve.empty(n.upper())
        for n in sorted(have):                          # used as keys or as running text, and the design does not say so
            for r in [next(r for s in ("portrait", "landscape") for r in g.get(s, []) if r["name"] == n)]:
                for k, what in (("K", "keys"), ("Z", "flow")):
                    if not r.get(what) and any(x[3].startswith("APP_%s_" % k) for x in u["regions"].get(n, [])):
                        L += ["#undef APP_%s_%s" % (k, n.upper())] + [x for x in resolve.empty(n.upper()) if " APP_%s_" % k in x]
    rows = _rows(m)
    if rows is not None:
        L += ["#define %-28s -1" % ("APP_ROW_" + n.upper()) for n in sorted(set(u["rows"]) - rows)]
    return ["// used in the code, not in requires.yaml: empty (tools/cleaner.py)"] + L if L else []


def _at(xs):
    f, n = xs[0][0], xs[0][1]
    more = len({(x[0], x[1]) for x in xs}) - 1
    return "%s, line %d%s" % (f, n, " and %d more" % more if more else ""), "%s, Zeile %d%s" % (f, n, " und %d weitere" % more if more else "")


def look(m):
    """what does not go together: [{"en", "de", "file", "line"}]"""
    u, out, g = uses(m), [], _design(m)

    def say(xs, en, de):
        out.append({"en": en, "de": de, "file": xs[0][0] if xs else "requires.yaml", "line": xs[0][1] if xs else 0})
    if g:
        sides = [s for s in ("portrait", "landscape") if s in g]
        have = {r["name"]: r for s in sides for r in g[s]}
        idle = [n for n, r in have.items() if n not in u["regions"] and not r.get("show")]
        gone = [n for n in u["regions"] if n not in have]
        for n in gone:
            xs = u["regions"][n]
            at, wo = _at(xs)
            en = "requires.yaml has no region %s, but the code uses it (%s). The app is built without it: nothing is shown there." % (n, at)
            de = "In der requires.yaml gibt es kein Feld %s, der Code benutzt es aber (%s). Die App wird ohne das Feld gebaut: Dort ist nichts zu sehen." % (n, wo)
            near = difflib.get_close_matches(n, idle, 1, 0.5) or (idle if len(idle) == 1 and len(gone) == 1 else [])
            if near:
                en += " Is it %s now? The code needs the name %s." % (near[0], n)
                de += " Heißt es jetzt %s? Der Code braucht den Namen %s." % (near[0], n)
                idle.remove(near[0])
            calc = [x for x in xs if x[2]]
            if calc:
                at, wo = _at(calc)
                en += " The code also calculates with its place (%s); what depends on it will not work." % at
                de += " Der Code rechnet auch mit seinem Platz (%s); was daran hängt, geht nicht mehr." % wo
            say(xs, en, de)
        for n in idle:
            if n != "copyright":
                say([], "Nothing in the code writes into region %s, so it stays empty. For a fixed text add show: \"...\" to it." % n,
                    "Nichts im Code schreibt in das Feld %s, deshalb bleibt es leer. Für einen festen Text ergänze dort show: \"...\"." % n)
        for n, r in have.items():
            xs = u["regions"].get(n, [])
            draws = [x for x in xs if x[3][:6] in ("APP_R_", "APP_K_", "APP_Z_")]
            if r.get("show") and draws:
                at, wo = _at(draws)
                say(draws, "Region %s has a fixed text (show) and the code writes into it as well (%s): two texts in one place." % (n, at),
                    "Das Feld %s hat einen festen Text (show), und der Code schreibt auch hinein (%s): zwei Texte an einer Stelle." % (n, wo))
            fonts = [x for x in xs if x[3].startswith("APP_F_")]
            if fonts and n != "copyright" and not r.get("text"):
                at, wo = _at(fonts)
                say(fonts, "Region %s has no text: {longest: ...}, but the code writes there (%s). Without the longest text nobody can tell which font fits." % (n, at),
                    "Beim Feld %s fehlt text: {longest: ...}, der Code schreibt aber hinein (%s). Ohne den längsten Text weiß niemand, welche Schrift passt." % (n, wo))
            for k, what in (("APP_K_", "keys"), ("APP_Z_", "flow")):
                ks = [x for x in xs if x[3].startswith(k)]
                if ks and not r.get(what):
                    at, wo = _at(ks)
                    say(ks, "The code uses region %s as %s (%s), but %s: is missing there. Nothing is shown." % (n, {"keys": "a field of keys", "flow": "running text"}[what], at, what),
                        "Der Code benutzt das Feld %s als %s (%s), dort fehlt aber %s:. Es ist nichts zu sehen." % (n, {"keys": "Tastenfeld", "flow": "Lauftext"}[what], wo, what))
            miss = [s for s in sides if n not in [x["name"] for x in g[s]]]
            if miss and len(sides) == 2:
                other = {"portrait": "landscape", "landscape": "portrait"}[miss[0]]
                say([], "Region %s is in %s only; on a board with %s it is missing." % (n, other, miss[0]),
                    "Das Feld %s steht nur unter %s; auf Boards mit %s fehlt es." % (n, other, miss[0]))
            calc = [x for x in xs if x[2]]
            if r.get("when") and calc:
                at, wo = _at(calc)
                say(calc, "Region %s is only on boards with %s (when), but the code calculates with its place (%s); on the other boards what depends on it will not work." % (n, r["when"], at),
                    "Das Feld %s gibt es nur auf Boards mit %s (when), der Code rechnet aber mit seinem Platz (%s); auf den anderen Boards geht nicht, was daran hängt." % (n, r["when"], wo))
    rows = _rows(m)
    if rows is None and (u["page1"] or u["rows"]) and (g or m.get("ui") != "lvgl"):
        xs = u["page1"] or next(iter(u["rows"].values()))
        at, wo = _at(xs)
        raise SystemExit("cleaner: the code draws a page by lines (%s, %s), but requires.yaml has no design_rows; without it this page cannot be built" % (xs[0][3], at))
    for n, xs in u["rows"].items():
        if rows is not None and n not in rows:
            at, wo = _at(xs)
            say(xs, "design_rows has no line %s, but the code uses it (%s). It is left out." % (n, at),
                "In design_rows gibt es keine Zeile %s, der Code benutzt sie aber (%s). Sie wird weggelassen." % (n, wo))
    asked = set(m.get("requires", [])) | set(m.get("optional", []))
    if "imu" not in asked and any("imu" in r.get("away", {}).get("back", []) for s in ("portrait", "landscape") for r in g.get(s, [])):
        say([], "The copyright line shall come back when the board is moved (away: back: imu), but the app does not ask for imu, so that never happens. Add imu to optional:.",
            "Die Copyright-Zeile soll zurückkommen, wenn das Board bewegt wird (away: back: imu), die App fragt aber nicht nach imu, deshalb geschieht das nie. Ergänze imu bei optional:.")
    if "imu" not in asked and "imu" in m.get("idle", {}).get("wake", []):
        say([], "Moving the board shall wake it (idle: wake: imu), but the app does not ask for imu, so that never happens. Add imu to optional:.",
            "Bewegen soll das Board wecken (idle: wake: imu), die App fragt aber nicht nach imu, deshalb geschieht das nie. Ergänze imu bei optional:.")
    if "led" in m and "led" not in asked:
        say([], "led: says how bright the LED may get, but the app does not ask for led. Add led to optional:.",
            "Unter led: steht, wie hell die LED werden darf, die App fragt aber nicht nach led. Ergänze led bei optional:.")
    for cap, xs in u["parts"].items():
        if cap not in asked:
            at, wo = _at(xs)
            say(xs, "The code uses %s (%s, %s), but requires.yaml does not ask for it, so nothing happens there. Add %s to optional: or requires:." % (cap, xs[0][3], at, cap),
                "Der Code benutzt %s (%s, %s), in der requires.yaml steht es aber nicht, deshalb passiert dort nichts. Ergänze %s bei optional: oder requires:." % (cap, xs[0][3], wo, cap))
    return out


def say(app, tool):
    """prints the findings before a build; returns them"""
    fs = look(tgxs.load_app(app))
    for f in fs:
        print("%s: note: %s" % (tool, f["en"]), flush=True)
    return fs


def main(argv):
    args = [a for a in argv[1:] if a not in ("--de", "--build")]
    if len(args) != 1 or args[0].startswith("-"):
        print(__doc__)
        return 2
    if "--build" in argv:
        say(args[0], "build")
        return 0
    fs = look(tgxs.load_app(args[0]))
    for f in fs:
        print("cleaner: " + f["de" if "--de" in argv else "en"])
    return 1 if fs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
