#!/usr/bin/env python3
# Target-XS - makes docs/target-xs-model.md, the description of Target-XS for whoever writes an app without the repository
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/mkmodel.py [--check]     the templates beside it + the sources of this release -> docs/target-xs-model.md, the
                                          rules and interfaces, and docs/target-xs-examples.md, complete apps

Interfaces, tables and examples are taken from the files themselves. --check: exit 1 when one of the two is out of date."""
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lvgl  # noqa: E402
import resolve  # noqa: E402
import tgxs  # noqa: E402

ROOT = tgxs.ROOT
DOCS = ("target-xs-model", "target-xs-examples")
IFACE = {  # the capability as an app uses it; anything not here has no interface yet
    "display": "LVGL, or `disp_fill`, `disp_text`", "backlight": "`bl_set`", "backlight_dim": "`bl_set` with values between; `bl_dimmable()`",
    "touch": "LVGL's events, or `touch_read`", "multitouch": "`touch_points`; LVGL itself follows one finger", "sound": "`snd_beep`, `snd_pattern`, `snd_default_on`", "led": "`led_rgb`", "imu": "`imu_read`",
    "rtc": "`tk_local`; the time survives a restart", "rtc_battery": "`tk_battery`, `tk_battery_text`", "psram": "`heap_caps_malloc(n, MALLOC_CAP_SPIRAM)` from `esp_heap_caps.h`; `tgxs_mem()`",
    "battery": "`bat_text`"}


def _read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read().rstrip()


def _hello(*p):
    """the app the studio begins a new one with, as it comes out"""
    put = {"app": "hello", "title": "Hello", "ID": "HELLO", "date": tgxs.HEADER.split("-")[2][:8], "copyright": "(C) 2026 Your Name"}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: put[m.group(1)], _read("tools", "template", *p))


def _macros(dev, app):
    with tempfile.TemporaryDirectory() as t:
        tgxs.gen(dev, t, app=app)
        s = open(os.path.join(t, "devapp.h"), encoding="utf-8").read()
    return s[s.index("// resolved layout"):].rstrip()


def _table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows])


def make():
    raws = tgxs.raw_all()
    ds = [tgxs.resolve(i, raws) for i in sorted(raws)]
    ps = [resolve.board_properties(d) for d in ds]
    prof = resolve.governance(folder=os.path.join(ROOT, "governance"))["standard"]["profiles"]["handheld"]
    with open(os.path.join(ROOT, "catalog", "timezones.json"), encoding="utf-8") as f:
        tz = json.load(f)
    boards, caps = [], []
    for d, p in zip(ds, ps):
        w, h = d["display"]["width"], d["display"]["height"]
        boards.append(["`%s`" % d["id"], d["name"], "%d x %d, %s" % (w, h, "landscape" if w > h else "portrait"), "%.1f in, %.0f ppi" % (p["display.diag_in"], p["display.ppi"]),
                       "%s, %d point%s" % (p["touch.kind"], p["touch.points"], "" if p["touch.points"] == 1 else "s"),
                       "%s, %d MB flash, app up to %d MB, %s" % (d["chip"]["target"], d["chip"]["flash_mb"], d["chip"]["app_mb"], "%d MB PSRAM" % d["chip"]["psram_mb"] if d["chip"]["psram_mb"] else "no PSRAM")])
        c = tgxs.capabilities(d)
        caps.append(["`%s`" % d["id"]] + ["yes" if c[n]["has"] else "-" for n in IFACE])
    fs = resolve.fonts()
    clock = _read("boards", "esp32", "timekeep", "include", "timekeep.h")
    pitch = [p["display.pitch_mm"] for p in ps]
    v = {
        "HEADER": tgxs.HEADER.replace("\n", " | "), "VERSION": tgxs.VERSION, "LVGL": lvgl.VERSION,
        "CAPS": "\n".join("| `%s` | %s | %s |" % (n, what, IFACE.get(n, "none yet: do not use")) for n, what in tgxs.CAPS),
        "BOARDS": _table(["id", "board", "panel in pixels", "size", "touch", "chip"], boards), "BOARDCAPS": _table(["id"] + ["`%s`" % n for n in IFACE], caps),
        "TOUCH": ", ".join("%g mm (%s)" % (x["value"], k) for k, x in prof["touch_mm"].items()),
        "VIEW": str(prof["view_mm"]["value"]), "MIN": str(prof["text_min_arcmin"]["value"]), "REC": str(prof["text_rec_arcmin"]["value"]),
        "PITCH": "%.3f to %.3f" % (min(pitch), max(pitch)),
        "REGIONMACROS": _macros("ws43b", os.path.join(ROOT, "tests", "lvgl_app") + "/"), "SMOKE_MACROS": _macros("ws28b", "smoketest"),
        "FONTS": _table(["font", "capital, px", "line, px", "digit, px wide"], [["`%s`" % f["name"], str(f["cap_px"]), str(f["line_h"]), "%g" % (f["adv16"]["0"] / 16)] for f in fs]),
        "NUMCHARS": "".join(c for c in next(f for f in fs if "num" in f["name"])["adv16"] if c != " "),
        "TGXS_H": _read("boards", "esp32", "board", "include", "tgxs.h"), "LVGL_H": _read("boards", "esp32", "lvgl_port", "include", "tgxs_lvgl.h"),
        "TIMEKEEP": "\n".join([clock[clock.index("// The RTC battery, as a line"):clock.index("// Another command on the console")].rstrip(), "",
                               clock[clock.index("// The RTC, read now"):]]),
        "HELLO_REQ": _hello("requires.yaml"), "HELLO_MAIN": _hello("main", "main.c"),
        "ZONES": str(len(tz["zones"])), "IANA": tz["iana"],
        "SMOKE_REQ": _read("apps", "smoketest", "requires.yaml"), "SMOKE_MAIN": _read("apps", "smoketest", "main", "main.c"),
        "SMOKE_PAGES_H": _read("apps", "smoketest", "main", "pages.h"), "SMOKE_DIRECT": _read("apps", "smoketest", "main", "page_direct.c"),
        "SMOKE_SMOOTH": _read("apps", "smoketest", "main", "page_smooth.c"),
        "WORKER_H": _read("boards", "esp32", "board", "include", "tgxs_worker.h"), "MICRO": "%g" % prof["micro_mm"]["value"],
        "KEYS_REQ": _read("tests", "keys_app", "requires.yaml"), "KEYS_MAIN": _read("tests", "keys_app", "main", "main.c"),
        "KEYS_DEV": _read("tests", "keys_app", "approved-deviations", "keys_app-2in8-pad.md"),
        "CPP_REQ": _read("tests", "cpp_app", "app", "requires.yaml"), "CPP_MAIN": _read("tests", "cpp_app", "app", "main", "app.cpp"),
        "CPP_CORE": _read("tests", "cpp_app", "core", "counter.h"), "CPP_PIC": _read("tests", "cpp_app", "app", "main", "picture.c"),
        "LV_REQ": _read("tests", "lvgl_app", "requires.yaml"), "LV_MAIN": _read("tests", "lvgl_app", "main", "main.c")}
    ts = [_read("tools", n + ".template.md") + "\n" for n in DOCS]
    names = {x for t in ts for x in re.findall(r"\{\{([A-Z_]+)\}\}", t)}
    if names != set(v):
        sys.exit("mkmodel: templates and values differ: %s" % ", ".join(sorted(names ^ set(v))))
    return [re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: v[m.group(1)], t) for t in ts]


def main(argv):
    if argv[1:] not in ([], ["--check"]):
        print(__doc__)
        return 2
    bad = 0
    for n, s in zip(DOCS, make()):
        f = os.path.join(ROOT, "docs", n + ".md")
        if argv[1:]:
            same = os.path.isfile(f) and _read("docs", n + ".md") + "\n" == s
            bad += not same
            print("mkmodel: docs/%s.md is %s" % (n, "up to date" if same else "OUT OF DATE"))
            continue
        with open(f, "w", encoding="utf-8") as x:
            x.write(s)
        print("mkmodel: docs/%s.md written (%d lines, %d KB)" % (n, s.count("\n"), len(s.encode()) // 1024))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
