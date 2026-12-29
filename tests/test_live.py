#!/usr/bin/env python3
# Target-XS - the live preview: an app in the browser; and the studio that builds it again when a file is saved
# Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The page in docs/ needs nothing. Building needs the compiler in _local/kit (fetched by the first 'factory studio' or 'factory live');
running needs Chrome or Chromium. What is missing is skipped, and said."""
import base64
import gzip
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), HERE]
import chrome                                                       # noqa: E402
import live                                                         # noqa: E402
import preview                                                      # noqa: E402
import studio                                                       # noqa: E402
import tgxs                                                         # noqa: E402

FAILS = []
WEB = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def get(url, host=None):
    q = urllib.request.Request(url, headers={"Host": host} if host else {})
    try:
        with WEB.open(q, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def the_page():
    p = os.path.join(ROOT, "docs", "live.html")
    if not os.path.isfile(p):
        return ok(False, "docs/live.html is there")
    t = open(p, encoding="utf-8").read()
    d = json.loads(re.search(r"const DATA = (\{.*\});", t).group(1).replace("<\\/", "</"))
    ok(tgxs.MAGIC in t and "Target-XS %s" % tgxs.VERSION in t and "secon trust consult" in t and "trademarks" in t, "docs/live.html is of this version, with copyright and trademarks")
    ok([b["id"] for b in d["boards"]] == sorted(tgxs.raw_all()), "it has all %d boards" % len(d["boards"]))
    ok(not re.search(r'(?:src|href)="https?://|fetch\("http|import\(', t), "it loads nothing from the internet")
    for b in d["boards"]:
        w = gzip.decompress(base64.b64decode(b["wasm"]))
        ok(w[:4] == b"\0asm" and hashlib.sha256(w).hexdigest()[:16] == b["hash"] and not re.search(rb"/home/|/root/|[A-Z]:\\", w) and all(x.encode() in w for x in ("tgxs_finger", "tgxs_picture", b["id"])),
           "%s: a program of its own (%d KB), without a path of the PC" % (b["id"], len(w) // 1024))
    if not chrome.find():
        return print("skip  no Chrome or Chromium: the page is not run")
    c = chrome.Page("file://" + p)
    try:
        n = len(d["boards"])
        ok(c.wait("[...document.querySelectorAll('figcaption')].filter(x => / 100 %%/.test(x.textContent)).length === %d" % n), "in the browser all %d boards start and run their backlight up to 100 %%" % n)
        # the top of the screen changes the page; then a finger on the bars: the app says where it was, in its own pixels
        at = json.loads(c.ask("scrollTo(0, 0); JSON.stringify([...document.querySelectorAll('canvas')].map(x => { const r = x.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }))"))
        first = c.ask("[...boards.values()].map(b => b.canvas.toDataURL().length).join()")
        for x, y, w, h in at:
            c.tap(x + w * .5, y + h * .05)
        time.sleep(1)
        ok(all(a != b for a, b in zip(first.split(","), c.ask("[...boards.values()].map(b => b.canvas.toDataURL().length).join()").split(","))), "a tap on the top shows the other page on every board")
        for x, y, w, h in at:
            c.tap(x + w * .6, y + h * .45)
        time.sleep(0.5)
        log = c.ask("document.getElementById('log').textContent")
        ok(all(any(abs(int(m[0]) - .6 * b["w"]) < 9 and abs(int(m[1]) - .45 * b["h"]) < 9 for m in re.findall(b["id"] + r"  touch x (\d+) y (\d+)", log)) for b in d["boards"]), "a finger on the screen arrives in each app at the board's own pixels")
        ok(c.ask("[...boards.values()].every(b => b.app.running && !b.ended && !b.finds.size)"), "all go on, and no text is cut off")
        c.ask("document.getElementById('lang').click()")
        ok(c.ask("document.documentElement.lang") in ("de", "en") and c.ask("document.getElementById('again').click(); true") and c.wait("[...boards.values()].every(b => b.app.running)"), "the other language, and a restart")
    finally:
        c.close()


def the_studio():
    if not os.path.isfile(os.path.join(preview.KIT, "ready.txt")):
        return print("skip  no compiler in _local/kit: the studio is not tried ('factory studio smoketest' fetches it)")
    t = tempfile.mkdtemp()
    app = os.path.join(t, "cpp_app", "app")
    shutil.copytree(os.path.join(HERE, "cpp_app"), os.path.join(t, "cpp_app"), ignore=shutil.ignore_patterns("out", "firmware", "preview", "live.html"))
    preview.kit()
    s, stop = studio.Studio(app, ["ws28b"]), threading.Event()
    server = studio.serve(s, 0)
    port = server.server_address[1]
    url = "http://127.0.0.1:%d" % port
    for f, a in ((server.serve_forever, ()), (s.watch, (stop,))):
        threading.Thread(target=f, args=a, daemon=True).start()

    def wait(what, secs=300):
        end = time.time() + secs
        while time.time() < end and not what(s.state):
            time.sleep(0.1)
        return what(s.state)
    try:
        ok(wait(lambda x: x["boards"] and not x["building"]), "studio: an app in C++ with a worker is built")
        ok(server.server_address[0] == "127.0.0.1", "studio: only this PC reaches it")
        ok(get(url + "/", "evil.example")[0] == 403 and get(url + "/")[0] == 200, "studio: another name for the same address is refused")
        ok(get(url + "/app/ws28b.wasm")[1][:4] == b"\0asm" and get(url + "/app/../../../etc/passwd")[0] == 404 and get(url + "/app/none.wasm")[0] == 404, "studio: gives out its programs and nothing else")
        if chrome.find():
            c = chrome.Page(url + "/")
            try:
                ok(c.wait("Math.max(0, ...[...document.getElementById('log').textContent.matchAll(/count (\\d+)/g)].map(m => +m[1])) > 1500") and c.ask("[...boards.values()].every(b => b.app.running)"),
                   "studio: app and worker take turns in the browser, a count every millisecond")
            finally:
                c.close()
        main, first = os.path.join(app, "main", "app.cpp"), s.state["boards"][0]["hash"]
        good = open(main, encoding="utf-8").read()
        open(main, "w", encoding="utf-8").write(good + "\nint broken( {\n")
        ok(wait(lambda x: x["error"], 60) and "app.cpp" in s.state["error"] and s.state["boards"][0]["hash"] == first, "studio: an error is shown with its line, the last good app stays")
        open(main, "w", encoding="utf-8").write(good.replace('"sent %d"', '"gone %d"'))
        ok(wait(lambda x: not x["error"] and not x["building"] and x["boards"][0]["hash"] != first, 60), "studio: repaired and saved, the new one is there (%s s)" % s.state["took"])
        y = os.path.join(app, "requires.yaml")
        keep = open(y, encoding="utf-8").read()
        open(y, "w", encoding="utf-8").write("app: [")
        ok(wait(lambda x: x["error"], 60), "studio: a manifest that cannot be read is said, and the studio goes on")
        open(y, "w", encoding="utf-8").write(keep)
        ok(wait(lambda x: not x["error"] and not x["building"], 60), "studio: and works again after it")
    finally:
        stop.set()
        server.shutdown()
        shutil.rmtree(t, ignore_errors=True)


def main():
    the_page()
    the_studio()
    print("test_live: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
