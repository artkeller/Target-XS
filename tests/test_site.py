#!/usr/bin/env python3
# Target-XS - the website: complete, of this version, every link leads somewhere, nothing private, and it works in the browser
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2027 Thomas Walloschke, secon trust consult
"""
    python tests/test_site.py [folder]     a site made with tools/mksite.py; without a folder it makes one

With a folder (so in the workflow) the files are checked; without, also the page in Chrome or Chromium, from a web server on this PC."""
import functools
import glob
import hashlib
import html.parser
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), HERE]
import mksite                                                       # noqa: E402
import tgxs                                                         # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


class Links(html.parser.HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.to, self.ids = [], set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.to += [a[k] for k in ("href", "src") if a.get(k)]
        if a.get("id"):
            self.ids.add(a["id"])


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def data(site):
    return json.loads(re.search(r"const DATA = (\{.*\});", read(site, "index.html")).group(1).replace("<\\/", "</"))


def files(site):
    pages = sorted(os.path.relpath(p, site).replace(os.sep, "/") for p in glob.glob(os.path.join(site, "**", "*.html"), recursive=True))
    ok(pages == sorted(["index.html"] + ["docs/" + p for p in ("boards.html", "datasheet.html", "datasheet.de.html", "live-clock.html", "live.html", "onboard.html", "settime.html")]), "it has its %d pages" % len(pages))
    ok(all(tgxs.VERSION in read(site, *p.split("/")) and "secon trust consult" in read(site, *p.split("/")) for p in pages), "each of this version, with copyright")
    d = data(site)
    bad, repo = [], []
    for p in pages:
        k = Links(re.sub(r"(?s)<script.*?</script>", "", read(site, *p.split("/"))))
        to = k.to + ([v for x in d["docs"].values() for v in x.values()] if p == "index.html" else [])
        for t in to:
            if t.startswith(mksite.HUB + "/blob/main/"):
                f = urllib.parse.urlparse(t).path.split("/blob/main/")[1]
                if not os.path.exists(os.path.join(ROOT, *f.split("/"))):
                    repo.append(p + " -> " + f)
            elif not re.match(r"https?:|data:|#", t):
                f = os.path.normpath(os.path.join(site, os.path.dirname(p), urllib.parse.urlparse(t).path))
                if not os.path.isfile(f):
                    bad.append(p + " -> " + t)
            elif t.startswith("#") and len(t) > 1 and t[1:] not in k.ids:
                bad.append(p + " -> " + t)
    ok(not bad, "every link within the site leads somewhere" + "".join("\n      " + b for b in bad))
    ok(not repo, "every link into the repository too" + "".join("\n      " + b for b in repo))
    lines = [s for _, ls in mksite.lines() for s, _ in ls]
    own = [s for f in ("requires.yaml", "main/main.c") for s in read(ROOT, "apps", "clock", *f.split("/")).splitlines() if s.strip() and not re.match(r"\s*(#(?!include)|//)", s)]
    shown = re.findall(r'<li data-i="\d+"[^>]*><pre>(.*?)</pre>', read(site, "index.html"))
    ok(lines == own and [html.unescape(re.sub(r"<[^>]*>", "", s)) for s in shown] == own and d["n"]["lines"] == len(own), "the %d lines it shows are the clock's files, none left out" % len(own))
    ok(d["n"]["boards"] == len(tgxs.raw_all()) == len(d["boards"]), "it has all %d boards" % len(d["boards"]))
    for l in ("en", "de", "ja"):
        gone = [k for k, v in d["text"].items() if set(re.findall(r"\{(\w+)\}", v[l])) - set(d["n"]) or not v[l] and k != "ja_note"]
        ok(not gone, "%s: every sentence is there, and every number in it is counted %s" % (l, gone or ""))
    ok(not re.search(r'src="https?:|@import|fetch\("http|<iframe|googletagmanager|cookie\s*=', read(site, "index.html")), "the first page loads nothing from elsewhere and counts nobody")
    private = [os.path.relpath(p, site) for p in glob.glob(os.path.join(site, "**", "*"), recursive=True) if os.path.isfile(p)
               and re.search(rb"/home/\w|/root/|[A-Z]:\\Users|(?<![0-9A-F:])(?:[0-9A-F]{2}:){5}[0-9A-F]{2}(?![0-9A-F:])", open(p, "rb").read(), re.I)]
    ok(not private, "no path of a PC and no address of a board in it %s" % (private or ""))
    fw = re.findall(r'"file":"\.\./(firmware/[\w.]+\.bin)","sha256":"(\w+)"', read(site, "docs", "onboard.html"))
    have = sorted("firmware/" + os.path.basename(p) for p in glob.glob(os.path.join(site, "firmware", "*.bin")))
    ok(fw and have == sorted(f for f, _ in fw) and all(hashlib.sha256(open(os.path.join(site, f), "rb").read()).hexdigest() == s for f, s in fw), "the %d images for the onboarding page, with the right SHA-256" % len(fw))
    size = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(site) for f in fs)
    ok(size < 60e6, "%.1f MB in all" % (size / 1e6))


def browser(site):
    import chrome
    if not chrome.find():
        return print("skip  no Chrome or Chromium: the page is not run")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.dirname(site)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/%s/" % (s.server_address[1], os.path.basename(site))      # in a folder, as on GitHub Pages
    n = len(tgxs.raw_all())
    for lang, w, h in (("de", 1400, 900), ("ja", 1400, 900), ("en", 390, 844)):
        c = chrome.Page(base + "?lang=" + lang, w, h)
        try:
            c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=w < 500)
            ok(c.wait("document.body.dataset.live === '%d'" % n, 30), "%s, %d wide: the clock runs on all %d boards" % (lang, w, n))
            ok(c.ask("document.documentElement.lang") == lang and c.ask("[...document.querySelectorAll('[data-t]')].every((e) => e.hidden || e.textContent.trim())"), "its words are there")
            ok(c.ask("document.documentElement.scrollWidth <= innerWidth"), "nothing stands out at the side")
            ok(c.ask("[...document.querySelectorAll('.glass canvas')].every((c) => { const r = c.parentNode.getBoundingClientRect(), k = c.getBoundingClientRect(); return r.width - k.width < 14 && Math.abs(k.width / k.height - c.width / c.height) < 0.02; })"), "every board has its shape")
            lit = {}
            for k in ("time", "landscape", "ui"):
                c.ask("document.querySelector('[data-k=%s]').click()" % k)
                time.sleep(0.4)
                lit[k] = c.ask("document.querySelectorAll('#echo .hl.on').length")
            across = c.ask("DATA.boards.filter((b) => b.w > b.h).length")
            ok(lit == {"time": n, "landscape": across, "ui": 0}, "a line shows its place on the boards it is meant for: %s" % lit)
            if w > 500:
                before = c.ask("DATA.boards[0].canvas.toDataURL()")
                ok(c.wait("DATA.boards[0].app.running"), "it goes on running")
                c.ask("document.querySelector('[data-l=en]').click()")
                ok(c.ask("document.title") == data(site)["text"]["title"]["en"] and bool(before), "the language changes without a reload")
                ok(c.ask("document.querySelector('a[href*=\"onboard.html\"]').getAttribute('href')") == "docs/onboard.html?lang=en#show", "and goes along to the other pages")
        finally:
            c.close()
    c = chrome.Page(base + "docs/onboard.html?lang=de#show", 1100, 900)
    try:
        ok(c.wait("document.documentElement.lang === 'de' && document.title.length > 12", 15), "the onboarding page opens in German, at the picture for your board")
        f = json.loads(c.ask("Promise.all(%s.map((a) => fetch(a).then((r) => r.status))).then((x) => JSON.stringify(x))" % json.dumps(re.findall(r'"file":"(\.\./firmware/[\w.]+\.bin)"', read(site, "docs", "onboard.html")))) or "[]")
        ok(f and all(x == 200 for x in f), "and finds its %d images beside it" % len(f))
    finally:
        c.close()
    s.shutdown()


def workflows():
    import yaml
    for p in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        w = yaml.safe_load(open(p, encoding="utf-8"))
        runs = [s["run"] for j in w["jobs"].values() for s in j["steps"] if "run" in s]
        gone = [f for r in runs for f in re.findall(r"(?:tools|tests)/\w+\.py", r) if not os.path.isfile(os.path.join(ROOT, f))]
        ok(runs and not gone and all("${{ github.event" not in r for r in runs), "%s can be read, and what it runs is there" % os.path.basename(p))


def main(argv):
    if len(argv) > 1:
        files(os.path.abspath(argv[1]))
    else:
        workflows()
        tmp = tempfile.mkdtemp()
        try:
            site = os.path.join(tmp, "Target-XS")
            mksite.make(site)
            files(site)
            browser(site)
            other = os.path.join(tmp, "mine")
            os.makedirs(other)
            open(os.path.join(other, "letter.txt"), "w").close()
            try:
                mksite.make(other)
                left = False
            except SystemExit:
                left = os.path.isfile(os.path.join(other, "letter.txt"))
            ok(left, "a folder that is not ours is left alone")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("FAIL: %d" % len(FAILS) if FAILS else "PASS")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
