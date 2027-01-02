#!/usr/bin/env python3
# Target-XS - studio: your app live in the browser while you write it, on every board it fits
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/studio.py [<app>] [board ...] [--port <n>] [--no-browser]        Ctrl+C ends it

Without a name the page begins with all apps it finds: those of Target-XS and those in folders beside it. One can be opened, one from
elsewhere added, a new one begun. <app>: the folder of an app, or smoketest: opens that one. On one side the files of the app, on the
other the app itself, running on the boards it fits; with many boards those you pick, the others are checked after them. Change a file there and save, or in any other editor: the app is built again in a
few seconds and all boards show it. Where code and requires.yaml do not go together, the page says so in plain words and the app is built all
the same, as far as that is possible (tools/cleaner.py). What the compiler says stands on the page, with a way to the line; until it is right again the last
good app keeps running. For each board the page also says how the layout is judged, and which text is cut off. Each file can go back to
how it was when the studio was started.

Only this PC can reach the page (127.0.0.1). It gives out and writes the files of the app that is open and no others, deletes none, and creates
files only for a new app, in a new folder. To pick a folder it shows names of folders, never of other files. It takes all this only from its own page.
Which apps were added is kept in _local/apps.json. Nothing is installed, nothing keeps running after Ctrl+C.
"""
import datetime
import glob
import hashlib
import http.server
import json
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cleaner  # noqa: E402
import live  # noqa: E402
import preview  # noqa: E402
import tgxs  # noqa: E402
import words  # noqa: E402

PORT = 8415
LARGEST = 2 << 20                                       # bytes of a file the page may show or save


def purpose(path, raw):
    """what a file is for: its own first line of comment, without the project's name"""
    for line in raw[:3000].decode("utf-8", "replace").splitlines()[:12]:
        m = re.match(r"\s*(?://+|#+|/\*+|<!--)\s*(.+?)\s*(?:\*/|-->)?$", line)
        if m and not re.match(r"!|include|pragma|define|if|Version:|\(C\)|SPDX", m.group(1)):
            t = re.sub(r"^Target-XS\s*-\s*", "", m.group(1))
            return t if len(t) < 110 else t[:107] + "..."
    return ""


APPS = os.path.join(os.path.dirname(preview.KIT), "apps.json")          # folders the user has added
PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
DOCS = ("docs/target-xs-model.md", "README.md", "README.de.md", "docs/BOARDS.md")


def is_app(folder):
    """a folder with a manifest: its requires.yaml has a line app:"""
    try:
        with open(os.path.join(folder, "requires.yaml"), encoding="utf-8", errors="replace") as f:
            return re.search(r"^app:", f.read(20000), re.M) is not None
    except OSError:
        return False


def added():
    try:
        with open(APPS, encoding="utf-8") as f:
            return [x for x in json.load(f) if isinstance(x, str)]
    except (OSError, ValueError):
        return []


def find_apps():
    """the apps for the first page: those of Target-XS, those in folders beside it, and those the user has added"""
    own = [os.path.join(tgxs.ROOT, "apps", a) for a in tgxs.app_names()]
    beside, up = [], os.path.dirname(tgxs.ROOT)
    for top in (up, os.path.dirname(up)):                # a ZIP is often unpacked into a folder of its own
        for deep in ("*", "*/*"):
            beside += [os.path.dirname(f) for f in glob.glob(os.path.join(glob.escape(top), *deep.split("/"), "requires.yaml"))]
    out, seen = [], set()
    for d, where in [(d, "own") for d in own] + [(d, "added") for d in added()] + [(d, "beside") for d in sorted(beside)]:
        d = os.path.abspath(d)
        if os.path.normcase(d) in seen or not is_app(d) or (where == "beside" and d.startswith(tgxs.ROOT + os.sep)):
            continue
        seen.add(os.path.normcase(d))
        x = {"dir": d, "where": where, "app": os.path.basename(d), "name": "", "what": "", "error": ""}
        try:
            m = tgxs.load_app(os.path.basename(d) if where == "own" else d)
            x.update(app=m["app"], name=m["name"], version=m["version"], what=re.split(r"(?<=\.) ", " ".join(str(m.get("note", "")).split()))[0][:160])
        except (SystemExit, Exception) as e:             # it is on the list all the same: that is where it gets repaired
            x["error"] = str(e)
        out.append(x)
    return out


def folders(path):
    """the folders in a folder, to pick one: names only"""
    if path == "" and os.name == "nt":
        return {"path": "", "up": None, "dirs": [{"name": c + ":\\", "path": c + ":\\", "app": False} for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.isdir(c + ":\\")]}
    path = os.path.abspath(path or "/")
    up = os.path.dirname(path)
    dirs = []
    for n in sorted(os.listdir(path), key=str.lower):
        p = os.path.join(path, n)
        if not n.startswith((".", "$")) and os.path.isdir(p):
            dirs.append({"name": n, "path": p, "app": is_app(p)})
    return {"path": path, "up": up if up != path else "" if os.name == "nt" else None, "dirs": dirs, "app": is_app(path)}


def new_app(parent, app, title, holder):
    """a small app that runs, in a folder of its own; (folder, None) or (None, what is wrong: a word of the page)"""
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,23}", app):
        return None, "badname"
    if any(re.search(r'["\\\x00-\x1f{}]', x) or not x.strip() or len(x) > n for x, n in ((title, 40), (holder, 60))):
        return None, "badtext"
    if not os.path.isdir(parent):
        return None, "noparent"
    top = os.path.join(os.path.abspath(parent), app)
    if os.path.exists(top):
        return None, "exists"
    now = datetime.date.today()
    put = {"app": app, "title": title.strip(), "ID": app.upper().replace("_", "-"), "date": now.strftime("%Y%m%d"), "copyright": "(C) %d %s" % (now.year, holder.strip())}
    for d, _, fs in os.walk(os.path.join(HERE, "template")):
        for f in fs:
            with open(os.path.join(d, f), encoding="utf-8") as x:
                t = re.sub(r"\{\{(\w+)\}\}", lambda m: put[m.group(1)], x.read())
            to = os.path.join(top, os.path.relpath(os.path.join(d, f), os.path.join(HERE, "template")))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to, "x", encoding="utf-8", newline="\n") as x:
                x.write(t)
    return top, None


def reveal(folder):
    """the folder in the PC's own file manager"""
    if os.name == "nt":
        os.startfile(folder)                            # noqa: only on Windows
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


SHOWN = 4                                               # boards on the page before anyone picks


def unlike(infos, n):
    """n boards that differ most, for the first look: in size, shape and resolution"""
    def far(a, b):
        return abs(a["diag_in"] - b["diag_in"]) + 2 * abs(a["w"] / a["h"] - b["w"] / b["h"]) + abs(a["w"] * a["h"] - b["w"] * b["h"]) / 200000
    if len(infos) <= n:
        return [i["id"] for i in infos]
    pick = [min(infos, key=lambda i: (i["diag_in"], i["id"]))]
    while len(pick) < n:
        pick.append(max((i for i in infos if i not in pick), key=lambda i: (min(far(i, p) for p in pick), i["id"])))
    return [i["id"] for i in infos if i in pick]


class Studio:
    def __init__(self, app, boards):
        self.boards = boards
        self.pages, self.lock, self.again = [], threading.Lock(), threading.Event()
        self.key = secrets.token_hex(16)                 # only our own page knows it
        self.first = True
        self.state = {}
        self.open(app)

    def open(self, app):
        """another app, by its folder or name; None: the first page with all of them"""
        self.app, self.shown = app, None                 # shown: the boards the page has picked, None: nobody has yet
        self.title = "" if app is None else os.path.basename(os.path.abspath(app)) if os.path.isdir(app) else app
        self.wasm, self.start = {}, {}                   # start: the files as they were
        self.tell(title=self.title, boards=[], shown=[], skipped=[], notes=[], error="", error_de="", building=app is not None, now="", first=self.first, took=None, rest=0,
                  app=None, apps=find_apps() if app is None else None)
        self.again.set()

    def show(self, ids):
        """the boards the page wants to see"""
        self.shown = [i for i in ids if isinstance(i, str)][:12]
        self.tell(shown=self.shown)
        self.again.set()

    def add(self, folder):
        """an app from elsewhere, remembered"""
        if not is_app(folder):
            return False
        have = [x for x in added() if x != folder and os.path.isdir(x)]
        os.makedirs(os.path.dirname(APPS), exist_ok=True)
        with open(APPS, "w", encoding="utf-8") as f:
            json.dump(have + [folder], f, indent=1)
        return True

    def tell(self, **change):
        with self.lock:
            self.state = dict(self.state, **change)
            for q in self.pages:
                q.put(self.state)

    def files(self):
        """what the app is made of, with time and size: another answer means that something was saved"""
        if self.app is None:
            return {}
        try:
            i = tgxs.app_info(self.app)
            tops = [i["dir"]] + [x for x in tgxs.app_sources(tgxs.load_app(self.app))[1]]
            tops += [os.path.dirname(f) for f in tgxs.app_sources(tgxs.load_app(self.app))[0]]
        except (SystemExit, Exception):                 # the manifest is being written, or is wrong: look at what was there
            tops = [self.app] if os.path.isdir(self.app) else [os.path.join(tgxs.ROOT, "apps", self.app)]
        out = {}
        for top in dict.fromkeys(tops):
            for d, ds, fs in os.walk(top):
                ds[:] = [x for x in ds if x not in ("out", "firmware", "preview", "_local", "__pycache__", "node_modules") and not x.startswith(".")]
                for f in fs:
                    if f.endswith((".c", ".cpp", ".h", ".hpp", ".yaml", ".yml", ".md", ".json", ".app", ".png")):
                        p = os.path.join(d, f)
                        try:
                            s = os.stat(p)
                            out[p] = (s.st_mtime_ns, s.st_size)
                        except OSError:
                            pass
        return out

    def listing(self):
        """{name on the page: path} of the app's files: the folder's own, then those it shares with another program"""
        top = os.path.abspath(self.app if os.path.isdir(self.app) else os.path.join(tgxs.ROOT, "apps", self.app))
        names = {os.path.relpath(p, top).replace(os.sep, "/"): p for p in self.files() if not p.endswith(".png")}
        return top, dict(sorted(names.items(), key=lambda x: (x[0].startswith(".."), x[0] != "requires.yaml", not x[0].startswith("main/"), x[0].endswith(".md"), x[0])))

    def about(self):
        """what the page says of the app: where it is, its files and what each is for"""
        top, names = self.listing()
        fs = []
        for n, p in names.items():
            try:
                with open(p, "rb") as f:
                    raw = f.read()
            except OSError:
                continue
            self.start.setdefault(n, raw)
            fs.append({"name": n, "what": purpose(p, raw), "hash": hashlib.sha256(raw).hexdigest()[:16], "changed": raw != self.start[n]})
        return {"dir": top, "files": fs, "own": os.path.dirname(top) != os.path.join(tgxs.ROOT, "apps")}

    def read(self, name, start=False):
        """a file for the page: its text and what it was when read"""
        p = self.listing()[1].get(name)
        if p is None or os.path.getsize(p) > LARGEST:
            return None
        with open(p, "rb") as f:
            raw = f.read()
        text = (self.start.get(name, raw) if start else raw).decode("utf-8", "replace")
        return {"name": name, "text": text.replace("\r\n", "\n"), "hash": hashlib.sha256(raw).hexdigest()[:16]}

    def save(self, name, text, was):
        """writes a file the page has changed: (status, answer)"""
        p = self.listing()[1].get(name)
        if p is None:
            return 404, {"error": "not a file of this app"}
        with open(p, "rb") as f:
            raw = f.read()
        if hashlib.sha256(raw).hexdigest()[:16] != was:
            return 409, {"error": "changed on the disk meanwhile"}
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError:
            return 415, {"error": "not a text in UTF-8: the studio leaves it alone"}
        new = text.replace("\r\n", "\n")
        new = (new.replace("\n", "\r\n") if b"\r\n" in raw else new).encode("utf-8")      # the line ends stay as they were
        first = self.start.get(name, b"")
        if new.replace(b"\r\n", b"\n") == first.replace(b"\r\n", b"\n"):
            new = first                                  # back to the start: byte for byte
        if new != raw:
            with open(p, "wb") as f:
                f.write(new)
        return 200, {"hash": hashlib.sha256(new).hexdigest()[:16]}

    def picture(self, name):
        """a picture beside the app's texts: (bytes, kind) or None"""
        top = os.path.realpath(self.listing()[0])
        p = os.path.realpath(os.path.join(top, name))
        kind = PICTURES.get(os.path.splitext(p)[1].lower())
        if not kind or not p.startswith(top + os.sep) or not os.path.isfile(p) or os.path.getsize(p) > 4 * LARGEST:
            return None
        with open(p, "rb") as f:
            return f.read(), kind

    def one(self, info, app):
        """the app for one board; False when there is something else to do meanwhile"""
        self.tell(now=info["id"])
        wasm = live.build(app, info["id"])
        if self.again.is_set():
            return False
        info["hash"] = hashlib.sha256(wasm).hexdigest()[:16]
        self.wasm[info["id"]] = wasm
        return True

    def build(self):
        self.again.clear()
        app = self.app
        self.tell(building=True, app=self.about(), apps=None)
        t, infos, skipped, notes, error, rest = time.time(), [], [], [], "", []
        try:
            notes = cleaner.look(tgxs.load_app(self.app))          # before the compiler: does the code go with requires.yaml?
            self.title = tgxs.app_info(self.app)["app"]
            for b in self.boards or sorted(tgxs.raw_all()):
                info, why = live.describe(self.app, b)
                if info is None:
                    skipped.append({"id": b, "reason": why, "de": words.de(why)})
                    continue
                info["open_de"] = [words.de(x) for x in info["open"]]
                info["hash"] = ""
                infos.append(info)
            shown = [i for i in self.shown or [] if i in {x["id"] for x in infos}] or unlike(infos, SHOWN)
            rest = [i for i in infos if i["id"] not in shown]
            for info in infos:
                if info["id"] in shown and not self.one(info, app):
                    return
        except SystemExit as e:
            error = str(e.code)
        except Exception as e:                          # a manifest that is not YAML, a file that is gone
            error = "%s: %s" % (type(e).__name__, e)
        took = round(time.time() - t, 1)
        if error:
            print("studio: not built:\n%s" % error, flush=True)
            self.tell(building=False, error=error, error_de=words.de(error), notes=notes, took=None, now="", first=False, rest=0)
        else:
            self.first = False
            print("studio: %s built for %s%s in %s s%s" % (self.title, ", ".join(shown) or "no board", ", %d more to be checked" % len(rest) if rest else "", took,
                                                         "".join("; %s skipped: %s" % (s["id"], s["reason"]) for s in skipped)), flush=True)
            for n in notes:
                print("studio: note: %s" % n["en"], flush=True)
            none = "" if infos else "fits no board"
            self.tell(title=self.title, boards=[dict(i) for i in infos], shown=shown, rest=len(rest), skipped=skipped, notes=notes, error=none, error_de=words.de(none), building=False, took=took, now="", first=False)

            self.others(rest, infos, app)

    def others(self, rest, infos, app):
        """the boards nobody looks at, after the others and one by one: does the app compile for them too?"""
        was = self.files()
        for n, info in enumerate(rest):
            try:
                if self.again.is_set() or self.files() != was or not self.one(info, app):
                    return
            except SystemExit as e:
                text = "%s: %s" % (info["id"], e.code)
                print("studio: not built:\n%s" % text, flush=True)
                return self.tell(error=text, error_de=words.de(text), now="", rest=0)
            self.tell(boards=[dict(i) for i in infos], rest=len(rest) - n - 1, now="")

    def watch(self, stop):
        have, app = None, None
        while not stop.is_set():
            now = self.files()
            if self.app is not None and (self.again.is_set() or now != have):
                if have is not None and app == self.app and now != have:
                    stop.wait(0.15)                      # an editor may write a file in two steps
                have, app = self.files(), self.app
                self.build()
            else:
                stop.wait(0.4)


def handler(studio, page):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body, kind, status=200):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _ours(self):
            port = self.server.server_address[1]
            return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)        # not another site's name that points here

        def _json(self, status, x):
            self._send(json.dumps(x).encode(), "application/json", status)

        def do_POST(self):
            """only from our own page: it knows the key, and another site's page cannot read it"""
            if not self._ours() or self.headers.get("Origin") != "http://" + self.headers["Host"] or not secrets.compare_digest(self.headers.get("X-Studio-Key", ""), studio.key):
                return self.send_error(403)
            n = self.headers.get("Content-Length", "")
            if not n.isdigit() or int(n) > 2 * LARGEST:
                return self.send_error(413)
            try:
                x = json.loads(self.rfile.read(int(n)) or b"{}")
                if self.path == "/save":
                    return self._json(*studio.save(str(x["name"]), str(x["text"]), str(x["hash"])))
                if self.path == "/folder":
                    reveal(studio.listing()[0])
                    return self._json(200, {})
                if self.path == "/show":
                    studio.show(list(x["boards"]))
                    return self._json(200, {})
                if self.path == "/open":                 # none: back to all apps
                    if x["dir"] is not None and not is_app(str(x["dir"])):
                        return self._json(404, {"error": "noapp"})
                    d = None if x["dir"] is None else os.path.abspath(str(x["dir"]))
                    studio.open(os.path.basename(d) if d and os.path.dirname(d) == os.path.join(tgxs.ROOT, "apps") else d)
                    return self._json(200, {})
                if self.path == "/add":
                    return self._json(200, {}) if studio.add(os.path.abspath(str(x["dir"]))) else self._json(404, {"error": "noapp"})
                if self.path == "/dirs":
                    return self._json(200, folders(os.path.dirname(tgxs.ROOT) if x["dir"] is None else str(x["dir"])))
                if self.path == "/new":
                    top, wrong = new_app(str(x["dir"]), str(x["app"]), str(x["title"]), str(x["holder"]))
                    if wrong:
                        return self._json(409, {"error": wrong})
                    studio.add(top)
                    return self._json(200, {"dir": top})
            except (ValueError, KeyError, TypeError):
                return self.send_error(400)
            except OSError as e:
                return self._json(500, {"error": e.strerror or type(e).__name__})
            return self.send_error(404)

        def do_GET(self):
            if not self._ours():
                return self.send_error(403)
            path, _, ask = self.path.partition("?")
            if path == "/":
                return self._send(page, "text/html; charset=utf-8")
            if path.startswith("/app/") and path[5:-5] in studio.wasm and path.endswith(".wasm"):
                return self._send(studio.wasm[path[5:-5]], "application/wasm")
            q = urllib.parse.parse_qs(ask, keep_blank_values=True)
            if path == "/doc" and q.get("name", [""])[0] in DOCS:
                with open(os.path.join(tgxs.ROOT, *q["name"][0].split("/")), "rb") as f:
                    return self._send(f.read(), "text/plain; charset=utf-8")
            if studio.app is None and path != "/events":
                return self.send_error(404)
            if path == "/picture":
                x = studio.picture(q.get("name", [""])[0])
                return self._send(*x) if x else self.send_error(404)
            if path == "/events":
                return self.events()
            if path == "/file":
                x = studio.read(q.get("name", [""])[0], "start" in q)
                return self._json(200, x) if x else self.send_error(404)
            return self.send_error(404)

        def events(self):
            q = queue.Queue()
            with studio.lock:
                q.put(studio.state)
                studio.pages.append(q)
            try:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                while True:
                    try:
                        self.wfile.write(("data: %s\n\n" % json.dumps(q.get(timeout=5))).encode())
                    except queue.Empty:
                        self.wfile.write(b": still here\n\n")
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                with studio.lock:
                    studio.pages.remove(q)
    return H


def serve(studio, port):
    page = live.page().replace("/*KEY*/", studio.key, 1).encode()
    for p in (port, 0):                                  # the usual port, or any free one
        try:
            http.server.ThreadingHTTPServer.allow_reuse_address = os.name != "nt"
            s = http.server.ThreadingHTTPServer(("127.0.0.1", p), handler(studio, page))
            s.daemon_threads = True
            return s
        except OSError:
            if p == 0:
                raise


def main(argv):
    args, boards, port, browser = argv[2:], [], PORT, True
    if argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    app = argv[1] if len(argv) > 1 and not argv[1].startswith("-") else None
    if app is None:                                      # nothing named: all apps
        args = argv[1:]
    while args:
        a = args.pop(0)
        if a == "--port" and args and args[0].isdigit():
            port = int(args.pop(0))
        elif a == "--no-browser":
            browser = False
        elif a.startswith("-"):
            print(__doc__)
            return 2
        else:
            boards.append(a)
    if app is not None:
        tgxs.app_info(app)                               # an app that is not there is said now
    preview.kit()
    studio, stop = Studio(app, boards), threading.Event()
    server = serve(studio, port)
    url = "http://127.0.0.1:%d/" % server.server_address[1]
    print("studio: %s - Ctrl+C ends it" % url, flush=True)
    if app is not None:
        print("studio: the app is in %s" % studio.listing()[0], flush=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if browser:
        webbrowser.open(url)
    try:
        studio.watch(stop)
    except KeyboardInterrupt:
        print("studio: ended")
    server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
