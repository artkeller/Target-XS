#!/usr/bin/env python3
# Target-XS - tests of the resolver: the design mapped to each board, the verdict, the preview
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import resolve  # noqa: E402
import tgxs  # noqa: E402

FAILS = []


def ok(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def legacy(d, built):
    """the Smoketest layout as main.c computed it up to P1V1R3 (scale from 480 px, fixed rows)"""
    W, H = d["display"]["width"], d["display"]["height"]
    S = 2 if min(W, H) >= 480 else 1
    LH = 16 * S + 2
    cl = 1 if 47 * 8 * S <= W else 2
    imu, rtc = int("imu" in built), int("rtc" in built)
    rows = 2 + imu + rtc
    return {"scale": S, "line_h": LH, "copyright_lines": cl, "flex_y0": 3 * LH + 6,
            "flex_y1": H - (rows + cl) * LH - 6,
            "rows": {"copyright": 0, "out": cl, "touch": cl + 1, **({"imu": cl + 2} if imu else {}),
                     **({"rtc": cl + 2 + imu} if rtc else {})}}


def main():
    whole = tgxs.load_app("smoketest")
    m = {k: v for k, v in whole.items() if k != "design_rows"}
    m["design"] = whole["design_rows"]              # page 1 of the Smoketest, the one in rows
    raws = tgxs.raw_all()
    ids = sorted(raws)
    res = {}
    for i in ids:
        d = tgxs.resolve(i, raws)
        mt = tgxs.match(m, d)
        r = resolve.resolve(m, d, set(mt["features"]))
        res[i] = r
        lg = legacy(d, set(mt["features"]))
        lay = r["layout"]
        got = {"scale": lay["scale"], "line_h": lay["line_h"], "copyright_lines": lay["copyright_lines"],
               "flex_y0": lay["flex_y0"], "flex_y1": lay["flex_y1"], "rows": {b["name"]: b["row"] for b in lay["bottom"]}}
        ok(got == lg, "%s: the resolved layout is the one main.c computed up to P1V1R3 (%s)" % (i, got))
        ok(r["dropped"] == [], "%s: no row had to yield" % i)

    # both pages of the Smoketest: the result carries the page in rows beside the one in regions, and one verdict for both
    for i in ids:
        d = tgxs.resolve(i, raws)
        r = resolve.resolve(whole, d, set(tgxs.match(whole, d)["features"]))
        c = next(o for o in r["layout"]["regions"] if o["name"] == "copyright")
        mm = c["font"]["cap_px"] * r["properties"]["display.pitch_mm"]
        ok(r["fits"] and r["layout"]["kind"] == "regions" and r["rows"]["layout"]["scale"] == res[i]["layout"]["scale"] and (r["verdict"] != "fail" or i == "cyd2usb" and [x for x in r["open"] if x != "text" and not x.startswith("text-")] == ["touch-calibration_corner"])
           and all(e["verdict"] != "fail" for e in r["elements"]),            # its corner marks of 3.5 mm wait for a person's decision, as those of the Freenove boards once did
           "%s: both pages resolved, nothing fails" % i)
        ok(1.05 <= mm <= 1.30 and resolve.text_width(c["font"], whole["copyright"]) <= c["w"] and "all-copyright-micro" in r["approved"],
           "%s: the copyright line on one line in micro type, capitals %.2f mm, approved for every app" % (i, mm))

    # a display of 2.0 inch with 320 x 240 (the planned CoreS3-Lite): 12 px has capitals of 1.14 mm, and is taken
    with open(os.path.join(ROOT, "ui", "fonts", "metrics.json"), encoding="utf-8") as f:
        fs = sorted((x for x in json.load(f)["fonts"] if "H" in x["adv16"]), key=lambda x: x["size"])
    c = resolve._micro(fs, whole["copyright"], 305, 20, 50.8 / 400, resolve.governance()["standard"]["profiles"]["handheld"]["micro_mm"])
    ok(c["size"] == 12 and resolve.text_width(c, whole["copyright"]) <= 305, "2.0 inch, 320 x 240: the copyright line in 12 px, %.2f mm, one line" % (c["cap_px"] * 0.127))

    # the properties and the verdict (sizes from the stated diagonals)
    p = res["ws28b"]["properties"]
    ok(abs(p["display.ppi"] - 285.71) < 0.05 and abs(p["display.pitch_mm"] - 0.0889) < 0.0005, "ws28b: 286 ppi, pixel 0.089 mm")
    t28 = res["ws28b"]["elements"][0]
    ok(t28["px"] == 20 and abs(t28["arcmin"] - 20.4) < 0.1 and t28["judged"] == "warn" and t28["verdict"] == "approved"
       and t28["approved_by"] == "smoketest-ws28b-text",
       "ws28b: capitals 20 px = 20.4' at 300 mm: below 22', approved by smoketest-ws28b-text (%.2f)" % t28["arcmin"])
    t43 = res["ws43b"]["elements"][0]
    ok(t43["verdict"] == "ok" and t43["arcmin"] >= 22, "ws43b: capitals above the recommendation at 300 mm (ok)")
    cal = [e for e in res["fnk0114b"]["elements"] if e["id"] == "touch-calibration_corner"]
    ok(len(cal) == 1 and cal[0]["judged"] == "fail" and cal[0]["min_mm"] == 12 and cal[0]["verdict"] == "approved",
       "fnk0114b: the 20 px corner mark is judged against 12 mm, fails, and is approved")
    pr = {p["id"]: p["state"] for r in res.values() for p in r["proposal"]}
    ok(pr.get("ws28b/text/scale-3") == "rejected" and pr.get("fnk0114b/text/scale-2") == "rejected"
       and pr.get("fnk0114s/text/scale-2") == "rejected" and pr.get("fnk0114b/touch-calibration_corner/68px") == "rejected"
       and pr.get("fnk0114s/touch-calibration_corner/69px") == "rejected", "the rejected proposals are reported as rejected, by id")
    ok(res["ws28b"]["open"] == ["line-header"]
       and res["ws28b"]["verdict"] == "warn", "a finding without a decision stays open and sets the verdict")
    ok(res["fnk0114s"]["verdict"] == "ok" and len(res["fnk0114s"]["approved"]) == 2, "fnk0114s: ok, with two approved deviations")

    # the governance folder: frozen values lapse, another folder can be given
    gov = resolve.governance()
    ok(gov["standard"]["profiles"]["handheld"]["view_mm"]["value"] == 300 and gov["standard"]["status"] == "example",
       "governance: the internal standard (an example) sets 300 mm")
    g2 = copy.deepcopy(gov)
    next(x for x in g2["exceptions"] if x["id"] == "smoketest-ws28b-text")["accepted"]["mm"] = 1.80
    mt = tgxs.match(m, tgxs.resolve("ws28b", raws))
    r = resolve.resolve(m, tgxs.resolve("ws28b", raws), set(mt["features"]), gov=g2)
    ok(r["elements"][0]["verdict"] == "warn" and r["lapsed"] and r["lapsed"][0]["deviation"] == "smoketest-ws28b-text"
       and r["proposal"][0]["state"] == "open", "an element worse than the frozen value: the deviation lapses, the finding is open again")
    g3 = copy.deepcopy(gov)
    g3["standard"]["profiles"]["handheld"]["view_mm"]["value"] = 400
    g3["exceptions"] = []
    r = resolve.resolve(m, tgxs.resolve("ws28b", raws), set(mt["features"]), gov=g3)
    ok(r["elements"][0]["verdict"] == "fail" and abs(r["elements"][0]["arcmin"] - 15.3) < 0.1,
       "another governance (400 mm, no deviations): ws28b fails at 15.3', as in the first result")
    tmpg = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(ROOT, "governance"), os.path.join(tmpg, "g"))
        shutil.rmtree(os.path.join(tmpg, "g", "exceptions"))
        out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "resolve.py"), "smoketest", "--summary",
                              "--governance", os.path.join(tmpg, "g"), "fnk0114s"], capture_output=True, text=True)
        ok(out.returncode == 0 and '"approved": []' in out.stdout and "touch-calibration_corner" in out.stdout,
           "--governance <folder>: judged by that folder (no approved deviations there)")
        os.remove(os.path.join(tmpg, "g", "policies", "ergonomics-governance.md"))
        out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "resolve.py"), "smoketest",
                              "--governance", os.path.join(tmpg, "g")], capture_output=True, text=True)
        ok(out.returncode != 0 and "ergonomics-governance.md" in (out.stderr + out.stdout), "a governance folder without its policy is refused")
    finally:
        shutil.rmtree(tmpg)
    ok(not [e for e in res["ws28b"]["elements"] if "calibration_corner" in e["element"]],
       "ws28b: no corner calibration, no corner target judged")
    long = copy.deepcopy(m)
    next(b for b in long["design"]["bottom"] if b["name"] == "touch")["chars"] = 31
    mt = tgxs.match(long, tgxs.resolve("ws28b", raws))
    r = resolve.resolve(long, tgxs.resolve("ws28b", raws), set(mt["features"]))
    cut = [e for e in r["elements"] if e["element"] == "line touch"]
    ok(cut and cut[0]["verdict"] == "warn" and cut[0]["cols"] == 30 and "ws28b/line-touch/shorten-30" in [p["id"] for p in r["proposal"]],
       "ws28b: a line of 31 characters is found cut off at 30")
    ok(all(r["mode"] == "report" for r in res.values()), "mode report: layouts are built as designed")
    ok("view_mm" not in res["ws28b"]["provisional"] and "resistive_factor" in res["ws28b"]["provisional"]
       and "design.flex.min_share" in res["ws28b"]["provisional"], "provisional values are named in the result (view_mm is decided)")

    # a row yields when the bars get too little; aspect and grid refuse a board
    d = copy.deepcopy(tgxs.resolve("ws28b", raws))
    m2 = copy.deepcopy(m)
    m2["design"]["flex"]["min_share"] = 0.52
    mt = tgxs.match(m2, d)
    r = resolve.resolve(m2, d, set(mt["features"]))
    ok([x["row"] for x in r["dropped"]] == ["rtc"] and r["layout"]["flex_share"] >= 0.52 and "rtc" not in
       {b["name"] for b in r["layout"]["bottom"]}, "bars below their share: the RTC row (lowest rank) yields first")
    m2["design"]["flex"]["min_share"] = 0.90
    r = resolve.resolve(m2, d, set(mt["features"]))
    ok(not r["fits"] and "needs 90" in r["reasons"][0], "no row left to yield: the board does not fit, with the reason")
    m2["design"]["flex"]["min_share"] = 0.40
    m2["design"]["on_short"] = "skip"
    m2["design"]["flex"]["min_share"] = 0.52
    r = resolve.resolve(m2, d, set(mt["features"]))
    ok(not r["fits"] and r["dropped"] == [], "on_short skip: nothing yields, the board is skipped")
    d2 = copy.deepcopy(d)
    d2["display"]["width"], d2["display"]["height"] = 480, 1200
    r = resolve.resolve(m, d2, set(mt["features"]))
    ok(not r["fits"] and "aspect" in r["reasons"][0], "an aspect outside the design's range is refused")
    d2["display"]["width"], d2["display"]["height"] = 200, 300
    r = resolve.resolve(m, d2, set(mt["features"]))
    ok(not r["fits"] and "below the grid" in r["reasons"][0], "a panel below the grid of 240 x 320 is refused")

    # devapp.h carries the layout; a row not shown is -1
    tmp = tempfile.mkdtemp()
    try:
        tgxs.gen("ws43b", tmp, app="smoketest")
        h = open(os.path.join(tmp, "devapp.h"), encoding="utf-8").read()
        ok(re.search(r"APP_SCALE\s+2\b", h) and re.search(r"APP_FLEX_Y1\s+338\b", h) and re.search(r"APP_ROW_IMU\s+-1\b", h)
           and re.search(r"APP_ROW_RTC\s+3\b", h), "ws43b devapp.h: scale 2, bars to 338, no IMU row, RTC row 3")
        ok('APP_COPYRIGHT                "(C) 2026 Thomas Walloschke, secon trust consult"' in h,
           "the copyright text comes from the design, once")
        ok(re.search(r"APP_ERGO_APPROVED\s+1\b", h) and re.search(r"APP_ERGO_OPEN\s+0\b", h)
           and 'APP_ERGO_GOVERNANCE          "TGXS-STD-ERG (example)"' in h, "ws43b devapp.h: one deviation (the copyright line), nothing open, the governance named")
        # the preview: the app's own screen code built for the PC
        if shutil.which("gcc"):
            try:
                import PIL  # noqa: F401
                out = os.path.join(tmp, "pv")
                rc = subprocess.call([sys.executable, os.path.join(ROOT, "tools", "preview.py"), "smoketest", "--out", out],
                                     stdout=subprocess.DEVNULL)
                from PIL import Image
                sizes = {i: Image.open(os.path.join(out, "smoketest_%s.png" % i)).size for i in ids}
                ok(rc == 0 and sizes == {"cyd2usb": (320, 240), "fnk0114b": (240, 320), "fnk0114s": (320, 480), "ws28b": (480, 640), "ws43b": (800, 480)},
                   "preview: one picture per board in the panel's pixels")
                ok(os.path.exists(os.path.join(out, "smoketest_sheet.png")) and os.path.exists(os.path.join(out, "smoketest_fnk0114b_calibration.png"))
                   and not os.path.exists(os.path.join(out, "smoketest_ws28b_calibration.png")),
                   "preview: the true-size sheet, and a calibration picture for the resistive panels only")
                img = Image.open(os.path.join(out, "smoketest_ws28b.png")).convert("RGB")
                ok(img.getpixel((30, 200)) == (255, 255, 255) and img.getpixel((450, 200)) == (0, 0, 0)
                   and img.getpixel((240, 107)) != img.getpixel((240, 108)), "preview ws28b: white and black bars, bars start at row 108")
                two = [Image.open(os.path.join(out, "smoketest_%s_page2.png" % i)).convert("RGB") for i in ids]
                ok([t.size for t in two] == [sizes[i] for i in ids] and all(len(t.getcolors(1 << 20)) > 60 for t in two),
                   "preview: page 2 of each board, after a tap on the top, with smooth type")
            except ImportError:
                print("skip  preview: Pillow not installed")
        else:
            print("skip  preview: no gcc")
    finally:
        shutil.rmtree(tmp)
    print("test_resolve: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
