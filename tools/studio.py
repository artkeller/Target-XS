#!/usr/bin/env python3
# Target-XS - studio: your app live in the browser while you write it, on every board it fits
# Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/studio.py <app> [board ...] [--port <n>] [--no-browser]        Ctrl+C ends it

<app>: smoketest, or the folder of any other app. Opens the live preview (tools/live.py) in the browser and looks at the app's files:
whenever one is saved, the app is built again and the page shows the new one. What the compiler says stands on the page; until it is
right again the last good one keeps running. For each board the page also says how the layout is judged, and which text is cut off.
Write with the editor you like; the studio has none.

Only this PC can reach the page (127.0.0.1), and it can only read. Nothing is installed, nothing keeps running after Ctrl+C.
"""
import hashlib
import http.server
import json
import os
import queue
import sys
import threading
import time
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import live  # noqa: E402
import preview  # noqa: E402
import tgxs  # noqa: E402

PORT = 8415


class Studio:
    def __init__(self, app, boards):
        self.app, self.boards = app, boards
        self.title = os.path.basename(os.path.abspath(app)) if os.path.isdir(app) else app
        self.wasm, self.said, self.pages, self.lock = {}, {}, [], threading.Lock()
        self.state = {"title": self.title, "boards": [], "skipped": [], "error": "", "building": True, "now": "", "first": True, "took": None}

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

    def build(self):
        self.tell(building=True)
        t, infos, skipped, error = time.time(), [], [], ""
        try:
            self.title = tgxs.app_info(self.app)["app"]
            for b in self.boards or sorted(tgxs.raw_all()):
                info, why = live.describe(self.app, b)
                if info is None:
                    skipped.append({"id": b, "reason": why})
                    continue
                self.tell(now=b)
                wasm = live.build(self.app, b)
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
            self.tell(building=False, error=error, took=None, now="", first=False)
        else:
            print("studio: %s built for %s in %s s%s" % (self.title, ", ".join(i["id"] for i in infos) or "no board", took,
                                                         "".join("; %s skipped: %s" % (s["id"], s["reason"]) for s in skipped)), flush=True)
            self.tell(title=self.title, boards=infos, skipped=skipped, error="" if infos else "fits no board", building=False, took=took, now="", first=False)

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

        def _send(self, body, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            port = self.server.server_address[1]
            if self.headers.get("Host") not in ("127.0.0.1:%d" % port, "localhost:%d" % port):     # another site's name that points here
                return self.send_error(403)
            path = self.path.split("?")[0]
            if path == "/":
                return self._send(page, "text/html; charset=utf-8")
            if path.startswith("/app/") and path[5:-5] in studio.wasm and path.endswith(".wasm"):
                return self._send(studio.wasm[path[5:-5]], "application/wasm")
            if path == "/events":
                return self.events()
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
    page = live.page().encode()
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
    if len(argv) < 2 or argv[1].startswith("-"):
        print(__doc__)
        return 2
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
