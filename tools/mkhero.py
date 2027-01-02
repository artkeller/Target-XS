#!/usr/bin/env python3
# Target-XS - makes docs/hero.png, the picture at the top of the README: one app on five boards
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/mkhero.py            docs/preview/clock_<board>.png -> docs/hero.png

What the displays show is the output of tools/preview.py, not a drawing: run "python tools/preview.py clock" first. The
boards stand in their true sizes to each other. Needs Chromium or Google Chrome and npm (for two fonts, SIL OFL 1.1)."""
import base64
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import resolve  # noqa: E402
import tgxs  # noqa: E402

ROOT = tgxs.ROOT
W, H, MM = 1240, 620, 3.02                          # the picture; CSS pixels per millimetre of a board
CX, CY = 868, 292                                   # the app in the middle
PLACE = {"ws28b": (706, 143, -5), "ws43b": (1048, 137, 3), "fnk0114b": (688, 452, 4), "fnk0114s": (1094, 437, -4), "cyd2usb": (880, 517, 2)}      # centre and turn


def uri(path, kind):
    with open(path, "rb") as f:
        return "data:%s;base64,%s" % (kind, base64.b64encode(f.read()).decode())


def traces():
    """conductors from the app to the boards, bright, and dim ones to the edges"""
    rnd, out = random.Random(28), []

    def path(x0, y0, x1, y1, bright):
        # level or upright first, a bend of 45 degrees, then on
        dx, dy = x1 - x0, y1 - y0
        k = min(abs(dx), abs(dy))
        sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        a = rnd.uniform(0.25, 0.7)
        if abs(dx) > abs(dy):
            m = x0 + (dx - sx * k) * a
            p = [(x0, y0), (m, y0), (m + sx * k, y1), (x1, y1)]
        else:
            m = y0 + (dy - sy * k) * a
            p = [(x0, y0), (x0, m), (x1, m + sy * k), (x1, y1)]
        d = "M" + " L".join("%.1f %.1f" % q for q in p)
        if bright:
            out.append('<path d="%s" class="glow"/><path d="%s" class="on"/><circle cx="%.1f" cy="%.1f" r="3.2" class="dot"/>' % (d, d, x1, y1))
        else:
            out.append('<path d="%s" class="off"/><circle cx="%.1f" cy="%.1f" r="3" class="ring"/>' % (d, x1, y1))
    for i in range(46):
        side = i % 4
        x0, y0 = [(CX + 50, CY - 44 + i * 2), (CX - 50, CY - 44 + i * 2), (CX - 46 + i * 2, CY - 50), (CX - 46 + i * 2, CY + 50)][side]
        x1, y1 = [(rnd.uniform(1010, 1236), rnd.uniform(8, 612)), (rnd.uniform(596, 760), rnd.uniform(8, 612)),
                  (rnd.uniform(620, 1220), rnd.uniform(4, 90)), (rnd.uniform(620, 1220), rnd.uniform(530, 616))][side]
        path(x0, y0, x1, y1, False)
    for x0, y0, x1, y1 in ((-50, -22, 779, 200), (-50, -10, 782, 226), (50, -22, 990, 196), (50, -10, 1012, 200), (-50, 12, 760, 380), (-50, 24, 757, 402), (50, 12, 1000, 360), (50, 24, 998, 388), (-8, 50, 868, 438), (8, 50, 892, 438)):
        path(CX + x0, CY + y0, x1, y1, True)
    return "".join(out)


def board(i):
    """a panel on its circuit board: neutral, no maker's marks"""
    d = tgxs.resolve(i)
    p = resolve.board_properties(d)
    w, h = d["display"]["width"] * p["display.pitch_mm"] * MM, d["display"]["height"] * p["display.pitch_mm"] * MM
    x, y, turn = PLACE[i]
    pic = uri(os.path.join(ROOT, "docs", "preview", "clock_%s.png" % i), "image/png")
    wide = w > h
    bx, by = (17, 9) if wide else (9, 17)           # the circuit board stands out where the holes are
    holes = "".join('<i style="%s:4px;%s:4px"></i>' % (a, b) for a in ("left", "right") for b in ("top", "bottom"))
    return ('<div class="pcb%s" style="left:%.1fpx;top:%.1fpx;width:%.1fpx;height:%.1fpx;transform:rotate(%ddeg)">%s'
            '<div class="glass" style="left:%dpx;top:%dpx;width:%.1fpx;height:%.1fpx"><img src="%s"></div></div>'
            % (" yellow" if i.startswith("cyd") else "", x - w / 2 - bx, y - h / 2 - by, w + 2 * bx, h + 2 * by, turn, holes, bx - 5, by - 5, w + 10, h + 10, pic))


ICONS = [
    ('<rect x="4" y="9" width="24" height="15" rx="2"/><path d="M12 28h8M16 24v4"/><rect x="24" y="4" width="10" height="16" rx="1.5" fill="#05080f"/>', "Boards as data"),
    ('<path d="M4 12h30v12H4zM9 12v5M14 12v7M19 12v5M24 12v7M29 12v5"/>', "Judged in mm"),
    ('<path d="M19 4l14 7.5-14 7.5L5 11.5zM5 18l14 7.5L33 18"/>', "LVGL, C / C++"),
    ('<rect x="4" y="5" width="30" height="20" rx="2"/><path d="M13 30h12M16 11l7 4-7 4z"/>', "Preview on the PC")]


def page(fonts):
    face = "".join("@font-face{font-family:%s;font-weight:%d;src:url(%s)}" % (n, w, uri(os.path.join(fonts, "@fontsource", f, "files", "%s-latin-%d-normal.woff2" % (f, w)), "font/woff2"))
                   for n, f, w in (("M", "montserrat", 700), ("J", "jetbrains-mono", 400)))
    icons = "".join('<div><svg width="38" height="34" viewBox="0 0 38 34">%s</svg>%s</div>' % x for x in ICONS)
    return """<!DOCTYPE html><meta charset="utf-8"><style>%s
*{box-sizing:border-box;margin:0}
body{width:%dpx;height:%dpx;overflow:hidden;position:relative;color:#fff;font-family:J;
 background:radial-gradient(circle at 868px 292px,#0b2c5c 0,#071529 190px,#04080f 420px,#030509 760px)}
svg.t{position:absolute;inset:0}
.off{fill:none;stroke:#17508f;stroke-width:1.1;opacity:.62}.ring{fill:#04080f;stroke:#2577c9;stroke-width:1.3;opacity:.8}
.on{fill:none;stroke:#49b2ff;stroke-width:1.7}.glow{fill:none;stroke:#1e8bff;stroke-width:6;opacity:.42;filter:blur(3px)}
.dot{fill:#9bdcff;filter:drop-shadow(0 0 5px #38a5ff)}
h1{position:absolute;left:58px;top:126px;font:700 81px/1 M;letter-spacing:-2.5px}
h1 b{background:linear-gradient(90deg,#33b5ff,#1f62f5);-webkit-background-clip:text;color:transparent}
.rule{position:absolute;left:60px;top:228px;width:452px;height:2px;background:linear-gradient(90deg,#1f62f5,#33b5ff)}
.rule:after{content:"";position:absolute;right:-10px;top:-4px;width:10px;height:10px;border:2px solid #33b5ff;border-radius:50%%}
p{position:absolute;left:58px;top:250px;font-size:24px;line-height:36px;color:#c3cad6}p b{font-weight:400;color:#38a5ff}
.icons{position:absolute;left:44px;top:404px;display:flex}
.icons div{width:136px;text-align:center;font-size:12.2px;color:#dfe5ee;border-left:1px solid #33445c}.icons div:first-child{border:0}
.icons svg{display:block;margin:0 auto 13px;fill:none;stroke:#2f8dff;stroke-width:1.8;stroke-linejoin:round;stroke-linecap:round}
.c{position:absolute;left:58px;bottom:22px;font-size:10.5px;color:#7f8b9c}
.pcb{position:absolute;border-radius:9px;background:linear-gradient(145deg,#1b212b,#0a0d12 60%%);border:1px solid #333d4c;
 box-shadow:0 0 0 1px #000,0 16px 34px #000c,0 0 34px #1c7dff70}
.pcb.yellow{background:linear-gradient(145deg,#f3c63a,#b98a10 70%%);border-color:#ffe08a}
.pcb i{position:absolute;width:8px;height:8px;border-radius:50%%;background:#05070b;border:1.6px solid #9b8650}
.glass{position:absolute;background:#000;border-radius:4px;padding:5px;box-shadow:0 0 0 1px #2b3340,0 0 12px #000}
.glass img{width:100%%;height:100%%;display:block}
.glass:after{content:"";position:absolute;inset:0;border-radius:4px;background:linear-gradient(118deg,#ffffff1c 0,#ffffff08 28%%,transparent 28.5%%)}
.app{position:absolute;left:%dpx;top:%dpx;width:104px;height:104px;border-radius:14px;border:1.6px solid #4bb4ff;
 background:linear-gradient(145deg,#12355f,#071527);box-shadow:0 0 30px #2492ffb0,inset 0 0 18px #2a8cff55;text-align:center;padding-top:24px}
.app b{display:block;font:700 25px/1 M}.app span{display:block;margin-top:9px;font-size:10.4px;line-height:14px;color:#a9d6ff}
</style><svg class="t" width="%d" height="%d">%s</svg>
<h1>Target<b>-XS</b></h1><div class="rule"></div>
<p>One app. Five boards.<br><b>The same picture.</b></p>
<div class="icons">%s</div><div class="c">(C) 2027 Thomas Walloschke, secon trust consult</div>
<div class="app"><b>1 app</b><span>requires.yaml<br>main/</span></div>%s""" % (
        face, W, H, CX - 52, CY - 52, W, H, traces(), icons, "".join(board(i) for i in PLACE))


def main():
    chrome = next((c for c in map(shutil.which, ("chromium", "chromium-browser", "google-chrome", "chrome")) if c), None)
    npm = shutil.which("npm")
    if not chrome or not npm:
        sys.exit("mkhero: needs Chromium or Google Chrome, and npm")
    tmp = tempfile.mkdtemp()
    try:
        subprocess.check_call([npm, "install", "--silent", "--prefix", tmp, "@fontsource/montserrat@5", "@fontsource/jetbrains-mono@5"])
        f = os.path.join(tmp, "hero.html")
        with open(f, "w", encoding="utf-8") as o:
            o.write(page(os.path.join(tmp, "node_modules")))
        out = os.path.join(ROOT, "docs", "hero.png")
        subprocess.check_call([chrome, "--headless=new", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=2", "--window-size=%d,%d" % (W, H),
                               "--virtual-time-budget=2000", "--screenshot=" + out, "file://" + f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        shutil.rmtree(tmp)
    print("mkhero: docs/hero.png written (%d KB)" % (os.path.getsize(out) // 1024))


if __name__ == "__main__":
    main()
