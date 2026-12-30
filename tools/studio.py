#!/usr/bin/env python3
# Target-XS - studio: your app live in the browser while you write it, on every board it fits
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/studio.py [<app>] [board ...] [--port <n>] [--no-browser]        Ctrl+C ends it

<app>: the folder of an app, or smoketest (also without any). Opens a page in the browser: on one side the files of the app, on the
other the app itself, running on every board it fits. Change a file there and save, or in any other editor: the app is built again in a
few seconds and all boards show it. Where code and requires.yaml do not go together, the page says so in plain words and the app is built all
the same, as far as that is possible (tools/cleaner.py). What the compiler says stands on the page, with a way to the line; until it is right again the last
good app keeps running. For each board the page also says how the layout is judged, and which text is cut off. Each file can go back to
how it was when the studio was started.

Only this PC can reach the page (127.0.0.1). It gives out and writes the files of this one app and no others, creates and deletes none, and
takes changes only from its own page. Nothing is installed, nothing keeps running after Ctrl+C.
"""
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


def reveal(folder):
    """the folder in the PC's own file manager"""
    if os.name == "nt":
        os.startfile(folder)                            # noqa: only on Windows
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Studio:
    def __init__(self, app, boards):
        self.app, self.boards = app, boards
        self.title = os.path.basename(os.path.abspath(app)) if os.path.isdir(app) else app
        self.wasm, self.said, self.pages, self.lock = {}, {}, [], threading.Lock()
        self.state = {"title": self.title, "boards": [], "skipped": [], "notes": [], "error": "", "error_de": "", "building": True, "now": "", "first": True, "took": None, "app": None}
        self.key, self.start = secrets.token_hex(16), {}          # only our own page knows the key; the files as they were

    def tell(self, **change):
        with self.lock:
            self.state = dict(self.state, **change)
            for q in self.pages:
                q.put(self.state)

    def files(self):
        """what the app is made of, with time and size: another answer means that something was saved"""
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
                    if f.endswith((".c", ".cpp", ".h", ".hpp", ".yaml", ".yml", ".md", ".json", ".app")):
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
        names = {os.path.relpath(p, top).replace(os.sep, "/"): p for p in self.files()}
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

    def build(self):
        self.tell(building=True, app=self.about())
        t, infos, skipped, notes, error = time.time(), [], [], [], ""
        try:
            notes = cleaner.look(tgxs.load_app(self.app))          # before the compiler: does the code go with requires.yaml?
            self.title = tgxs.app_info(self.app)["app"]
            for b in self.boards or sorted(tgxs.raw_all()):
                info, why = live.describe(self.app, b)
                if info is None:
                    skipped.append({"id": b, "reason": why, "de": words.de(why)})
                    continue
                self.tell(now=b)
                wasm = live.build(self.app, b)
                info["open_de"] = [words.de(x) for x in info["open"]]
                info["hash"] = hashlib.sha256(wasm).hexdigest()[:16]
                self.wasm[b] = wasm
                infos.append(info)
        except SystemExit as e:
            error = str(e.code)
        except Exception as e:                          # a manifest that is not YAML, a file that is gone
            error = "%s: %s" % (type(e).__name__, e)
        took = round(time.time() - t, 1)
        if error:
            print("studio: not built:\n%s" % error, flush=True)
            self.tell(building=False, error=error, error_de=words.de(error), notes=notes, took=None, now="", first=False)
        else:
            print("studio: %s built for %s in %s s%s" % (self.title, ", ".join(i["id"] for i in infos) or "no board", took,
                                                         "".join("; %s skipped: %s" % (s["id"], s["reason"]) for s in skipped)), flush=True)
            for n in notes:
                print("studio: note: %s" % n["en"], flush=True)
            none = "" if infos else "fits no board"
            self.tell(title=self.title, boards=infos, skipped=skipped, notes=notes, error=none, error_de=words.de(none), building=False, took=took, now="", first=False)

    def watch(self, stop):
        have = self.files()
        self.build()
        while not stop.wait(0.4):
            now = self.files()
            if now != have:
                stop.wait(0.15)                          # an editor may write a file in two steps
                have = self.files()
                self.build()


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
            if path == "/events":
                return self.events()
            if path == "/file":
                q = urllib.parse.parse_qs(ask, keep_blank_values=True)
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
    if len(argv) < 2 or argv[1].startswith("-"):          # nothing named: the app that comes with it
        argv = [argv[0], "smoketest"] + argv[1:]
        args = argv[2:]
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
    tgxs.app_info(argv[1])                               # an app that is not there is said now
    preview.kit()
    studio, stop = Studio(argv[1], boards), threading.Event()
    server = serve(studio, port)
    url = "http://127.0.0.1:%d/" % server.server_address[1]
    print("studio: %s - Ctrl+C ends it" % url, flush=True)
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
