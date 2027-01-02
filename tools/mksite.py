#!/usr/bin/env python3
# Target-XS - makes the website: the first page with the running clock, and the pages that work in the browser
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2027 Thomas Walloschke, secon trust consult
"""
    python tools/mksite.py [-o build/site]      collects the site; .github/workflows/pages.yml does the same and puts it online
    python tools/mksite.py --serve [port]       ... and shows it on this PC; Ctrl+C ends it

Nothing is compiled: the clock is taken out of docs/live-clock.html, the images out of firmware/, each checked against its SHA-256.
The first page is web/index.html with the sentences of web/texts.yaml; the lines it shows are the clock's own files, read here."""
import base64
import glob
import hashlib
import html
import json
import os
import re
import shutil
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import onboard  # noqa: E402
import resolve  # noqa: E402
import tgxs  # noqa: E402

ROOT = tgxs.ROOT
HUB = "https://github.com/artkeller/Target-XS"
LANGS = ("en", "de", "ja")
# which sentence of web/texts.yaml belongs to a line of the clock: the word it begins with
KEYS = {"app": "name", "name": "name", "copyright": "name", "ui": "ui", "requires": "requires", "optional": "optional", "demo": "demo", "idle": "idle", "dim": "idle", "wake": "idle",
        "design": "design", "kind": "design", "min_px": "design", "background": "back", "portrait": "design", "landscape": "landscape", "ergonomics": "ergo"}


def _read(*p, mode="r"):
    with open(os.path.join(ROOT, *p), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def lines():
    """the clock in full, without comments and empty lines: [(file, [(line, key)])]"""
    design, code = [], []
    for s in _read("apps", "clock", "requires.yaml").splitlines():
        if s.strip() and not s.lstrip().startswith("#"):
            m = re.match(r"\s*- \{name: (\w+)|\s*(\w+):", s)
            k = m.group(1) or KEYS[m.group(2)]
            design.append((s, k))
    for s in _read("apps", "clock", "main", "main.c").splitlines():
        if s.strip() and not s.startswith("//"):
            code.append((s, "c"))
    return [("apps/clock/requires.yaml", design), ("apps/clock/main/main.c", code)]


def _color(s):
    """a line of code with its colours: text in quotes, the name before a colon, numbers"""
    out, at = "", 0
    for m in re.finditer(r'"[^"]*"|\b[A-Za-z_]\w*(?=:)|\b\d+\b|#include', s):
        cls = "s" if m.group(0)[0] == '"' else "n" if m.group(0)[0].isdigit() else "k"
        out += html.escape(s[at:m.start()]) + '<span class="%s">%s</span>' % (cls, html.escape(m.group(0)))
        at = m.end()
    return out + html.escape(s[at:])


def code():
    out, n = "", 0
    for name, ls in lines():
        out += "<h3>%s</h3><ol>" % name
        for s, k in ls:
            n += 1
            out += '<li data-i="%d" data-k="%s" tabindex="0"><pre>%s</pre></li>' % (n, k, _color(s))
        out += "</ol>"
    return out


def live():
    """the boards with the clock as it runs in docs/live-clock.html"""
    d = json.loads(re.search(r"const DATA = (\{.*\});", _read("docs", "live-clock.html")).group(1).replace("<\\/", "</"))
    out = []
    for b in d["boards"]:
        r = resolve.resolve_board("clock", b["id"])
        x = {"id": b["id"], "name": b["name"], "w": b["w"], "h": b["h"], "mm": [round(b["w"] * b["pitch_mm"], 2), round(b["h"] * b["pitch_mm"], 2)]}
        whole = [0, 0, 100, 100]
        x["regions"] = {o["name"]: [round(100 * o[k] / n, 2) for k, n in (("x", b["w"]), ("y", b["h"]), ("w", b["w"]), ("h", b["h"]))] for o in r["layout"]["regions"]}
        x["regions"].update(demo=x["regions"]["weather"], back=whole, c=whole)
        if b["w"] > b["h"]:
            x["regions"]["landscape"] = whole
        out.append((x, base64.b64decode(b["wasm"])))
    return sorted(out, key=lambda b: (b[0]["w"] > b[0]["h"], b[0]["mm"][0]))


def _inline(s):
    s = re.sub(r"`([^`]*)`", lambda m: "\0%s\1" % m.group(1).replace("[", "\2").replace("*", "\3"), s)
    br = s.replace("<br>", "\4")
    s = html.escape(br, quote=False).replace("\4", "<br>")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*", r"<i>\1</i>", s)

    def link(m):
        to = m.group(2)
        if not re.match(r"https?://|#", to):
            path, _, at = to.partition("#")
            path = os.path.normpath(os.path.join("docs", path)).replace(os.sep, "/")
            mine = PAGES.get(path)
            to = (mine[0] if mine else "%s/blob/main/%s" % (HUB, path)) + ("#" + at if at else "")
        return '<a href="%s">%s</a>' % (html.escape(to), m.group(1))
    s = re.sub(r"\[([^\]]*)\]\(([^)\s]*)\)", link, s)
    return s.replace("\0", "<code>").replace("\1", "</code>").replace("\2", "[").replace("\3", "*")


def markdown(text):
    """the little Markdown our own generated documents use: headings, tables, lists, paragraphs, code"""
    out, para, rows, pre = [], [], [], None

    def flush():
        if para:
            if re.match(r"[-*] ", para[0]):
                items = re.split(r"\n(?=[-*] )", "\n".join(para))
                out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % _inline(i[2:].replace("\n", " ")) for i in items))
            else:
                out.append("<p>%s</p>" % _inline(" ".join(para)))
            para.clear()
        if rows:
            cells = [[_inline(c.strip()) for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows if not re.fullmatch(r"[|\s:-]+", r)]
            t = "<thead><tr>%s</tr></thead>" % "".join("<th>%s</th>" % c for c in cells[0])
            for r in cells[1:]:
                group = len(r) > 1 and r[0].startswith("<b>") and not any(r[1:])
                t += '<tr class="group"><th colspan="%d">%s</th></tr>' % (len(r), r[0]) if group else "<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r)
            out.append('<div class="table"><table>%s</table></div>' % t)
            rows.clear()
    for s in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        if s.startswith("```"):
            if pre is None:
                flush()
                pre = []
            else:
                out.append("<pre>%s</pre>" % html.escape("\n".join(pre)))
                pre = None
        elif pre is not None:
            pre.append(s)
        elif re.match(r"#{1,4} ", s):
            flush()
            n = s.index(" ")
            out.append("<h%d>%s</h%d>" % (n, _inline(s[n + 1:]), n))
        elif s.startswith("|"):
            if para:
                flush()
            rows.append(s)
        elif not s.strip():
            flush()
        else:
            if rows:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


PAGES = {"docs/DATASHEET.md": ("datasheet.html", "en"), "docs/DATASHEET.de.md": ("datasheet.de.html", "de"), "docs/BOARDS.md": ("boards.html", "en")}
DOCS = {"DATASHEET": {"en": "docs/datasheet.html", "de": "docs/datasheet.de.html"}, "BOARDS": {"en": "docs/boards.html"},
        "TESTPLAN": {"en": HUB + "/blob/main/docs/TESTPLAN.md", "de": HUB + "/blob/main/docs/TESTPLAN.de.md"},
        "LIMITS": {"en": HUB + "/blob/main/LIMITATIONS.md", "de": HUB + "/blob/main/LIMITATIONS.de.md"},
        "AI": {"en": HUB + "/blob/main/AI-DECLARATION.md", "de": HUB + "/blob/main/AI-DECLARATION.de.md"}, "README": {"en": HUB + "#your-own-app-by-hand-or-with-an-ai", "de": HUB + "/blob/main/README.de.md"}}


def document(src, name, lang, icon, mark):
    style = re.search(r"<style>(.*?)</style>", _read("web", "index.html"), re.S).group(1)
    body = markdown(_read(src))
    title = re.sub(r"<[^>]*>", "", re.search(r"<h1>(.*?)</h1>", body).group(1))
    if "secon trust consult" not in body:
        body += "\n<p>(C) 2027 Thomas Walloschke, secon trust consult</p>"
    return """<!DOCTYPE html>
<!-- Version: %s | Magic: %s | ID: P=TGXS O=SECON-TC U=<login at runtime> -->
<!-- (C) 2027 Thomas Walloschke, secon trust consult; made by tools/mksite.py from %s, not edited by hand -->
<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="tgxs-version" content="%s"><title>%s</title>
%s<style>%s  main { padding-bottom:60px; } h1 { font-size:clamp(28px,4vw,42px) !important; margin:44px 0 18px; } main h2 { font-size:26px; margin:40px 0 10px; }
  .table { overflow-x:auto; margin:18px 0; border:1px solid var(--line); border-radius:10px; } table { border-collapse:collapse; width:100%%; font-size:15px; line-height:1.45; } td, th { text-align:left; vertical-align:top; padding:10px 14px; border-top:1px solid var(--line); } thead th { background:var(--card); border-top:0; } .group th { color:var(--acc); background:var(--deep); } code { font:.9em var(--mono); color:#9fe3c1; }</style></head>
<body><nav><div class="in"><b>%s<a href="../index.html?lang=%s" style="color:inherit;font-size:17px">Target-XS</a></b><a href="%s">GitHub</a></div></nav>
<main class="in">%s</main></body></html>
""" % (tgxs.VERSION, tgxs.MAGIC, src, lang, tgxs.VERSION, html.escape(title), icon, style, mark, lang, HUB, body)


def _join(names, word):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + word + names[-1]


def texts():
    t = yaml.safe_load(_read("web", "texts.yaml"))
    for k, v in t.items():
        if set(v) != set(LANGS):
            raise SystemExit("mksite: web/texts.yaml, %s: needs exactly en, de and ja" % k)
    return t


def first(boards, icon, mark):
    (_, design), (_, prog) = lines()
    firm = "clock_cyd2usb_%s.bin" % tgxs.VERSION
    ram = [b["name"] for b in {b["id"]: b for b in onboard.boards()}.values()]
    n = {"design": len(design), "code": len(prog), "lines": len(design) + len(prog), "boards": len(boards),
         "image": round(os.path.getsize(os.path.join(ROOT, "firmware", firm)) / 1024), "ramboards": {"en": _join(ram, " and "), "de": _join(ram, " und "), "ja": "、".join(ram)}}
    t = texts()
    page = _read("web", "index.html")
    used = set(re.findall(r'data-t="(\w+)"', page)) | {"title", "live_on", "live_off", "live_load"} | {"l_" + k for _, ls in lines() for _, k in ls}
    if used - set(t) or set(t) - used:
        raise SystemExit("mksite: web/index.html and web/texts.yaml do not fit: %s" % ", ".join(sorted(used ^ set(t))))
    data = {"n": n, "text": t, "docs": DOCS, "boards": boards}
    for a, b in (("<!--MADE-->", "<!-- made by tools/mksite.py from web/, not edited by hand -->"), ("<!--ICON-->", icon), ("<!--MARK-->", mark), ("<!--CODE-->", code()),
                 ("/*RUN*/", _read("tools", "live", "run.js")), ("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))):
        if page.count(a) != 1:
            raise SystemExit("mksite: web/index.html has lost %s" % a)
        page = page.replace(a, b)
    return page


def make(out):
    """the whole site into the folder out, which is made anew"""
    if os.path.isdir(out):
        if os.listdir(out) and not os.path.isfile(os.path.join(out, ".tgxs-site")):
            raise SystemExit("mksite: %s is not a site of ours, it is left alone" % out)
        shutil.rmtree(out)
    for d in ("docs/preview", "docs/logo", "firmware", "live"):
        os.makedirs(os.path.join(out, *d.split("/")))

    def put(name, body):
        with open(os.path.join(out, *name.split("/")), "wb") as f:
            f.write(body if isinstance(body, bytes) else body.encode("utf-8"))
    put(".tgxs-site", tgxs.VERSION + "\n")
    put(".nojekyll", "")
    icon = re.search(r'<link rel="icon".*?>', _read("docs", "live-clock.html")).group(0) + "\n"
    mark = re.sub(r"<\?xml.*?\?>|<!--.*?-->|<title>.*?</title>", "", _read("docs", "logo", "favicon.svg"), flags=re.S).strip().replace("<svg", '<svg aria-hidden="true"', 1)
    boards = live()
    for b, wasm in boards:
        put("live/clock_%s.wasm.gz" % b["id"], wasm)
    put("index.html", first([b for b, _ in boards], icon, mark))
    for src, (name, lang) in PAGES.items():
        put("docs/" + name, document(src, name, lang, icon, mark))
    for p in ("live-clock.html", "live.html", "onboard.html", "settime.html", "hero.png", "logo/favicon.ico", "logo/favicon.svg"):
        body = _read("docs", *p.split("/"), mode="rb")
        if p.endswith(".html") and tgxs.MAGIC.encode() not in body:
            raise SystemExit("mksite: docs/%s is not of %s - make it anew first" % (p, tgxs.VERSION))
        put("docs/" + p, body)
    for p in glob.glob(os.path.join(ROOT, "docs", "preview", "*.png")):
        put("docs/preview/" + os.path.basename(p), _read(p, mode="rb"))
    page = _read("docs", "onboard.html")
    for f, sha in re.findall(r'"file":"\.\./(firmware/[\w.]+\.bin)","sha256":"(\w+)"', page):      # what the onboarding page writes to a board
        body = _read(*f.split("/"), mode="rb")
        if hashlib.sha256(body).hexdigest() != sha or tgxs.VERSION not in f:
            raise SystemExit("mksite: %s is not the image docs/onboard.html was made for" % f)
        put(f, body)
        put(f + ".sha256", _read(*(f + ".sha256").split("/"), mode="rb"))
    n = sum(len(fs) for _, _, fs in os.walk(out))
    print("mksite: %s, %d files, %.1f MB" % (os.path.relpath(out, ROOT), n, sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs) / 1e6))


def main(argv):
    args, out, serve = argv[1:], os.path.join(ROOT, "build", "site"), None
    while args:
        a = args.pop(0)
        if a == "-o" and args:
            out = os.path.abspath(args.pop(0))
        elif a == "--serve":
            serve = int(args.pop(0)) if args and args[0].isdigit() else 8744
        else:
            print(__doc__)
            return 0 if a in ("-h", "--help") else 2
    make(out)
    if serve:
        import functools
        import http.server
        print("mksite: http://127.0.0.1:%d/ - Ctrl+C ends it" % serve, flush=True)
        try:
            http.server.ThreadingHTTPServer(("127.0.0.1", serve), functools.partial(http.server.SimpleHTTPRequestHandler, directory=out)).serve_forever()
        except KeyboardInterrupt:
            print("mksite: ended")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
