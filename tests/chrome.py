#!/usr/bin/env python3
# Target-XS - drives a headless Chrome or Chromium for the tests: open a page, tap, ask it something
# Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Speaks the DevTools protocol over a WebSocket of its own: nothing to install. Real time, real taps."""
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time


def find():
    return next((p for p in map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome")) if p), None)


class Page:
    def __init__(self, url, width=1500, height=1300):
        self.dir = tempfile.mkdtemp()
        self.p = subprocess.Popen([find(), "--headless=new", "--no-sandbox", "--disable-gpu", "--no-proxy-server", "--remote-debugging-port=0", "--window-size=%d,%d" % (width, height),
                                   "--user-data-dir=" + self.dir, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        note, end = os.path.join(self.dir, "DevToolsActivePort"), time.time() + 30
        while time.time() < end and not (os.path.isfile(note) and open(note).read().count("\n")):
            time.sleep(0.1)
        port, path = open(note).read().split("\n")[:2]
        self.s, self.n = socket.create_connection(("127.0.0.1", int(port)), timeout=60), 0
        self.s.sendall(("GET %s HTTP/1.1\r\nHost: 127.0.0.1:%s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n"
                        % (path, port, base64.b64encode(os.urandom(16)).decode())).encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.s.recv(1)
        self.session = None
        target = next(t["targetId"] for t in self.call("Target.getTargets")["targetInfos"] if t["type"] == "page")
        self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self.call("Page.navigate", url=url)

    def _read(self, n):
        b = b""
        while len(b) < n:
            b += self.s.recv(n - len(b))
        return b

    def _message(self):
        out = b""
        while True:
            a, n = self._read(2)
            n &= 127
            if n > 125:
                n = struct.unpack(">H" if n == 126 else ">Q", self._read(2 if n == 126 else 8))[0]
            out += self._read(n)
            if a & 128:
                return json.loads(out)

    def call(self, method, **params):
        self.n += 1
        m = {"id": self.n, "method": method, "params": params}
        if self.session:
            m["sessionId"] = self.session
        d = json.dumps(m).encode()
        self.s.sendall(b"\x81" + (bytes([128 | len(d)]) if len(d) < 126 else bytes([254]) + struct.pack(">H", len(d))) + b"\0\0\0\0" + d)
        while True:
            r = self._message()
            if r.get("id") == self.n:
                return r.get("result", {})

    def ask(self, js):
        return self.call("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True).get("result", {}).get("value")

    def wait(self, js, secs=20):
        end = time.time() + secs
        while time.time() < end:
            if self.ask(js):
                return True
            time.sleep(0.1)
        return False

    def tap(self, x, y):
        for t in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=t, x=x, y=y, button="left", clickCount=1)
            time.sleep(0.12)

    def close(self):
        self.s.close()
        self.p.terminate()
        self.p.wait()
        shutil.rmtree(self.dir, ignore_errors=True)
