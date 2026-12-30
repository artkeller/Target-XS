#!/usr/bin/env python3
# Target-XS - the cleaner: requires.yaml is changed, the code is not, and the app still builds; and what it says in both languages
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The Smoketest is changed as a user would, in requires.yaml only: a region bound to a part, taken away, renamed, added. After each
change the app is compiled for a board. Needs a compiler (gcc, or the kit in _local/); without one the sayings are tested alone."""
import copy
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), HERE]
import cleaner                                                      # noqa: E402
import preview                                                      # noqa: E402
import resolve                                                      # noqa: E402
import tgxs                                                         # noqa: E402
import words                                                        # noqa: E402

FAILS = []
OPT = {"after": 2600, "taps": [(62, 40, 2200), (50, 5, 2800)], "shots": [("page2", 3900)], "notime": False, "cal": True}


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


class App:
    """a copy of the Smoketest to change"""
    def __init__(self, top):
        self.dir = os.path.join(top, "app")
        shutil.copytree(os.path.join(ROOT, "apps", "smoketest"), self.dir, ignore=shutil.ignore_patterns("out", "firmware", "preview"))
        self.yaml = os.path.join(self.dir, "requires.yaml")
        with open(self.yaml, encoding="utf-8") as f:
            self.first = f.read()
        self.first = self.first.replace("app: smoketest\n", "app: smoketest\nversion: P1V1R1\n", 1)      # an app of its own
        self.change()

    def change(self, *pairs, regex=False):
        t = self.first
        for a, b in pairs:
            n = re.sub(a, b, t, flags=re.M) if regex else t.replace(a, b)
            assert n != t, a
            t = n
        with open(self.yaml, "w", encoding="utf-8") as f:
            f.write(t)

    def look(self):
        return cleaner.look(tgxs.load_app(self.dir))

    def stop(self):
        """the message a wrong requires.yaml stops with"""
        try:
            for b in sorted(tgxs.raw_all()):
                r = resolve.resolve_board(self.dir, b)
                if not r["fits"]:
                    return "; ".join(r["reasons"])
        except SystemExit as e:
            return str(e.code)
        return ""


def builds(app, board, out, shot=False):
    """the app on a board, compiled; with shot the bytes of page 2"""
    try:
        if not shot:
            t = tempfile.mkdtemp()
            try:
                preview.compile_app(app.dir, board, t)
            finally:
                shutil.rmtree(t, ignore_errors=True)
            return True
        return preview.render(app.dir, board, out, OPT)["page2"].convert("RGB").tobytes()
    except SystemExit as e:
        print(e.code)
        return False


def line_out(name):
    return r"^    - \{name: %s, .*\n" % name, ""


def aligned(app, out):
    """the copyright line of both pages, left and right"""
    if not (shutil.which("gcc") or os.path.isfile(os.path.join(preview.KIT, "ready.txt"))):
        return
    where = {}
    for side in ("left", "right"):
        app.change(("h: 4.6,\n", "h: 4.6, align: %s,\n" % side))
        p = preview.render(app.dir, "fnk0114s", out, dict(OPT, taps=[(50, 5, 2200)], shots=[("one", 1500), ("two", 3900)]))
        for k in ("one", "two"):
            im = p[k].convert("RGB").crop((18, 464, 302, 478))          # between the marks in the corners
            where[side, k] = [sum(c for c, q in im.crop(b).getcolors(1 << 16) if q[0] > 100) for b in ((0, 0, 40, 14), (244, 0, 284, 14))]
    ok(all(where["left", k][0] > 9 and where["right", k][1] > 9 and where["left", k][1] == 0 and where["right", k][0] == 0 for k in ("one", "two")), "align: on both pages (%s)" % where)
    app.change()


def heals(app, out):
    cc = shutil.which("gcc") or os.path.isfile(os.path.join(preview.KIT, "ready.txt"))
    if not cc:
        print("skip  no compiler: what the cleaner heals is not compiled")
    board = "fnk0114b"                                              # no motion sensor, no RTC, no sound, no LED of its own kind
    ok(app.look() == [], "the Smoketest as it is: nothing to say")
    ok(not re.search(r"^\s*#\s*if", "".join(open(f, encoding="utf-8").read() for n, f in cleaner.sources(tgxs.load_app(app.dir)) if n.endswith(".c")), re.M), "its sources have no preprocessor condition")
    pic = builds(app, board, out, True) if cc else b""

    app.change((r"(name: check, .*h: 5\.8|name: check, .*h: 6\.4),", r"\1, when: imu,"), regex=True)
    ok(app.look() == [], "when: imu on region check: nothing to say, the code need not know")
    if cc:
        p = builds(app, board, out, True)
        ok(p and p != pic, "and it is built; on a board without the sensor the line is gone")

    app.change(line_out("check"), regex=True)
    f = app.look()
    ok(len(f) == 1 and "no region check" in f[0]["en"] and "kein Feld check" in f[0]["de"] and f[0]["file"] == "main/page_smooth.c" and f[0]["line"] > 1, "region check deleted: said once, with file and line")
    with open(os.path.join(app.dir, f[0]["file"]), encoding="utf-8") as x:
        ok("CHECK" in x.read().split("\n")[f[0]["line"] - 1], "the line is the right one")
    ok(not cc or builds(app, board, out), "and it is built all the same")

    app.change(("name: check,", "name: result,"))
    f = app.look()
    ok(len(f) == 1 and "Is it result now?" in f[0]["en"] and "Heißt es jetzt result?" in f[0]["de"], "region check renamed: the new name is suggested")
    ok(not cc or builds(app, board, out), "and it is built all the same")

    app.change(line_out("bars"), regex=True)
    f = app.look()
    ok(len(f) == 1 and "calculates with its place" in f[0]["en"] and "rechnet auch mit seinem Platz" in f[0]["de"], "region bars deleted: the code calculates with it, that is said")
    ok(not cc or builds(app, board, out), "and it is built all the same")

    app.change(('{name: bars,      gap: 0.4,', '{name: hello, x: 3, w: 94, h: 7, show: "Hello \\"you\\"", align: center, color: "#ffb000"}\n    - {name: bars,      gap: 0.4,'),
               ('{name: bars,      gap: 1.1,', '{name: hello, x: 3, w: 94, h: 7, show: "Hello \\"you\\"", align: center, color: "#ffb000"}\n    - {name: bars,      gap: 1.1,'))
    ok(app.look() == [], "a new region with show: nothing to say")
    if cc:
        p = builds(app, board, out, True)
        ok(p and p != pic, "its text is on the page without a line of code")
        im = preview.render(app.dir, board, out, OPT)["page2"].convert("RGB")
        n = sum(c for c, (r, g, b) in im.getcolors(1 << 20) if r > 200 and 140 < g < 200 and b < 40)
        ok(n > 60, "in its color (%d pixels)" % n)
        im = preview.render(app.dir, board, out, dict(OPT, taps=[], shots=[]))["main"].convert("RGB")
        ok(sum(c for c, (r, g, b) in im.getcolors(1 << 20) if r > 200 and 140 < g < 200 and b < 40) < n / 2, "and not on the other page")

    app.change(('{name: bars,      gap: 0.4,', '{name: hello, x: 3, w: 94, h: 7}\n    - {name: bars,      gap: 0.4,'))
    f = app.look()
    ok(len(f) == 2 and "writes into region hello" in f[0]["en"] and "portrait only" in f[1]["en"], "a new region nobody writes into, and in one layout only: both said")
    ok(not cc or builds(app, board, out), "and it is built all the same")

    app.change((re.search(r"optional: \[.*?\]", app.first).group(0), "optional: [imu, rtc, led]"))
    f = app.look()
    ok(len(f) == 1 and "uses sound" in f[0]["en"] and "optional:" in f[0]["en"] and "benutzt sound" in f[0]["de"], "sound used and not asked for: said")
    ok(not cc or builds(app, "ws43b", out), "and it is built, silent")

    i = app.first.index("design_rows:")
    with open(app.yaml, "w", encoding="utf-8") as x:
        x.write(app.first[:i])
    s = ""
    try:
        app.look()
    except SystemExit as e:
        s = str(e.code)
    ok("no design_rows" in s and words.de(s) != s, "the whole design of page 1 gone: this cannot be healed, and that is said instead of a compiler's error")


def tops(out):
    """the page changes by a tap above the bars and not by one on them, on either page: its bars, not those of the other"""
    if not (shutil.which("gcc") or os.path.isfile(os.path.join(preview.KIT, "ready.txt"))):
        return
    for b in sorted(tgxs.raw_all()):
        r = resolve.resolve_board("smoketest", b)
        c = "\n".join(resolve.c_macros(r))
        h, y1 = r["h"], int(re.search(r"APP_FLEX_Y0\s+(\d+)", c).group(1))
        y2 = int(re.search(r"APP_R_BARS\s.*?\{\d+, (\d+)", c).group(1))

        def page(*ys):
            """1 or 2 after taps at these heights (px): page 2 alone has bars down to the last px of its region"""
            taps = [(50, (y + 0.2) * 100 / (h - 1), 2200 + 600 * i) for i, y in enumerate(ys)]
            im = preview.render("smoketest", b, out, dict(OPT, taps=taps, shots=[("page2", 2200 + 600 * len(ys) + 500)]))["page2"].convert("RGB")
            k = im.width / r["w"]
            return 1 if im.getpixel((int(im.width / 16 / 8), int((min(y1, y2) + 3) * k))) == (255, 255, 255) else 2
        got = [page(y1 + 3), page(y1 - 4), page(y1 - 4, y2 + 3), page(y1 - 4, y2 - 4)]
        ok(got == [1, 2, 2, 1], "%s: the bars begin at %d px on page 1 and at %d on page 2; a tap 3 px into them never changes the page, one 4 px above always does (%s)" % (b, y1, y2, got))


def old_app(out):
    """an app written before P1V1R17: the parts of a board inside #if"""
    t = tempfile.mkdtemp()
    try:
        app = App(t)
        p = os.path.join(app.dir, "main", "main.c")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        n = s.replace("    if (APP_FEAT_IMU) line_imu();", "#if APP_FEAT_IMU\n    line_imu();\n#endif").replace("    if (APP_FEAT_SOUND) n +=", "#if APP_FEAT_SOUND\n    n +=", 1)
        n = re.sub(r"(#if APP_FEAT_SOUND\n[^;]*;)", r"\1\n#endif", n)
        n = re.sub(r"^(static void line_imu\(void\) \{\n.*?^\}\n)", r"#if APP_FEAT_IMU\n\1#endif\n", n, flags=re.M | re.S)
        ok(n.count("#if APP_FEAT") == 3, "an app in the old way, with #if")
        with open(p, "w", encoding="utf-8") as f:
            f.write(n)
        q = os.path.join(app.dir, "main", "page_smooth.c")
        with open(q, encoding="utf-8") as f:
            s = f.read()
        n = re.sub(r"^(.*APP_R_IMU.*)$", r"#if APP_HAS_IMU\n\1\n#endif", s, flags=re.M)
        ok(n != s, "and a region inside #if APP_HAS_")
        with open(q, "w", encoding="utf-8") as f:
            f.write(n)
        if shutil.which("gcc"):
            ok(all(builds(app, b, out) for b in ("fnk0114b", "ws43b")), "still builds, on a board without the parts and on one with them")
    finally:
        shutil.rmtree(t, ignore_errors=True)


def says(app):
    """each mistake in requires.yaml: understandable, and German on the studio's page"""
    P = '{name: name,      gap: 0.5, x: 4, w: 92, h: 12.5,'
    for what, pairs, want in (
        ("a region too wide", ((P, P.replace("w: 92", "w: 99")),), "x + w = 4 + 99 = 103"),
        ("regions too high", (("h: rest, touch: center}\n    - {name: touch,     gap: 1, x: 3", "h: 80, touch: center}\n    - {name: touch,     gap: 1, x: 3"),), "beyond the screen: y + h"),
        ("an overlap", (("{name: check,     x: 3, w: 94, h: 5.8", "{name: check,     y: 15, x: 3, w: 94, h: 5.8"),), "version ends at y 18.8, check begins at 15"),
        ("min_px the wrong way round", (("{short: 240, long: 320}       #", "{short: 480, long: 240}       #"),), "short (480) is larger than long (240)"),
        ("min_px above a board", (("{short: 240, long: 320}       #", "{short: 300, long: 320}       #"),), "shorter side has 240 px, the design asks for 300"),
        ("nothing left for rest", ((P, P.replace("h: 12.5", "h: 70")),), "nothing is left for region bars"),
        ("rest twice", ((P, P.replace("h: 12.5", "h: rest")),), "only one region of a page"),
        ("y below rest", (("{name: out,       x: 3,", "{name: out,       y: 80, x: 3,"),), "leave the y out"),
        ("y: same at the top", ((P, P.replace("gap: 0.5", "y: same")),), "first of its page"),
        ("y and gap", ((P, P.replace("gap: 0.5", "gap: 0.5, y: 1")),), "both y and gap"),
        ("the name twice", (("{name: check,     x: 3, w: 94", "{name: version,     x: 3, w: 94"),), "there twice"),
        ("a word touch does not know", ((P + " touch: center", P + " touch: left"),), "a finger has to hit"),
        ("a key that is not there", ((P, P.replace("gap:", "gab:")),), "is it gap?"),
        ("no width", ((P, P.replace("w: 92, ", "")),), "w is missing"),
        ("a bracket missing", ((P, P.replace("{", "")),), "cannot be read from here on"),
        ("no landscape", ((app.first[app.first.index("  landscape:"):app.first.index("  ergonomics:")], ""),), "no landscape layout"),
        ("a text too long", (('"Target-XS {version}', '"%s {version}' % ("Target-XS" * 9)),), "does not fit region version"),
    ):
        app.change(*pairs)
        s = app.stop()
        g = words.de(s.split("\n")[-1] if s.startswith("tgxs") else s)
        ok(want in s and "%" + "d" not in s, "%s: %s" % (what, s.replace("\n", " ")[:150]))
        ok(g != (s.split("\n")[-1] if s.startswith("tgxs") else s) and not re.search(r"\b(region|reaches|missing|not possible|asks)\b", g), "   German: %s" % g[:150])
    app.change(("touch: center, text: {longest: \"{board.name}", "touch: edge, text: {longest: \"{board.name}"))
    r = resolve.resolve_board(app.dir, "fnk0114b")
    x = [p["text"] for p in r["proposal"] if p["state"] == "open"]
    ok(any("touch target name" in t for t in x), "touch: edge on region name of the smallest board: too small for a finger there, that is said")
    ok(all(words.de(t) != t for t in x if not t.startswith("line ")), "each note on size has its German")


def filled(app, out):
    """texts that name the board, the brightness of the LED, the line that slides away"""
    n = {b: {o["name"]: o["font"]["size"] for o in resolve.resolve_board(app.dir, b)["layout"]["regions"] if o["font"]} for b in ("fnk0114b", "ws28b")}
    app.change(('longest: "{board.name}", lines: 2', 'longest: "{board.name} with a much longer name, as another maker might have", lines: 2'))
    ok(resolve.resolve_board(app.dir, "ws28b")["layout"]["regions"][0]["font"]["size"] < n["ws28b"]["name"], "a longer board name gets a smaller font, by itself")
    app.change(('"{board.name}"', '"{bord.name}"'))
    s = app.stop()
    ok("is it {board.name}?" in s and words.de(s) != s, "a name in braces that is none: %s" % s[:90])
    app.change(("away: *away}         # as above", "}"), ("touch, imu, page, 300", "anywhere, 60"))
    m = {b: "\n".join(resolve.c_macros(resolve.resolve_board(app.dir, b))) for b in ("fnk0114b", "ws43b")}
    ok(re.search(r"APP_AWAY_BACK +2\n", m["fnk0114b"]) and re.search(r"APP_AWAY_EVERY_MS +60000", m["fnk0114b"]) and re.search(r"APP_AWAY +0", m["ws43b"]) and re.search(r"APP_AWAY_STRIP_H +0", m["ws43b"]), "away: per layout")
    app.change((re.search(r"optional: \[.*?\]", app.first).group(0), "optional: [sound, rtc]"))
    f = [x["en"] for x in app.look()]
    ok(any("back: imu" in x for x in f) and any("led: says" in x for x in f) and any("uses led" in x for x in f), "imu brings the line back, led: is set, and nobody asks for either: said")
    app.change(("logo: {file: logo.png, wander: 40}", "logo: {file: logo.png, h: 20}"))
    s = app.stop()
    ok("above the strip there are" in s and words.de(s) != s, "a logo that is too high: %s" % s[:80])
    for f, want in (("../x.png", "not in the folder"), ("requires.png", "is not a PNG")):
        shutil.copy(app.yaml, os.path.join(app.dir, "requires.png"))
        app.change(("file: logo.png", "file: " + f))
        t = tempfile.mkdtemp()
        try:
            tgxs.gen("ws28b", t, app=app.dir)
            s = ""
        except SystemExit as e:
            s = str(e.code)
        shutil.rmtree(t)
        ok(want in s and words.de(s) != s, "a logo that cannot be used: %s" % s[:80])
    os.remove(os.path.join(app.dir, "requires.png"))
    app.change(("h: 4.6,\n", "h: 4.6, align: right,\n"))
    ok("LV_TEXT_ALIGN_RIGHT" in "\n".join(resolve.c_macros(resolve.resolve_board(app.dir, "ws28b"))) and "LV_TEXT_ALIGN_LEFT" in "\n".join(resolve.c_macros(resolve.resolve_board(app.dir, "ws43b"))), "align: moves the copyright line, per layout")
    import png
    try:
        from PIL import Image
        t = tempfile.mkdtemp()
        im = Image.open(os.path.join(app.dir, "logo.png")).convert("RGBA").resize((37, 23))
        good = True
        for kind in ("RGBA", "RGB", "L", "LA", "P"):
            f = os.path.join(t, kind + ".png")
            (im.convert("RGB").convert("P") if kind == "P" else im.convert(kind)).save(f)
            good &= png.read(f) == (37, 23, list(Image.open(f).convert("RGBA").getdata()))
        shutil.rmtree(t)
        ok(good, "PNG files are read as Pillow reads them: with and without transparency, grey, palette")
    except ImportError:
        print("skip  no Pillow: PNG is not compared")
    app.change()
    if not (shutil.which("gcc") or os.path.isfile(os.path.join(preview.KIT, "ready.txt"))):
        return
    t = tempfile.mkdtemp()
    try:
        def shots(*taps):
            o = dict(OPT, taps=[(50, 5, 2200)] + [x for x in taps if x], shots=[("here", 4000), ("gone", 14500), ("end", 17000)], after=100)
            p = preview.render("smoketest", "ws28b", t, o)
            return [p[k].convert("RGB").crop((60, 608, 420, 640)) for k in ("here", "gone", "end")]
        here, gone, end = shots()
        lit = lambda im: sum(c for c, p in im.getcolors(1 << 16) if all(abs(a - b) < 14 for a, b in zip(p, (140, 150, 160))))      # noqa: E731
        spot = lambda im: [x for x in range(im.width) for y in range(im.height) if im.getpixel((x, y))[1] > im.getpixel((x, y))[0] + 90]      # noqa: E731
        strip = lambda im: sum(c for c, p in im.getcolors(1 << 16) if abs(p[0] - 0x3A) < 9 and abs(p[2] - 0x50) < 9)      # noqa: E731
        ok(not spot(here) and spot(gone) and spot(end) and sum(spot(end)) / len(spot(end)) > sum(spot(gone)) / len(spot(gone)) + 4, "the logo is there while the line is away, and it wanders")
        ok(lit(here) > 100 and lit(gone) < 5 and strip(gone) >= 360 * 5 and strip(here) < 360, "the copyright line is there, slides away after its time, and a strip stays (%d, %d, %d)" % (lit(here), lit(gone), strip(gone)))
        ok(lit(end) < 5 and lit(shots((50, 98, 15000))[2]) > 100, "a finger at the lower edge brings it back")
        ok(lit(shots((50, 50, 15000))[2]) < 5, "one on the bars does not")
    finally:
        shutil.rmtree(t, ignore_errors=True)


def places():
    """y, gap, same and rest"""
    g = {"min_px": {"short": 1, "long": 2}, "portrait": [
        {"name": "a", "x": 0, "w": 50, "h": 10}, {"name": "b", "y": "same", "x": 50, "w": 50, "h": 12}, {"name": "c", "gap": 1.5, "x": 0, "w": 100, "h": "rest"},
        {"name": "z", "x": 0, "w": 100, "h": 20, "page": "two"}, {"name": "d", "gap": 0.5, "x": 0, "w": 100, "h": 6}]}
    tgxs.place_regions(g)
    ok([(r["name"], r["y"], r["h"]) for r in g["portrait"]] == [("a", 0, 10), ("b", 0, 12), ("c", 13.5, 80), ("z", 0, 20), ("d", 94, 6)], "without y a region stands below the one before; gap, same and rest; each page for itself")
    h = copy.deepcopy(g)
    tgxs.place_regions(h)
    ok(h == g, "a design with numbers stays as it is")


def main():
    t = tempfile.mkdtemp()
    out = os.path.join(t, "pics")
    os.makedirs(out)
    try:
        app = App(t)
        places()
        says(app)
        filled(app, out)
        aligned(app, out)
        heals(app, out)
        old_app(out)
        tops(out)
    finally:
        shutil.rmtree(t, ignore_errors=True)
    print("test_cleaner: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
