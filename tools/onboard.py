#!/usr/bin/env python3
# Target-XS - the onboarding page: makes docs/onboard.html, and opens it from this PC
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/onboard.py [--port 8743] [--no-browser]     opens the page in the browser; Ctrl+C ends it
    python tools/onboard.py --make                           makes docs/onboard.html anew: from tools/onboard/, the board files, the
                                                             released variants, firmware/look_esp32_*.bin and esptool-js

One file with everything in it: it works from here without the internet, and the same file on a website. The board is spoken to by the
browser (Web Serial), not by this program: it only hands out the page, to this PC and nobody else."""
import base64
import glob
import hashlib
import http.server
import json
import os
import re
import sys
import webbrowser

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tgxs  # noqa: E402

PAGE = os.path.join(tgxs.ROOT, "docs", "onboard.html")
SRC = os.path.join(HERE, "onboard")
TOOL = os.path.join(HERE, "third_party", "esptool-js", "bundle.js")
TOOL_SHA = "a19b9baeb7a29aeb497f60aa547c207a975d60d0f6360a3f1d5644d9beec14df"
MARK = "TGXS-LOOK-01"
PORT = 8743


def _read(*p, mode="r"):
    with open(os.path.join(*p), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def boards():
    """the boards the page can look at: a classic ESP32 with its display on SPI, and at least one released variant"""
    import variants
    raws, vs, out = tgxs.raw_all(), variants.released(), []
    for i in sorted(raws):
        d = tgxs.resolve(i, raws)
        if d["chip"]["target"] != "esp32" or d["display"]["bus"] != "spi":
            continue
        x, s, t, led, bl = d["display"], d["display"]["spi"], d["touch"], d["led"], d["backlight"]
        restless = variants.swinging(d)[1]
        shared = t["bus"] == "spi_shared"
        for v in vs:
            if v["board"] != i:
                continue
            m = dict(v["marks"], pins=" ".join(p for p in v["marks"]["pins"].split() if int(p.split(":")[0]) not in restless))
            out.append({"id": i, "name": d["name"], "known": v["evidence"] != "documented",
                        "pins": [s["mosi"], s["miso"], s["sclk"], s["cs"], s["dc"], s["rst"], bl["pin"], 1 if bl["active_high"] else 0],
                        "touch": ([s["sclk"], s["mosi"], s["miso"], t["cs"]] if shared else [t["clk"], t["din"], t["dout"], t["cs"]]) if t["controller"] == "xpt2046" else None,
                        "led": [led["r"], led["g"], led["b"], 0 if led["active_low"] else 1] if led["kind"] == "rgb_gpio" else None,
                        "display": {"w": d["_panel"][0], "h": d["_panel"][1], "turn": d["_turn"], "mode": 0, "bgr": x["color_order"] == "bgr", "invert": x["invert"],
                                    "mirror_x": x.get("mirror_x", False), "mirror_y": x.get("mirror_y", False), "measured": x["grade"] == "measured", "varies": x.get("varies", False),
                                    "view": x.get("view", {}).get("good", "")},
                        "marks": {k: m[k] for k in ("chip", "flash.kb", "pins")}})
    return out


def look_image():
    """the look program of the newest release that has one, checked against its SHA-256"""
    ps = sorted(glob.glob(os.path.join(tgxs.ROOT, "firmware", "look_esp32_*.bin")), key=lambda p: [int(n) for n in re.findall(r"\d+", os.path.basename(p))])
    if not ps:
        raise SystemExit("onboard: firmware/look_esp32_*.bin is missing - ./build.sh --look makes it")
    b = _read(ps[-1], mode="rb")
    if hashlib.sha256(b).hexdigest() != _read(ps[-1] + ".sha256").split()[0]:
        raise SystemExit("onboard: %s does not match its SHA-256" % os.path.basename(ps[-1]))
    if b.count(MARK.encode()) != 1:
        raise SystemExit("onboard: %s has no place for the speed of the line" % os.path.basename(ps[-1]))
    return b


def apps(ids, order):
    """the images that can be written: their SHA-256 goes into the page, the files stay beside it"""
    out = []
    for a in order:
        i = tgxs.app_info(a)
        for b in ids:
            f = "%s_%s_%s.bin" % (a, b, i["version"])
            p = os.path.join(tgxs.ROOT, "firmware", f)
            if not os.path.isfile(p):
                continue
            sha = hashlib.sha256(_read(p, mode="rb")).hexdigest()
            if sha != _read(p + ".sha256").split()[0]:
                raise SystemExit("onboard: %s does not match its SHA-256" % f)
            pic = next((n for n in ("%s_%s_page2.png" % (a, b), "%s_%s.png" % (a, b)) if os.path.isfile(os.path.join(tgxs.ROOT, "docs", "preview", n))), "")
            out.append({"app": a, "board": b, "version": i["version"], "address": int(json.loads(_read(p + ".json"))["address"], 0), "file": "../firmware/" + f, "sha256": sha, "picture": "preview/" + pic})
    return out


def page():
    raw = _read(TOOL, mode="rb")
    if hashlib.sha256(raw).hexdigest() != TOOL_SHA:
        raise SystemExit("onboard: %s was changed" % TOOL)
    tool, n = re.subn(r"export\{([^}]*)\};?", lambda m: "return {%s};" % ",".join("%s:%s" % tuple(x.split(" as "))[::-1] for x in m.group(1).split(",")), raw.decode("utf-8"))
    if n != 1 or "</script" in tool:
        raise SystemExit("onboard: esptool-js looks different than expected")
    d = yaml.safe_load(_read(SRC, "data.yaml"))
    html = _read(SRC, "page.html")
    ver = re.search(r"Version: (P\d+V\d+R\d+)", html).group(1)
    data = {"version": "Target-XS " + ver, "baud": d["baud"], "mark": MARK, "looks": d["looks"], "text": d["text"], "boards": boards(),
            "magic": re.search(r"Magic: (\S+)", html).group(1), "esptool": "esptool-js 0.8.1", "speeds": d["speeds"], "apps": apps([b["id"] for b in boards()], d["apps"]),
            "tz": {k: v for k, v in json.loads(_read(tgxs.ROOT, "catalog", "timezones.json")).items() if k in ("iana", "zones", "rules")}, "look": base64.b64encode(look_image()).decode(),
            "silk": "data:image/jpeg;base64," + base64.b64encode(_read(SRC, "silk.jpg", mode="rb")).decode()}
    icon = re.search(r'<link rel="icon".*?>', _read(tgxs.ROOT, "docs", "settime.html")).group(0)
    for a, b in (("<!--MADE-->", "<!-- made by tools/onboard.py from tools/onboard/, not edited by hand -->"), ("<!--ICON-->", icon),
                 ("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")), ("/*ESPTOOL*/", tool), ("/*SCRIPT*/", _read(SRC, "page.js"))):
        if html.count(a) != 1:
            raise SystemExit("onboard: tools/onboard/page.html has lost %s" % a)
        html = html.replace(a, b)
    return html


def make():
    s = page()
    if not os.path.isfile(PAGE) or _read(PAGE) != s:
        with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    print("onboard: docs/onboard.html, %d KB" % (len(s.encode()) >> 10))


def server(port, body):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            here = self.server.server_address[1]
            if self.headers.get("Host") not in ("127.0.0.1:%d" % here, "localhost:%d" % here):      # not another site's name that points here
                return self.send_error(403)
            self.path = self.path.split("?")[0]          # ?lang=de is for the page, not for us
            if self.path == "/":                         # the page finds images and pictures beside itself, as on a website
                self.send_response(302)
                self.send_header("Location", "/docs/onboard.html")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            m = re.fullmatch(r"/(firmware/[a-z0-9_]+_P\d+V\d+R\d+\.bin|docs/preview/[a-z0-9_]+\.png)", self.path)
            kind, out = "text/html; charset=utf-8", body
            if m:
                try:
                    out = _read(tgxs.ROOT, *m.group(1).split("/"), mode="rb")
                except OSError:
                    return self.send_error(404)
                kind = "image/png" if self.path.endswith(".png") else "application/octet-stream"
            elif self.path != "/docs/onboard.html":
                return self.send_error(404)
            self.send_response(200)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(out))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                         ("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(out)
    for p in (port, 0):                                  # the usual port, or any free one
        try:
            http.server.ThreadingHTTPServer.allow_reuse_address = os.name != "nt"
            s = http.server.ThreadingHTTPServer(("127.0.0.1", p), H)
            s.daemon_threads = True
            return s
        except OSError:
            if p == 0:
                raise


def main(argv):
    args, port, browser = argv[1:], PORT, True
    while args:
        a = args.pop(0)
        if a == "--make":
            make()
            return 0
        if a == "--port" and args and args[0].isdigit():
            port = int(args.pop(0))
        elif a == "--no-browser":
            browser = False
        else:
            print(__doc__)
            return 0 if a in ("-h", "--help") else 2
    s = server(port, _read(PAGE, mode="rb"))
    url = "http://127.0.0.1:%d/" % s.server_address[1]
    print("onboard: %s - in Chrome, Edge or Firefox (151 or newer). Ctrl+C ends it" % url, flush=True)
    if browser:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print("onboard: ended")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
