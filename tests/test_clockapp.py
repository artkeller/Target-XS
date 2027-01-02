#!/usr/bin/env python3
# Target-XS - the clock whose program is nothing: what README.md prints is what runs; values that live, the picture behind the page
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The two files stand in README.md in full; here they are compared with apps/clock/, letter by letter. The rest is measured on the
pictures of the preview: the picture is there, the texts in front of it can be read."""
import copy
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import png        # noqa: E402
import preview    # noqa: E402
import resolve    # noqa: E402
import tgxs       # noqa: E402

FAILS = []
BOARDS = ("cyd2usb", "fnk0114b", "fnk0114s", "ws28b", "ws43b")
OPT = {"after": 1000, "taps": [], "shots": [], "notime": False, "cal": False}


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def printed():
    c, y = read("apps", "clock", "main", "main.c"), read("apps", "clock", "requires.yaml")
    for f in ("README.md", "README.de.md"):
        s = read(f)
        ok("```c\n%s```" % c in s, "%s prints apps/clock/main/main.c as it is" % f)
        ok("```yaml\n%s```" % y in s, "%s prints apps/clock/requires.yaml as it is" % f)
    ok(os.listdir(os.path.join(ROOT, "apps", "clock", "main")) == ["main.c"], "there is no other source")
    code = [x for x in re.sub(r"//.*", "", c).splitlines() if x.strip()]
    ok(len(code) <= 5 and len(y.splitlines()) <= 25, "the program has %d lines, the design %d" % (len(code), len(y.splitlines())))


def refuses(m, text, word):
    try:
        tgxs.fill(text, m, tgxs.resolve("ws28b"))
    except SystemExit as e:
        ok(word in str(e), "%s: %s" % (text, str(e)[:150]))
        return
    ok(False, "%s is refused" % text)


def values():
    m, d = tgxs.load_app("clock"), tgxs.resolve("ws28b")
    ok(tgxs.fill("{time}", m, d) == "00:00" and tgxs.fill("{time:HH:MM:SS}", m, d) == "00:00:00", "{time}: its longest text")
    ok(tgxs.fill("{time}", m, d, False) == "\1:\2" and tgxs.fill("{date:DD.MM.YYYY}", m, d, False) == "\6.\5.\4", "MM is the minute in a time and the month in a date")
    ok(tgxs.fill("{weather}", m, d) == "9\u00b0 clear \u00b7 demo", "a made-up value has the word demo behind it, whatever the app wants")
    ok(tgxs._c_str("\1:\2 a") == '"\\001:\\002 a"', "the bytes reach the code")
    refuses(m, "{tiem}", "is it {time}?")
    refuses(m, "{time:HH.mm}", "mm is not known")
    refuses(m, "{date:long}", "says nothing")
    refuses(m, "{weekday:fr}", "says nothing")
    refuses(m, "{humidity}", "goes under demo:")
    refuses(m, "{version:x}", "have a form after a colon")


def pictures(tmp):
    p = {b: preview.render("clock", b, tmp, OPT)["main"].convert("RGB") for b in BOARDS}
    for b in BOARDS:
        raw = p[b].tobytes()
        colours = len({raw[i:i + 3] for i in range(0, len(raw), 3)})
        ok(colours > 1500, "%s: the picture is behind the page (%d colours)" % (b, colours))
    for b in BOARDS:
        r = resolve.resolve_board("clock", b)
        back = r["layout"]["back"]
        w, h, px = png.read(os.path.join(ROOT, "apps", "clock", back["file"]), png.LARGEST_BACK)
        rgb = png.cover(w, h, px, r["w"], r["h"], back["focus"])
        png.shade(rgb, r["w"], r["h"], back["texts"])
        worst = 99
        for x, y0, tw, th, c in back["texts"]:
            ls = sorted(png.luminance(*(rgb[k][j * r["w"] + i] for k in range(3))) for j in range(y0, min(r["h"], y0 + th), 2) for i in range(x, min(r["w"], x + tw), 2))
            worst = min(worst, (png.luminance(*c) + 0.05) / (ls[int(len(ls) * 0.95)] + 0.05))
        ok(worst >= 4.4, "%s: every text stands out from the picture, at least %.1f : 1" % (b, worst))
    late = preview.render("clock", "fnk0114b", tmp, dict(OPT, after=60000))["main"].convert("RGB")
    ok(late.tobytes() != p["fnk0114b"].tobytes(), "a minute later the clock shows another time, without a line of code")
    # the copyright line is gone after 10 s: a finger that pulls at the page moves nothing, and the line comes back where it was
    for b in BOARDS:
        early = preview.render("clock", b, tmp, dict(OPT, after=16000, taps=[(50, 99, 15000)]))["main"].convert("RGB").tobytes()
        for a, z in ((70, 20), (20, 70)):
            v = preview.render("clock", b, tmp, dict(OPT, after=16000, drags=[(50, a, 50, z, 12000)], taps=[(50, 99, 15000)]))["main"].convert("RGB").tobytes()
            ok(v == early, "%s: pulled %s while the copyright line is away: the page stands still" % (b, "up" if a > z else "down"))
    none = preview.render("clock", "fnk0114b", tmp, dict(OPT, notime=True))["main"].convert("RGB")
    ok(none.tobytes() != p["fnk0114b"].tobytes(), "a board without a time shows dashes, not a wrong time")


def cut():
    W, H = 40, 20
    px = [(x * 6, y * 12, 0, 255) for y in range(H) for x in range(W)]
    left, right = png.cover(W, H, px, 10, 20, (0, 50)), png.cover(W, H, px, 10, 20, (100, 50))
    ok(left[0][0] == 0 and right[0][9] == 234 and len(left[0]) == 200, "focus: the left edge, the right edge, never beyond")
    big = png.cover(W, H, px, 80, 40)
    ok(len(big[0]) == 3200 and all(0 <= v <= 255 for v in big[0]), "a picture smaller than the screen is enlarged")
    flat = [[255.0] * 200, [255.0] * 200, [255.0] * 200]
    a = png.shade(flat, 10, 20, [(0, 8, 10, 4, (255, 255, 255))])[0]
    ok(0.3 < a < 0.7 and flat[0][0] > flat[0][95], "white on white: the picture is made darker there (%d %%), not elsewhere" % (a * 100))
    dark = [[0.0] * 200, [0.0] * 200, [0.0] * 200]
    ok(png.shade(dark, 10, 20, [(0, 8, 10, 4, (0, 0, 0))])[0] > 0.3 and dark[0][95] > 80, "black on black: brighter")
    one = png.rgb565([[100.0] * 400, [100.0] * 400, [100.0] * 400], 20, 20)
    ok(len(set(one)) > 1 and abs(sum((v >> 5 & 63) * 255 / 63 for v in one) / 400 - 100) < 1, "a colour the screen lacks is mixed from its neighbours")


def refused(tmp):
    m = tgxs.load_app("clock")
    x = copy.deepcopy(m)
    for name, word in (("none.png", "is not in the folder"), ("../../docs/hero.png", "is not in the folder")):
        try:
            tgxs.back_header(x, {"file": name, "focus": [50, 50], "texts": []}, 240, 320, "")
            ok(False, "%s is refused" % name)
        except SystemExit as e:
            ok(word in str(e), str(e))
    bad = os.path.join(tmp, "bad")
    shutil.copytree(os.path.join(ROOT, "tests", "idle_app"), bad, ignore=shutil.ignore_patterns("out", "firmware"))
    with open(os.path.join(bad, "requires.yaml"), encoding="utf-8") as f:
        s = f.read().replace("ui: lvgl", "ui: draw")
    with open(os.path.join(bad, "requires.yaml"), "w", encoding="utf-8") as f:
        f.write(s)
    try:
        tgxs.load_app(bad)
        ok(False, "idle without LVGL is refused")
    except SystemExit as e:
        ok("ui: lvgl only" in str(e), "idle without LVGL is refused")


def main():
    printed()
    values()
    cut()
    tmp = tempfile.mkdtemp()
    try:
        refused(tmp)
        if shutil.which("gcc") or os.path.isfile(os.path.join(preview.KIT, "ready.txt")):
            pictures(tmp)
        else:
            print("skip  no compiler: no pictures")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("test_clockapp: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
