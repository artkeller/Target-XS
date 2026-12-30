#!/usr/bin/env python3
# Target-XS - live preview: an app runs in the browser, on every board it fits, and answers the finger
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/live.py <app> [board ...] [--out <file.html>]        one page with everything in it: opens offline, can be put on a website

<app>: smoketest, or the folder of any other app. Default file: docs/live.html for the Smoketest, docs/live-<app>.html for the others here, <folder of the app>/live.html
for any other. For your own work on an app, tools/studio.py is made: the same page, and it builds again when you save.

The app's own sources are compiled to WebAssembly, unchanged, once for each board, with the same stand-in for the board as in the
preview (tools/preview/host.c). An app is an endless loop; where it waits, the page lets the browser go on (tools/live/run.js).
The compiler is fetched once into _local/kit (about 100 MB), LVGL is built once (a minute or two).
A browser that can pause WebAssembly shows it: Chrome or Edge from 137, Firefox from 153, Safari from 27.
"""
import base64
import gzip
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview  # noqa: E402
import resolve  # noqa: E402
import tgxs  # noqa: E402

ROOT = tgxs.ROOT


def _read(*path):
    with open(os.path.join(HERE, "live", *path), encoding="utf-8") as f:
        return f.read()


def describe(app, dev_id):
    """what the page says about a board; (info, None) or (None, reason)"""
    r = resolve.resolve_board(app, dev_id)
    if not r or not r["fits"]:
        return None, "; ".join(r["reasons"]) if r else "no design"
    d, p = tgxs.resolve(dev_id), r["properties"]
    texts = {}
    for x in r["proposal"]:
        if x["state"] == "open":
            texts.setdefault(x["element"], x["text"])
    return {"id": dev_id, "name": d["name"], "chip": d["chip"]["target"], "w": r["w"], "h": r["h"], "diag_in": p["display.diag_in"], "pitch_mm": round(p["display.pitch_mm"], 5),
            "left": left_out(app, r), "touch": d["touch"].get("sense", {}).get("kind", "none"), "verdict": r["verdict"], "approved": len(r["approved"]), "open": [texts.get(x, x) for x in r["open"]]}, None


def left_out(app, r):
    """the regions of the design this board does without, and the part of the board they wait for"""
    lay, m = r.get("layout") or {}, tgxs.load_app(app)
    if "names" not in lay:
        return []
    have, g = {o["name"] for o in lay["regions"]}, m["design"]
    when = {x["name"]: x.get("when", "") for s in ("landscape", "portrait") for x in g.get(s, [])}
    return [[n, when.get(n, "")] for n in lay["names"] if n not in have]


def build(app, dev_id):
    """the app for one board, as WebAssembly"""
    tmp = tempfile.mkdtemp()
    try:
        with open(preview.compile_app(app, dev_id, tmp, web=True), "rb") as f:
            return f.read()
    finally:
        shutil.rmtree(tmp, ignore_errors=preview.WIN)


def page(data=None):
    """the page: with everything in it, or without data for the studio"""
    html = _read("page.html").replace("/*RUN*/", _read("run.js"), 1)
    if data is None:
        return html
    return html.replace("/*DATA*/null", json.dumps(data, sort_keys=True).replace("</", "<\\/"), 1)


def main(argv):
    args, boards, out = argv[2:], [], None
    if len(argv) < 2 or argv[1].startswith("-"):
        print(__doc__)
        return 2
    app = argv[1]
    info = tgxs.app_info(app)
    while args:
        a = args.pop(0)
        if a == "--out" and args:
            out = os.path.abspath(args.pop(0))
        elif a.startswith("-"):
            print(__doc__)
            return 2
        else:
            boards.append(a)
    out = out or (os.path.join(ROOT, "docs", "live.html" if info["app"] == "smoketest" else "live-%s.html" % info["app"]) if info["home"] == ROOT else os.path.join(info["dir"], "live.html"))
    preview.kit()
    import cleaner
    cleaner.say(app, "live")
    have = []
    for b in boards or sorted(tgxs.raw_all()):
        d, why = describe(app, b)
        if d is None:
            print("live: %s skipped on %s: %s" % (info["app"], b, why))
            continue
        wasm = build(app, b)
        d.update(hash=hashlib.sha256(wasm).hexdigest()[:16], wasm=base64.b64encode(gzip.compress(wasm, 9, mtime=0)).decode())
        have.append(d)
        print("live: %s on %s, %d KB" % (info["app"], b, len(wasm) // 1024), flush=True)
    if not have:
        sys.exit("live: %s fits no board" % info["app"])
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page({"title": info["app"], "boards": have}))
    print("live: %s (%d KB, opens offline)" % (os.path.relpath(out, ROOT) if info["home"] == ROOT and out.startswith(ROOT) else out, os.path.getsize(out) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
