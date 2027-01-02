#!/usr/bin/env python3
# Target-XS - tests of what apps rely on: regions, fonts, app folders, local time, the model document, the LVGL preview
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import resolve  # noqa: E402
import tgxs  # noqa: E402

FAILS = []
APP = os.path.join(HERE, "lvgl_app")
KEYS = os.path.join(HERE, "keys_app")
CPP = os.path.join(HERE, "cpp_app", "app")


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def stops(fn, word):
    try:
        fn()
    except SystemExit as e:
        return word in str(e)
    return False


def regions():
    raws = tgxs.raw_all()
    m = tgxs.load_app(APP)

    def on(dev, change=lambda g: None, built=None):
        x = copy.deepcopy(m)
        change(x["design"])
        d = tgxs.resolve(dev, raws)
        return resolve.resolve(x, d, built or set(tgxs.match(x, d)["features"]))
    fs = {f["name"]: f for f in resolve.fonts()}
    for dev in sorted(raws):
        r = on(dev)
        lay, side = r["layout"], r["layout"]["side"]
        bad = []
        for o, g in zip(lay["regions"], m["design"][side]):
            t = g.get("text")
            if t and t.get("lines", 1) == 1 and (resolve.text_width(o["font"], t["longest"]) > o["w"] or o["font"]["line_h"] > o["h"]):
                bad.append(o["name"])
        one = {o["name"]: o["font"]["name"] for o in lay["regions"] if o["font"]}
        ok(r["fits"] and not bad and one["title"] == one["note"], "%s: %s layout, every longest text fits its region, one font per group (%s)" % (
            dev, side, ", ".join("%s %s" % x for x in one.items())))
    ok(on("ws43b")["layout"]["side"] == "landscape" and on("ws28b")["layout"]["side"] == "portrait", "wide panels take the landscape layout, upright ones the portrait layout")
    v = next(o for o in on("ws43b")["layout"]["regions"] if o["name"] == "value")
    ok(v["font"]["name"].startswith("tgxs_num_"), "digits only: a number font (%s)" % v["font"]["name"])

    def cut(g):
        g["portrait"][1]["text"]["longest"] = "0" * 90
    ok("does not fit region value" in on("ws28b", cut)["reasons"][0], "a text too long for the smallest font: the board is skipped, with the reason")
    ok(not on("ws43b", lambda g: g.pop("landscape"))["fits"], "without a landscape layout a wide panel is skipped")
    ok(not on("fnk0114b", lambda g: g["min_px"].update(short=300))["fits"], "below the design's least resolution: skipped")
    ok(stops(lambda: on("ws28b", lambda g: g["portrait"][1].update(y=5)), "overlap"), "overlapping regions are refused")
    ok(on("ws28b", lambda g: g["portrait"][1].update(y=5, page="second"))["fits"], "on another page the same place is free")
    ok(stops(lambda: on("ws28b", lambda g: g["portrait"][1].update(x=50)), "beyond the screen"), "a region beyond the screen is refused")
    ok(stops(lambda: on("ws28b", lambda g: g["portrait"][0]["text"].update(longest="\u4e2d")), "no font has"), "a character no font has is refused")
    r = on("ws28b", lambda g: g["portrait"][3].update(h=6))
    ok(any(e["id"] == "touch-button" and e["verdict"] == "fail" for e in r["elements"]) and any("touch-button" in p["id"] for p in r["proposal"]),
       "a touch target of too few millimetres fails, with the size it needs")
    r = on("ws43b", lambda g: g["landscape"][2].update(when="imu"))
    c = "\n".join(resolve.c_macros(r))
    ok(re.search(r"APP_HAS_NOTE\s+0", c) and re.search(r"APP_R_NOTE\s+\(\(tgxs_rect_t\)\{0, 0, 0, 0\}\)", c) and re.search(r"APP_HAS_VALUE\s+1", c), "a region of a capability the board lacks: APP_HAS_ 0, and it is empty")
    widths = {fs[n]["adv16"][c] for n in fs for c in "0123456789" if n == "tgxs_num_96"}
    ok(len(widths) == 1, "all digits of a font are equally wide")
    ok(all(ch in fs["tgxs_text_16"]["adv16"] for ch in "\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df\u00e9\u00b0\u20ac"), "the text fonts have umlauts, accents, degree and euro sign")


RING = r'''
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include "tgxs_worker.h"
typedef struct { uint32_t n, twice; } item_t;
TGXS_RING(ring, item_t, 8);
#define N 2000000u
static void* writer(void* u) {
    (void)u;
    for (uint32_t n = 0; n < N;) { item_t i = {n, 2 * n}; if (tgxs_put(&ring, &i)) n++; else sched_yield(); }
    return NULL;
}
int main(void) {
    item_t i = {5, 10};
    int room = 0, bad = 0;
    while (tgxs_put(&ring, &i)) room++;
    while (tgxs_get(&ring, &i)) room += 100;
    pthread_t t;
    pthread_create(&t, NULL, writer, NULL);
    for (uint32_t n = 0; n < N;) if (tgxs_get(&ring, &i)) { bad += i.n != n || i.twice != 2 * n; n++; } else sched_yield();
    pthread_join(t, NULL);
    printf("%d %d\n", room, bad);
    return 0;
}
'''


def worker():
    """the ring between the cores, with two threads; and sources outside main/"""
    tmp = tempfile.mkdtemp()
    try:
        open(os.path.join(tmp, "t.c"), "w").write(RING)
        b = os.path.join(ROOT, "boards", "esp32", "board")
        tgxs.gen("ws28b", tmp, app=CPP)
        inc = [tmp] + [os.path.join(ROOT, "boards", "esp32", x, "include") for x in ("board", "timekeep", "battery", "options", "devguard")]
        exe = os.path.join(tmp, "t")
        for how in ([], ["-fsanitize=thread"]):
            subprocess.check_call(["gcc", "-O2", "-Wall", "-Wextra", "-Werror"] + how + [a for d in inc for a in ("-I", d)]
                                  + [os.path.join(tmp, "t.c"), os.path.join(b, "ring.c"), "-lpthread", "-o", exe])
            r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
            ok(r.stdout.split() == ["707", "0"] and "data race" not in r.stderr, "ring: seven of eight slots, two million items from one thread to another in order%s" % (", no data race" if how else ""))
    finally:
        shutil.rmtree(tmp)
    ok([os.path.relpath(x, HERE) for x in tgxs.app_sources(tgxs.load_app(CPP))[0]] == ["cpp_app/core/counter.cpp"], "sources: a folder beside the app belongs to it")
    m = tgxs.load_app(CPP)
    ok(stops(lambda: tgxs.app_sources(dict(m, sources=["../nowhere"])), "nowhere"), "a source folder that is not there is refused")
    f = {d: tgxs.match(m, tgxs.resolve(d, tgxs.raw_all()))["features"] for d in sorted(tgxs.raw_all())}
    ok("multitouch" in f["ws28b"] and "multitouch" in f["ws43b"] and "multitouch" not in f["fnk0114b"] and "psram" in f["ws28b"] and "psram" not in f["fnk0114s"],
       "several fingers and PSRAM: built in where the board has them")


def keys_and_flow():
    """a field of keys, running text, an app's own fonts and approved deviations"""
    raws, m = tgxs.raw_all(), tgxs.load_app(KEYS)

    def on(dev, change=lambda x: None):
        x = copy.deepcopy(m)
        change(x)
        d = tgxs.resolve(dev, raws)
        return resolve.resolve(x, d, set(tgxs.match(x, d)["features"]))

    def reg(x, name):
        return next(r for r in x["design"]["portrait"] if r["name"] == name)
    rs = {i: on(i) for i in sorted(raws)}
    pad = {i: next(e for e in r["elements"] if e["id"] == "touch-pad") for i, r in rs.items()}
    ok(all("each of 20 keys" in e["element"] for e in pad.values()) and pad["ws28b"]["judged"] == "fail" and pad["ws43b"]["verdict"] == "ok",
       "keys: each key is judged, not the field (%s)" % ", ".join("%s %.1f mm" % (i, e["mm"]) for i, e in pad.items()))
    ok(pad["ws28b"]["approved_by"] == pad["fnk0114b"]["approved_by"] == "keys_app-2in8-pad" and not rs["ws28b"]["open"],
       "an app's own approved deviation covers its keys on the 2.8 inch boards")
    r = on("ws28b", lambda x: reg(x, "pad").update(h=50))
    ok(r["verdict"] == "fail" and r["lapsed"] and "touch-pad" in r["open"], "smaller keys than approved: the deviation lapses, the finding is open again")
    alien = os.path.join(tempfile.mkdtemp(), "app")
    shutil.copytree(KEYS, alien, ignore=shutil.ignore_patterns("out", "firmware", "preview"))
    f = os.path.join(alien, "approved-deviations", "keys_app-2in8-pad.md")
    s = open(f).read().replace("app: keys_app", "app: all")
    open(f, "w").write(s)
    ok(stops(lambda: resolve.resolve_board(alien, "ws28b"), "for itself only"), "an app cannot approve a deviation for others")
    shutil.rmtree(os.path.dirname(alien))
    # the keys as C cuts them: inside the field, the gap between them, none smaller than judged
    good = True
    for r in rs.values():
        for o in r["layout"]["regions"]:
            k = o["keys"]
            if not k:
                continue
            for n, size, least in ((k["cols"], o["w"], k["w"]), (k["rows"], o["h"], k["h"])):
                at = [i * (size + k["gap"]) // n for i in range(n + 1)]
                ws = [at[i + 1] - k["gap"] - at[i] for i in range(n)]
                good = good and min(ws) == least and max(ws) - least <= 1 and at[-1] - k["gap"] == size
    ok(good, "keys: they fill their field to the pixel and differ by one pixel at most")
    fl = {i: next(o["flow"] for o in r["layout"]["regions"] if o["name"] == "about") for i, r in rs.items()}
    prof = resolve.ergonomics()["profiles"]["handheld"]
    am = {i: [resolve.arcmin(f["cap_px"] * rs[i]["properties"]["display.pitch_mm"], prof["view_mm"]["value"]) for f in w["steps"]] for i, w in fl.items()}
    ok(all(min(a) >= 16 and a == sorted(a) and a[fl[i]["start"]] >= 22 and w["cols_largest"] >= w["chars"] for (i, a), w in zip(am.items(), fl.values())),
       "running text: the smallest step reaches the minimum, it starts at the recommendation, the largest holds the line (%s steps)" % ", ".join(str(len(a)) for a in am.values()))
    r = on("fnk0114b", lambda x: reg(x, "about")["flow"].update(chars=60))
    ok(len(next(o["flow"]["steps"] for o in r["layout"]["regions"] if o["name"] == "about")) == 1 and "flow-about" in r["open"],
       "running text that asks for too many characters a line stays legible and is reported")
    ok(all(next(o["font"]["family"] for o in r["layout"]["regions"] if o["name"] == "value") == "hex" for r in rs.values()), "a font of the app's own, asked for by its family")
    ok(stops(lambda: on("ws28b", lambda x: reg(x, "value")["text"].update(font="nosuch")), "no font family nosuch")
       and stops(lambda: on("ws28b", lambda x: reg(x, "value")["text"].update(longest="xyz")), "no font has x y z"), "a family or a character that is not there is refused")
    def bad(change):
        x = {k: copy.deepcopy(v) for k, v in m.items() if not k.startswith("_")}
        change(x)
        import jsonschema
        return bool(list(jsonschema.Draft202012Validator(tgxs._app_schema()).iter_errors(x)))
    ok(bad(lambda x: reg(x, "pad").pop("touch")) and bad(lambda x: reg(x, "about").update(touch="center")) and not bad(lambda x: None),
       "keys without a place on the glass, and running text as a touch target, are refused by the schema")


def folders():
    tmp = tempfile.mkdtemp()
    try:
        a = os.path.join(tmp, "my-app")
        shutil.copytree(APP, a, ignore=shutil.ignore_patterns("out", "firmware", "preview"))
        i = tgxs.app_info(a)
        ok(i["home"] == a and i["app"] == "lvgl_app" and i["version"] == "P1V1R1" and i["ui"] == "lvgl", "an app in a folder of its own, by its path")
        f = os.path.join(a, "requires.yaml")
        s = open(f, encoding="utf-8").read()
        open(f, "w", encoding="utf-8").write(s.replace("version: P1V1R1\n", ""))
        ok(stops(lambda: tgxs.app_info(a), "states its version"), "without a version it is refused")
        open(f, "w", encoding="utf-8").write(re.sub(r"copyright: .*\n", "", s))
        ok(stops(lambda: tgxs.app_info(a), "copyright"), "ui: lvgl without a copyright line is refused")
        open(f, "w", encoding="utf-8").write(s.replace("  kind: regions\n", ""))
        ok(stops(lambda: tgxs.app_info(a), "design"), "ui: lvgl without a design of regions is refused")
        i = tgxs.app_info("smoketest")
        ok(i["home"] == ROOT and i["version"] == tgxs.VERSION and i["ui"] == "lvgl", "an app of this repository goes with its version")
        import factory
        ok(factory._app(APP)[:2] == ("lvgl_app", "P1V1R1"), "factory flash --app takes the same folder")
    finally:
        shutil.rmtree(tmp)


C = r'''
#include <stdio.h>
#include "localtime.h"
static int64_t s_now;
int64_t tk_now(void) { return s_now; }
int main(void) {
    char z[64]; long long u; tk_time_t t;
    while (scanf("%63s %lld", z, &u) == 2) {
        s_now = u;
        bool g = tk_zone_time(z, &t);
        printf("%d %d %d %d %d %d %d %d %d\n", g, t.year, t.month, t.day, t.hour, t.minute, t.second, t.weekday, t.offset_min);
    }
    return 0;
}
'''


def localtime():
    import datetime
    import random
    import zoneinfo
    rnd = random.Random(9)
    zones = sorted(json.load(open(os.path.join(ROOT, "catalog", "timezones.json"), encoding="utf-8"))["zones"])
    ask = [(rnd.choice(zones), rnd.randrange(1798300000, 4070900000)) for _ in range(20000)]
    ask += [("Europe/Berlin", x + k) for x in (1806195600, 1824944400) for k in (-1, 0, 1)]           # the changes of spring and autumn 2027
    tmp = tempfile.mkdtemp()
    try:
        open(os.path.join(tmp, "t.c"), "w").write(C)
        k = os.path.join(ROOT, "boards", "esp32", "timekeep")
        exe = os.path.join(tmp, "t")
        subprocess.check_call(["gcc", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-I", k, "-I", os.path.join(k, "include"), os.path.join(tmp, "t.c")]
                              + [os.path.join(k, f) for f in ("localtime.c", "tz.c", "tz_data.c")] + ["-o", exe])
        out = subprocess.run([exe], input="\n".join("%s %d" % a for a in ask + [("No/Where", 1798300000), ("Europe/Berlin", 0)]), capture_output=True, text=True).stdout.splitlines()
    finally:
        shutil.rmtree(tmp)
    bad = 0
    for (z, u), got in zip(ask, out):
        d = datetime.datetime.fromtimestamp(u, zoneinfo.ZoneInfo(z))
        want = "1 %d %d %d %d %d %d %d %d" % (d.year, d.month, d.day, d.hour, d.minute, d.second, d.isoweekday() % 7, d.utcoffset().total_seconds() // 60)
        bad += want != got
    ok(len(out) == len(ask) + 2 and bad == 0, "local date, time, weekday: %d moments in %d zones as Python has them, %d wrong" % (len(ask), len(zones), bad))
    ok(out[-2].startswith("0 ") and out[-1].startswith("0 "), "an unknown zone, a board without a time: false")


def model():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "mkmodel.py"), "--check"], capture_output=True, text=True)
    ok(r.returncode == 0, "the model and its examples are up to date %s" % (r.stdout + r.stderr).strip())
    core = open(os.path.join(ROOT, "docs", "target-xs-model.md"), encoding="utf-8").read()
    ok(len(core.encode()) < 50000, "the model stays short enough to be read to the end: %d KB" % (len(core.encode()) // 1024))
    heads = re.findall(r"^## (\d+) ", core, re.M)
    ok(heads == [str(i) for i in range(16)] and max(int(x) for x in re.findall(r"section (\d+)", core)) < 16, "its sections are numbered from the rules in short to the last check")
    app = core[core.index("## 11 "):core.index("## 12 ")]
    ok("#if" not in app and "{{" not in core, "the small app in it keeps the rules")
    s = open(os.path.join(ROOT, "docs", "target-xs-examples.md"), encoding="utf-8").read()
    ok(not re.search(r"^\s*#\s*if.*APP_(FEAT|HAS)", s, re.M), "no example has a condition of the preprocessor on a part")
    files = ["main.c", "page_direct.c", "page_smooth.c", "pages.h"]
    for f in ["apps/smoketest/requires.yaml"] + ["apps/smoketest/main/" + x for x in files] + ["tests/lvgl_app/main/main.c"]:
        ok(open(os.path.join(ROOT, f), encoding="utf-8").read().rstrip() in s, "the examples have %s completely" % f)
    ok(sorted(os.listdir(os.path.join(ROOT, "apps", "smoketest", "main"))) == files, "and these are all sources of the Smoketest")
    src = "".join(open(os.path.join(ROOT, "apps", "smoketest", "main", f), encoding="utf-8").read() for f in files)
    inc = set(re.findall(r'#include [<"]([^>"]+)[>"]', src))
    ok(inc == {"stdio.h", "string.h", "pages.h", "tgxs_lvgl.h"}, "the Smoketest uses the interface only, nothing below it: %s" % ", ".join(sorted(inc)))
    ok("DEV_TARGET" not in src and not re.search(r"#if.*DEV_", src), "and decides nothing by board or chip")
    for f in ("app-prompt.md", "app-prompt.de.md"):
        p = open(os.path.join(ROOT, "prompt", f), encoding="utf-8").read()
        ok(all(re.search(r"^## %s " % x, p, re.M) for x in ("A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8")), "prompt/%s has all its parts" % f)


def preview():
    import lvgl
    have = os.path.isfile(os.path.join(ROOT, "_local", "lvgl-" + lvgl.VERSION, "lvgl", "lvgl.h")) or os.environ.get("TGXS_LVGL")
    try:
        from PIL import Image
    except ImportError:
        have = False
    if not have or not shutil.which("gcc"):
        print("skip  LVGL preview: needs gcc, Pillow and LVGL (python tools/lvgl.py)")
        return
    tmp = tempfile.mkdtemp()
    try:
        def pv(app, *a):
            return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "preview.py"), app, "--out", tmp] + list(a), capture_output=True, text=True)
        r = pv(APP, "ws28b", "fnk0114b", "--shot", "before@200", "--tap", "50,70@300")
        a, b = (Image.open(os.path.join(tmp, "lvgl_app_ws28b%s.png" % x)).convert("RGB") for x in ("_before", ""))
        ok(r.returncode == 0 and a.size == (480, 640) and Image.open(os.path.join(tmp, "lvgl_app_fnk0114b.png")).size == (240, 320), "an LVGL app is drawn in each panel's pixels")
        box = (48, 384, 432, 512)
        ok(a.crop(box).tobytes() != b.crop(box).tobytes(), "a tap reaches the app: the button's text has changed")
        ok("finding" not in r.stdout, "nothing cut off")
        c = os.path.join(tmp, "app")
        shutil.copytree(APP, c, ignore=shutil.ignore_patterns("out", "firmware", "preview"))
        f = os.path.join(c, "main", "main.c")
        s = open(f, encoding="utf-8").read()
        open(f, "w", encoding="utf-8").write(s.replace('"running since the start"', '"RUNNING FOR A LONG TIME SINCE THE START OF IT"'))
        ok("finding lvgl_app_ws43b: text cut off" in pv(c, "ws43b").stdout, "a label whose text is cut off is found")
        r = pv(CPP, "ws28b", "fnk0114b", "--tap", "50,84@50", "--tap", "50,84@1000", "--after", "4000")
        n = [int(x) for x in re.findall(r"count (\d+)", r.stdout)]
        ok(r.returncode == 0 and max(n) > 1900 and "no worker" not in r.stdout and "two workers" not in r.stdout and "finding" not in r.stdout,
           "a C++ app with a shared core, a worker, a QR code and an image: drawn, the worker counts")
        ok("partition 3072 KB" in r.stdout and "partition 6144 KB" in r.stdout, "tgxs_mem() tells the size of the app's partition")
        r = pv(KEYS, "ws28b", "fnk0114b", "--tap", "20,30@300", "--tap", "40,40@500", "--tap", "75,55@700", "--shot", "keys@1000", "--tap", "50,87@1200",
               "--shot", "help@1700", "--tap", "20,88@1900", "--shot", "smaller@2400", "--tap", "80,88@2600", "--after", "3400")
        ok(r.returncode == 0 and "keys: 000000C9" in r.stdout and "finding" not in r.stdout, "the keys app: three taps give 0C9, a font of its own, nothing cut off")
        def same(a, b):
            return all(open(glob.glob(os.path.join(tmp, "**", "keys_app_%s_%s.png" % (i, a)), recursive=True)[0], "rb").read()
                       == open(glob.glob(os.path.join(tmp, "**", "keys_app_%s%s.png" % (i, b)), recursive=True)[0], "rb").read() for i in ("ws28b", "fnk0114b"))
        ok(not same("help", "_smaller") and not same("help", "_keys"), "running text: a tap makes it smaller, another leads back")
        open(f, "w", encoding="utf-8").write(s.replace("tgxs_start();", "tgxs_start(); int unused;"))
        ok("unused variable" in pv(c, "ws43b").stderr, "a warning of the compiler stops the preview, as told")
    finally:
        shutil.rmtree(tmp)


def main():
    regions()
    worker()
    keys_and_flow()
    folders()
    localtime()
    model()
    preview()
    print("test_apps: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
