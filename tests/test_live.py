#!/usr/bin/env python3
# Target-XS - the live preview: an app in the browser; and the studio that builds it again when a file is saved
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The page in docs/ needs nothing. Building needs the compiler in _local/kit (fetched by the first 'factory studio' or 'factory live');
running needs Chrome or Chromium. What is missing is skipped, and said.

    python tests/test_live.py                the tests
    python tests/test_live.py --picture      docs/studio.png anew: the Smoketest with one bar changed in the studio"""
import datetime
import copy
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


def the_page(name="live.html"):
    p = os.path.join(ROOT, "docs", name)
    if not os.path.isfile(p):
        return ok(False, "docs/%s is there" % name)
    t = open(p, encoding="utf-8").read()
    d = json.loads(re.search(r"const DATA = (\{.*\});", t).group(1).replace("<\\/", "</"))
    ok(tgxs.MAGIC in t and "Target-XS %s" % tgxs.VERSION in t and "secon trust consult" in t and "trademarks" in t, "docs/" + name + " is of this version, with copyright and trademarks")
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
        if name == "live-clock.html":
            time.sleep(1)
            seen = json.loads(c.ask("JSON.stringify([...boards.values()].map(b => { const d = b.canvas.getContext('2d').getImageData(0, 0, b.canvas.width, b.canvas.height).data, "
                                    "s = new Set(); let w = 0; for (let i = 0; i < d.length; i += 4) { s.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]); w += d[i] > 250 && d[i + 1] > 250 && d[i + 2] > 240; } return [s.size, w]; }))"))
            return ok(all(a > 1500 and w > 500 for a, w in seen) and c.ask("[...boards.values()].every(b => b.app.running && !b.ended && !b.finds.size)"),
                      "the clock shows its picture and its time on every board, no text is cut off: %s" % seen)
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


def post(url, body, key, origin=None, path="/save"):
    r = urllib.request.Request(url + path, json.dumps(body).encode(), {"X-Studio-Key": key, "Origin": origin or url, "Content-Type": "application/json"})
    try:
        with WEB.open(r, timeout=10) as a:
            return a.status, json.loads(a.read())
    except urllib.error.HTTPError as e:
        return e.code, {}


def files_of_the_app(s, url, app, wait):
    """the page shows where the app is and its files, and writes them - these, from this page only"""
    a, main = s.state["app"], os.path.join(app, "main", "app.cpp")
    names = [f["name"] for f in a["files"]]
    ok(a["dir"] == app and names[0] == "requires.yaml" and "main/app.cpp" in names and any(n.startswith("../core/") for n in names),
       "studio: says where the app is and which files it is made of, shared ones as well: %s" % ", ".join(names))
    ok(all(f["what"] for f in a["files"] if f["name"].startswith("main/")), "studio: and what each file in main/ is for")
    x = json.loads(get(url + "/file?name=main/app.cpp")[1])
    raw = open(main, "rb").read()
    ok(x["text"].encode() == raw.replace(b"\r\n", b"\n"), "studio: gives out a file of the app")
    ok([get(url + "/file?name=" + n)[0] for n in ("../../../etc/passwd", "/etc/passwd", "main/../../../x", "main", "")] == [404] * 5, "studio: and nothing else on the PC")
    change = {"name": "main/app.cpp", "text": x["text"] + "// one line more\n", "hash": x["hash"]}
    ok(post(url, change, "0" * 32)[0] == 403 and post(url, change, s.key, "http://evil.example")[0] == 403 and post(url, dict(change, name="../../new.c"), s.key)[0] == 404
       and open(main, "rb").read() == raw and not os.path.exists(os.path.join(app, "..", "..", "new.c")), "studio: saves nothing without its key, from another site, or outside the app")
    ok(post(url, dict(change, hash="0" * 16), s.key)[0] == 409 and open(main, "rb").read() == raw, "studio: a file changed elsewhere meanwhile is not overwritten")
    ok(post(url, change, s.key)[0] == 200 and open(main, "rb").read() == raw + b"// one line more\n", "studio: saves what was changed on the page")
    ok(wait(lambda x: not x["building"] and any(f["name"] == "main/app.cpp" and f["changed"] for f in x["app"]["files"]), 60), "studio: marks the file as changed")
    with open(main, "wb") as f:
        f.write(raw.replace(b"\n", b"\r\n"))
    y = json.loads(get(url + "/file?name=main/app.cpp")[1])
    ok("\r" not in y["text"] and post(url, dict(change, hash=y["hash"]), s.key)[0] == 200 and open(main, "rb").read() == (raw + b"// one line more\n").replace(b"\n", b"\r\n"),
       "studio: a file with Windows line ends keeps them")
    if chrome.find():
        c = chrome.Page(url + "/", 1500, 1000)
        try:
            ok(c.wait("document.querySelectorAll('#files button').length === %d" % len(names)), "studio: the page lists the files")
            c.ask("[...document.querySelectorAll('#files button')].find(b => b.textContent.startsWith('main/app.cpp')).click()")
            ok(c.wait("!$('edit').hidden && $('text').value.includes('one line more')"), "studio: a click opens one")
            c.ask("$('text').value = $('text').value + 'int broken( {\\n'; $('text').oninput(); $('save').click()")
            ok(wait(lambda x: x["error"], 60) and c.wait("Boolean($('error').querySelector('a'))") and c.ask("$('error').getBoundingClientRect().top < innerHeight"), "studio: an error stands beside the text, with a way to its line")
            c.ask("$('error').querySelector('a').click()")
            ok(c.wait("$('text').selectionStart > 0 && $('text').value.slice($('text').selectionStart).split('\\n').length < 4"), "studio: and leads there")
            c.ask("$('undo').click()")
            ok(wait(lambda x: not x["error"] and not x["building"], 60) and open(main, "rb").read() == raw, "studio: back to the start, byte for byte")
        finally:
            c.close()
    with open(main, "wb") as f:
        f.write(raw)
    wait(lambda x: not x["building"] and not x["error"], 60)


def picture():
    """docs/studio.png: a copy of the Smoketest, the red bar made orange, all boards on page 2"""
    top = os.path.join(tempfile.gettempdir(), "my-app")
    shutil.rmtree(top, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "apps", "smoketest"), top, ignore=shutil.ignore_patterns("out", "firmware"))
    y = os.path.join(top, "requires.yaml")
    t = open(y, encoding="utf-8").read()
    open(y, "w", encoding="utf-8").write(t.replace("\nname:", "\nversion: %s\nname:" % tgxs.VERSION, 1))
    preview.kit()
    s, stop = studio.Studio(top, []), threading.Event()
    server = studio.serve(s, 0)
    for f, a in ((server.serve_forever, ()), (s.watch, (stop,))):
        threading.Thread(target=f, args=a, daemon=True).start()
    while s.state["building"] or not s.state["boards"]:
        time.sleep(0.1)
    c = chrome.Page("http://127.0.0.1:%d/" % server.server_address[1], 1800, 1130)
    try:
        c.wait("boards.size === 4")
        c.ask("lang = 'en'; $('scale').value = 4; words(); size(); open('main/page_smooth.c')")
        c.wait("$('text').value.includes('0xFF0000')")
        old = s.state["boards"][0]["hash"]
        c.ask("""$('text').value = $('text').value.replace('{0xFF0000, "R"}', '{0xFF8000, "O"}'); $('text').oninput(); $('save').click()""")
        while s.state["building"] or s.state["boards"][0]["hash"] == old:
            time.sleep(0.1)
        time.sleep(3)
        c.ask("for (const b of boards.values()) { b.app.finger(b.info.w / 2, 12, true); setTimeout(() => b.app.finger(b.info.w / 2, 12, false), 200); }")
        time.sleep(2)
        c.ask("const x = $('text').value, i = x.indexOf('static void bars'); open('main/page_smooth.c', x.slice(0, i).split('\\n').length + 2);  $('boards').scrollTop = 0")
        time.sleep(1)
        with open(os.path.join(ROOT, "docs", "studio.png"), "wb") as f:
            f.write(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
        print("docs/studio.png written")
    finally:
        c.close()
        stop.set()
        server.shutdown()
        shutil.rmtree(top, ignore_errors=True)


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
        files_of_the_app(s, url, app, wait)
        main, first = os.path.join(app, "main", "app.cpp"), s.state["boards"][0]["hash"]
        good = open(main, encoding="utf-8").read()
        open(main, "w", encoding="utf-8").write(good + "\nint broken( {\n")
        ok(wait(lambda x: x["error"], 60) and "app.cpp" in s.state["error"] and s.state["boards"][0]["hash"] == first, "studio: an error is shown with its line, the last good app stays")
        open(main, "w", encoding="utf-8").write(good.replace('"sent %d"', '"gone %d"'))
        ok(wait(lambda x: not x["error"] and not x["building"] and x["boards"][0]["hash"] != first, 60), "studio: repaired and saved, the new one is there (%s s)" % s.state["took"])
        y = os.path.join(app, "requires.yaml")
        keep = open(y, encoding="utf-8").read()
        name = re.search(r"\{name: (?!copyright)(\w+)", keep).group(1)
        first = s.state["boards"][0]["hash"]
        open(y, "w", encoding="utf-8").write(re.sub(r"(?m)^.*\{name: %s,.*\n" % name, "", keep))
        ok(wait(lambda x: not x["building"] and x["notes"] and x["boards"][0]["hash"] != first, 60) and not s.state["error"], "studio: a region taken out of requires.yaml: built all the same, and said")
        if chrome.find():
            c = chrome.Page(url + "/")
            try:
                ok(c.wait("!document.getElementById('notes').hidden"), "studio: the note is on the page")
                c.ask("open('requires.yaml')")
                c.wait("file.name === 'requires.yaml'")
                lies = "(() => { const a = document.getElementById('text'), b = document.getElementById('paint'), r = b.getBoundingClientRect(), q = a.getBoundingClientRect(); return b.textContent === a.value && Math.abs(r.left - q.left + a.scrollLeft) < 1 && Math.abs(r.top - q.top + a.scrollTop) < 1 && getComputedStyle(a).font === getComputedStyle(b).font; })()"
                has = "(k, x) => [...document.querySelectorAll('#paint .' + k)].some((e) => e.textContent === x)"
                ok(c.ask(lies) and c.ask("(%s)('f', 'design')" % has) and c.ask("(%s)('n', '240')" % has), "studio: requires.yaml in colours: keys, numbers; the same text at the same place")
                c.ask("open('main/app.cpp')")
                c.wait("file.name === 'main/app.cpp'")
                c.ask("document.getElementById('text').scrollTop = 300")
                time.sleep(0.4)
                ok(c.ask(lies) and c.ask("(%s)('k', 'static')" % has) and c.ask("document.querySelectorAll('#paint .c').length > 1") and c.ask("document.getElementById('text').scrollTop > 0"), "studio: the code in colours, also when scrolled")
                c.ask("file.name = 'a.c', document.getElementById('text').value = 'int x = 1; /* open <b>\\n\"unfinished', numbers()")
                ok(c.ask(lies) and not c.ask("document.querySelector('#paint b')"), "studio: half-written code keeps its text")
                c.ask("file.name = null, document.getElementById('text').value = '', numbers()")
                c.ask("lang = 'de', words()")
                ok("kein Feld " + name in c.ask("document.getElementById('notes').textContent"), "studio: in German as well")
                c.ask("document.querySelector('#notes a').click()")
                ok(c.wait("file.name && document.getElementById('text').selectionStart > 0") and "APP_R_" in c.ask("document.getElementById('text').value.slice(document.getElementById('text').selectionStart, document.getElementById('text').selectionEnd)"),
                   "studio: and leads to the line of the code")
                open(y, "w", encoding="utf-8").write(keep.replace("portrait:", "portrait:\n    - {name: nn, x: 50, w: 70, h: 5}", 1))
                ok(c.wait("document.getElementById('error').textContent.includes('ragt über den Bildschirm hinaus')", 60), "studio: a mistake in requires.yaml in German")
            finally:
                c.close()
        open(y, "w", encoding="utf-8").write(keep)
        ok(wait(lambda x: not x["error"] and not x["building"] and not x["notes"], 60), "studio: put back, nothing to say")
        open(y, "w", encoding="utf-8").write("app: [")
        ok(wait(lambda x: x["error"], 60), "studio: a manifest that cannot be read is said, and the studio goes on")
        open(y, "w", encoding="utf-8").write(keep)
        ok(wait(lambda x: not x["error"] and not x["building"], 60), "studio: and works again after it")
    finally:
        stop.set()
        server.shutdown()
        shutil.rmtree(t, ignore_errors=True)


def the_first_page():
    """without a name: all apps, a folder to pick, a new app; and many boards"""
    if not os.path.isfile(os.path.join(preview.KIT, "ready.txt")):
        return
    t = os.path.realpath(tempfile.mkdtemp())
    keep, studio.APPS = (studio.APPS, tgxs.raw_all), os.path.join(t, "apps.json")
    s, stop = studio.Studio(None, []), threading.Event()
    server = studio.serve(s, 0)
    url = "http://127.0.0.1:%d" % server.server_address[1]
    for f, a in ((server.serve_forever, ()), (s.watch, (stop,))):
        threading.Thread(target=f, args=a, daemon=True).start()

    def wait(what, secs=300):
        end = time.time() + secs
        while time.time() < end and not what(s.state):
            time.sleep(0.1)
        return what(s.state)

    def ask(path, **x):
        return post(url, x, s.key, path=path)
    try:
        ok([a["app"] for a in s.state["apps"] if a["where"] == "own"] == tgxs.app_names(), "studio without a name: the first page has the apps of Target-XS")
        ok(get(url + "/file?name=requires.yaml")[0] == 404 and post(url, {"dir": t}, "0" * 32, path="/dirs")[0] == 403, "studio: no app open, no files; folders only for its own page")
        os.makedirs(os.path.join(t, "work", ".hidden"))
        open(os.path.join(t, "work", "secret.txt"), "w").close()
        x = ask("/dirs", dir=t)[1]
        ok(x["dirs"] == [{"name": "work", "path": os.path.join(t, "work"), "app": False}] and ask("/dirs", dir=os.path.join(t, "work"))[1]["dirs"] == [] and ask("/dirs", dir=os.path.join(t, "none"))[0] == 500, "studio: shows folders to pick from, no files, nothing hidden")
        ok(ask("/add", dir=os.path.join(t, "work"))[0] == 404 and ask("/open", dir=t)[0] == 404, "studio: a folder without an app is not taken")
        new = dict(dir=os.path.join(t, "work"), app="my_watch", title="My watch", holder="Test Person")
        ok([ask("/new", **dict(new, **x))[0] for x in ({"app": "../x"}, {"app": "X"}, {"title": 'a"b'}, {"holder": " "}, {"dir": os.path.join(t, "none")})] == [409] * 5
           and not os.path.exists(os.path.join(t, "x")) and sorted(os.listdir(os.path.join(t, "work"))) == [".hidden", "secret.txt"], "studio: a wrong name makes no folder")
        a, x = ask("/new", **new)
        top = os.path.join(t, "work", "my_watch")
        ok(a == 200 and x["dir"] == top and ask("/new", **new)[0] == 409, "studio: begins a new app, and never over one that is there")
        text = "".join(open(os.path.join(d, f), encoding="utf-8").read() for d, _, fs in os.walk(top) for f in fs)
        ok("{{" not in text and "(C) %d Test Person" % datetime.date.today().year in text and "Walloschke" not in text, "studio: it carries the name of the one who made it")
        ok(any(y["dir"] == top and y["where"] == "added" and not y["error"] for y in studio.find_apps()), "studio: and is on the list from now on")
        ok(ask("/open", dir=top)[0] == 200 and wait(lambda x: x["app"] and not x["building"] and x["boards"] and all(b["hash"] for b in x["boards"])) and not s.state["error"] and not s.state["notes"] and all(b["verdict"] == "ok" and b["hash"] for b in s.state["boards"]),
           "studio: it runs on every board, without a word of complaint")
        with open(os.path.join(top, "p.png"), "wb") as f:
            f.write(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="))
        ok(get(url + "/picture?name=p.png")[0] == 200 and [get(url + "/picture?name=" + n)[0] for n in ("../../secret.txt", "requires.yaml", "../../../x.png")] == [404] * 3, "studio: gives out pictures of the app, nothing else")
        open(os.path.join(top, "NOTES.md"), "w", encoding="utf-8").write(NOTES)
        if chrome.find():
            c = chrome.Page(url + "/", 1500, 1000)
            try:
                c.wait("state && state.app && state.app.files.some((f) => f.name === 'NOTES.md')", 30)
                c.ask("open('NOTES.md')")
                ok(c.wait("!$('view').hidden && Boolean($('view').querySelector('h1'))") and c.ask("document.querySelector('.code').hidden"), "studio: a .md is shown as it is meant to be read")
                v = "$('view').%s"
                ok(c.ask(v % "querySelectorAll('td').length") == 2 and c.ask(v % "querySelector('td code').textContent") == "a|b" and c.ask(v % "querySelectorAll('ul ul li').length") == 1 and c.ask(v % "querySelector('pre').textContent") == "x < y  **not bold**"
                   and c.ask(v % "querySelector('strong').textContent") == "bold" and c.ask(v % "querySelector('blockquote').textContent.trim()") == "said" and c.ask(v % "querySelector('ol').start") == 3, "studio: table, lists in lists, code, bold, a quotation")
                ok(c.wait(v % "querySelector('img').naturalWidth === 1") and c.ask(v % "querySelectorAll('img').length") == 1, "studio: a picture of the app is shown, one from the internet is not fetched")
                ok(not c.ask(v % "querySelector('script, b, iframe')") and not c.ask("window.evil") and "javascript" not in c.ask("[...$('view').querySelectorAll('a')].map((a) => a.getAttribute('href')).join()"), "studio: nothing in it runs")
                c.ask("[...$('view').querySelectorAll('a')].find((a) => a.textContent === 'code').click()")
                ok(c.wait("file.name === 'main/main.c' && $('view').hidden && !document.querySelector('.code').hidden"), "studio: a link to a file of the app opens it")
                c.ask("open('NOTES.md')")
                c.wait("file.name === 'NOTES.md'")
                c.ask("$('asText').click()")
                ok(c.ask("$('view').hidden && $('text').value.startsWith('# Notes')"), "studio: and its text can be edited")
                c.ask("$('back').click()")
                ok(c.wait("!$('home').hidden && document.querySelectorAll('#apps button').length >= 2") and c.ask("boards.size") == 0, "studio: back to all apps")
                c.ask("doc('docs/target-xs-model.md')")
                ok(c.wait("document.querySelectorAll('#read h2').length === 16") and c.ask("document.querySelectorAll('#read table').length") > 5, "studio: the model can be read there")
                c.ask("$('back').click()")

                def raw(root=tgxs.ROOT):                 # what it will be like with many boards
                    o = keep[1](root)
                    for i in range(20):
                        b = copy.deepcopy(o[("ws43b", "ws28b", "fnk0114b", "fnk0114s")[i % 4]])
                        b.update(id="many%02d" % i, name="%s, no. %d" % (b["name"], i))
                        o[b["id"]] = b
                    return o
                tgxs.raw_all = raw
                ask("/open", dir=os.path.join(tgxs.ROOT, "apps", "smoketest"))
                ok(wait(lambda x: x["app"] and not x["building"] and len(x["boards"]) == 25) and len(s.state["shown"]) == 4 and c.wait("boards.size === 4"), "studio: of 25 boards four are shown, not alike")
                ok(len({(b["w"], b["h"]) for b in s.state["boards"] if b["id"] in s.state["shown"]}) == 4, "studio: each of another resolution")
                c.ask("$('which').click()")
                ok(c.ask("document.querySelectorAll('#list input').length") == 25 and c.ask("$('which').getBoundingClientRect().height") < 60, "studio: the others are in a list, the head of the page stays as it is")
                c.ask("$('find').value = 'many07', $('find').oninput()")
                ok(c.ask("document.querySelectorAll('#list input').length") == 1, "studio: the list can be searched")
                c.ask("document.querySelector('#list input').click()")
                ok(c.wait("boards.size === 5 && boards.has('many07')", 60), "studio: one more is picked, and it runs")
                c.ask("document.querySelector('[data-x=find]').click()")
                ok(c.ask("$('find').value === '' && document.querySelectorAll('#list input').length === 25"), "studio: the cross empties the field")
                ok(wait(lambda x: not x["building"] and x["rest"] == 0 and all(b["hash"] for b in x["boards"]), 200), "studio: the boards nobody looks at are built after the others")
            finally:
                c.close()
    finally:
        studio.APPS, tgxs.raw_all = keep
        stop.set()
        server.shutdown()
        shutil.rmtree(t, ignore_errors=True)


NOTES = """# Notes
<!-- a remark -->
Some **bold** text and a way to the [code](main/main.c), one [out](https://example.org) and a [trap](javascript:evil=1).
<script>window.evil = 1</script> <b onclick="evil=1">x</b>

| a | b |
|---|:-:|
| `a\\|b` | 2 |

- one
  - inside
- two

3. third

> said

```c
x < y  **not bold**
```

![dot](p.png) ![far](https://example.org/x.png)
"""


def main():
    if "--picture" in sys.argv:
        picture()
        return 0
    the_page()
    the_page("live-clock.html")
    the_studio()
    the_first_page()
    print("test_live: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
