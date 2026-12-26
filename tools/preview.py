#!/usr/bin/env python3
# Target-XS - PC preview: an app's screen on every board, from the resolved layout, before anything is flashed
# Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""For each board the app fits: tgxs gen writes the board's headers with the resolved layout, the app's own
screen code is built for the PC together with tools/preview/host_disp.c, and the picture it draws is saved.

    python tools/preview.py smoketest [board ...] [--out docs/preview] [--governance <folder>]

Writes, per board, <app>_<board>.png in the panel's own pixels (and <app>_<board>_calibration.png for
resistive panels), and <app>_sheet.png: all boards side by side at their true size (10 pixels per mm, a
millimetre grid), each with its ergonomic verdict. Then <app>_report.md, the resolver's report.
Needs gcc and Pillow.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import resolve  # noqa: E402
import tgxs  # noqa: E402

ROOT = tgxs.ROOT
APPS = {"smoketest": {"src": ["apps/smoketest/main/screen.c", "apps/smoketest/main/font8x16.c"],
                      "inc": "apps/smoketest/main", "main": "tools/preview/smoketest_main.c"}}
PX_PER_MM = 10


def _rgb565_to_png(raw, w, h, path):
    from PIL import Image
    px = bytearray()
    for i in range(0, len(raw), 2):
        v = raw[i] | raw[i + 1] << 8
        r, g, b = (v >> 11) & 0x1F, (v >> 5) & 0x3F, v & 0x1F
        px += bytes(((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)))
    img = Image.frombytes("RGB", (w, h), bytes(px))
    img.save(path)
    return img


def render(app, dev_id, out):
    spec = APPS[app]
    tmp = tempfile.mkdtemp()
    try:
        gen = os.path.join(tmp, "gen")
        tgxs.gen(dev_id, gen, app=app)
        exe = os.path.join(tmp, "preview")
        cmd = ["gcc", "-std=c11", "-O1", "-Wall", "-Werror", "-I", gen, "-I", os.path.join(ROOT, spec["inc"])]
        cmd += [os.path.join(ROOT, f) for f in spec["src"] + [spec["main"]]] + [os.path.join(HERE, "preview", "host_disp.c"), "-o", exe]
        subprocess.check_call(cmd)
        main_raw, cal_raw = os.path.join(tmp, "main.raw"), os.path.join(tmp, "cal.raw")
        subprocess.check_call([exe, main_raw, cal_raw])
        d = tgxs.resolve(dev_id)
        w, h = d["display"]["width"], d["display"]["height"]
        pics = {"main": _rgb565_to_png(open(main_raw, "rb").read(), w, h, os.path.join(out, "%s_%s.png" % (app, dev_id)))}
        if os.path.exists(cal_raw):
            pics["calibration"] = _rgb565_to_png(open(cal_raw, "rb").read(), w, h,
                                                 os.path.join(out, "%s_%s_calibration.png" % (app, dev_id)))
        return pics
    finally:
        shutil.rmtree(tmp)


def sheet(app, items, out):
    """all boards at their true size: PX_PER_MM pixels per millimetre, a millimetre grid behind them"""
    from PIL import Image, ImageDraw
    pad, label_h = 40, 150
    sized = []
    for dev_id, img, r in items:
        pitch = r["properties"]["display.pitch_mm"]
        sw, sh = round(img.width * pitch * PX_PER_MM), round(img.height * pitch * PX_PER_MM)
        sized.append((dev_id, img.resize((sw, sh), Image.NEAREST), r))
    W = pad + sum(s[1].width + pad for s in sized)
    H = pad + max(s[1].height for s in sized) + label_h + pad
    can = Image.new("RGB", (W, H), (250, 250, 248))
    dr = ImageDraw.Draw(can)
    for x in range(0, W, PX_PER_MM):
        dr.line([(x, 0), (x, H)], fill=(205, 215, 225) if x % (10 * PX_PER_MM) == 0 else (235, 238, 242))
    for y in range(0, H, PX_PER_MM):
        dr.line([(0, y), (W, y)], fill=(205, 215, 225) if y % (10 * PX_PER_MM) == 0 else (235, 238, 242))
    x = pad
    for dev_id, img, r in sized:
        can.paste(img, (x, pad))
        p, lay = r["properties"], r["layout"]
        text = r["elements"][0]
        y = pad + img.height + 12
        lines = ["%s  %.1f in, %d x %d px, %.0f ppi" % (dev_id, p["display.diag_in"], r["w"], r["h"], p["display.ppi"]),
                 "scale %d, bars %.0f %%" % (lay["scale"], 100 * lay["flex_share"]),
                 "capitals %.2f mm = %.1f' (min %d', rec %d')" % (text["mm"], text["arcmin"], text["min"], text["rec"]),
                 "verdict: %s (%s), %d approved, %d open" % (r["verdict"].upper(), r["mode"], len(r["approved"]), len(r["open"]))]
        for i, t in enumerate(lines):
            dr.text((x, y + 18 * i), t, fill=(30, 30, 30) if i != 3 else
                    {"ok": (20, 130, 60), "warn": (190, 120, 0), "fail": (190, 30, 30)}[r["verdict"]])
        x += img.width + pad
    dr.text((pad, H - pad + 8), "true size at %d px per mm; grid 1 mm, bold every 10 mm. "
            "(C) 2026 Thomas Walloschke, secon trust consult" % PX_PER_MM, fill=(90, 90, 90))
    path = os.path.join(out, "%s_sheet.png" % app)
    can.save(path)
    return path


def main(argv):
    if len(argv) < 2 or argv[1] not in APPS:
        print(__doc__)
        return 2
    app, args = argv[1], argv[2:]
    out = os.path.join(ROOT, "docs", "preview")
    if "--out" in args:
        i = args.index("--out")
        out = os.path.abspath(args[i + 1])
        args = args[:i] + args[i + 2:]
    if "--governance" in args:                        # for the resolver here and for tgxs gen in render()
        i = args.index("--governance")
        os.environ["TGXS_GOVERNANCE"] = os.path.abspath(args[i + 1])
        args = args[:i] + args[i + 2:]
    os.makedirs(out, exist_ok=True)
    boards = args or sorted(tgxs.raw_all())
    items, rs = [], []
    for b in boards:
        r = resolve.resolve_board(app, b)
        rs.append(r)
        if not r or not r["fits"]:
            print("preview: %s skipped on %s: %s" % (app, b, "; ".join(r["reasons"]) if r else "no design"))
            continue
        pics = render(app, b, out)
        items.append((b, pics["main"], r))
        print("preview: %s_%s.png%s" % (app, b, " (+ calibration)" if "calibration" in pics else ""))
    if items:
        print("preview: %s" % os.path.relpath(sheet(app, items, out), ROOT))
    rep = os.path.join(out, "%s_report.md" % app)
    with open(rep, "w", encoding="utf-8") as f:
        f.write("# %s: resolved layout and ergonomic verdict\n\n" % app)
        f.write("Generated by `tools/preview.py %s` (Target-XS %s). Sizes from the boards' stated diagonals; "
                "sensor values in the pictures are samples.\n\n" % (app, tgxs.VERSION))
        f.write("![true size](%s_sheet.png)\n\n```\n%s\n```\n\n" % (app, resolve.text_report(rs)))
        f.write("(C) 2026 Thomas Walloschke, secon trust consult\n")
    print("preview: %s" % os.path.relpath(rep, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
