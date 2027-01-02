#!/usr/bin/env python3
# Target-XS - the onboarding page: in Chrome against an emulated ESP32, and its pictures against a display made of code
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Two halves. 1. boards/esp32/look/main/panel.c compiled for the PC, its SPI bus tied to a small model of an ST7789 and an ILI9341: what is on
the glass, for right and for wrong settings, is what the page shows. 2. The page itself, Web Serial tied to the UART of an ESP32 in QEMU:
esptool-js, the boot loader and the look program are the real ones (at 115200 baud: the emulated boot loader is silent after a change); the pins of the emulator are given out as those of a board."""
import http.server
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
import chrome  # noqa: E402
import onboard  # noqa: E402
import yaml  # noqa: E402

fails = 0


def ok(c, what):
    global fails
    fails += not c
    print("%s  %s" % ("ok  " if c else "FAIL", what), flush=True)


STUBS = {
    "driver/gpio.h": "#pragma once\n#include <stdint.h>\ntypedef struct{uint64_t pin_bit_mask;int mode,pull_up_en,pull_down_en,intr_type;}gpio_config_t;\n#define GPIO_MODE_OUTPUT 1\nint gpio_config(const gpio_config_t*);int gpio_set_level(int,int);\n",
    "driver/spi_master.h": "#pragma once\n#include <stddef.h>\n#define ESP_OK 0\n#define SPI2_HOST 1\n#define SPI_DMA_CH_AUTO 3\ntypedef struct{int mosi_io_num,miso_io_num,sclk_io_num,quadwp_io_num,quadhd_io_num,max_transfer_sz;}spi_bus_config_t;\n"
                           "typedef struct{int clock_speed_hz,mode,spics_io_num,queue_size;}spi_device_interface_config_t;\ntypedef struct{size_t length;const void*tx_buffer;}spi_transaction_t;typedef void*spi_device_handle_t;\n"
                           "int spi_bus_initialize(int,const spi_bus_config_t*,int);int spi_bus_add_device(int,const spi_device_interface_config_t*,spi_device_handle_t*);int spi_bus_remove_device(spi_device_handle_t);int spi_bus_free(int);int spi_device_polling_transmit(spi_device_handle_t,spi_transaction_t*);\n",
    "esp_heap_caps.h": "#pragma once\n#include <stdlib.h>\n#define MALLOC_CAP_DMA 0\n#define heap_caps_malloc(n,c) malloc(n)\n",
    "freertos/FreeRTOS.h": "#pragma once\n", "freertos/task.h": "#pragma once\n#define pdMS_TO_TICKS(x) (x)\n#define vTaskDelay(x) ((void)(x))\n",
    "main.c": r"""
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "panel.h"
/* the glass: how the panel is built (kind, bgr, inverted, mirrored) is what the settings have to meet */
static int W, H, is7789, g_bgr, g_inv, g_mx, g_my, g_mode, dc, cur, x0, x1, y0, y1, px, py, half, madctl, inv, swap, on, awake, colmod, mode, n;
static uint8_t hi; static uint16_t* ram;
int gpio_config(const gpio_config_t* c) { return 0; }
int gpio_set_level(int p, int l) { if (p == 2) dc = l; return 0; }
int spi_bus_initialize(int h, const spi_bus_config_t* c, int d) { return 0; }
int spi_bus_add_device(int h, const spi_device_interface_config_t* c, spi_device_handle_t* o) { *o = (void*)1; mode = c->mode; return 0; }
int spi_bus_remove_device(spi_device_handle_t d) { return 0; }
int spi_bus_free(int h) { return 0; }
static void byte(uint8_t b) {
    if (mode != g_mode) return;                                          /* the wrong clock: nothing is understood */
    if (!dc) {
        cur = b; n = 0; half = 0;
        if (b == 0x01) madctl = inv = swap = on = awake = colmod = 0;
        if (b == 0x11) awake = 1;
        if (b == 0x29) on = 1;
        if (b == 0x20) inv = 0;
        if (b == 0x21) inv = 1;
        if (b == 0x2C) { px = x0; py = y0; }
        return;
    }
    if (cur == 0x36) madctl = b;
    else if (cur == 0x3A) colmod = b;
    else if (cur == 0xB0) { if (n == 1 && is7789) swap = b >> 3 & 1; }
    else if (cur == 0x2A) { if (n == 0) x0 = b << 8; if (n == 1) x0 |= b; if (n == 2) x1 = b << 8; if (n == 3) x1 |= b; }
    else if (cur == 0x2B) { if (n == 0) y0 = b << 8; if (n == 1) y0 |= b; if (n == 2) y1 = b << 8; if (n == 3) y1 |= b; }
    else if (cur == 0x2C) {
        if (!half) { hi = b; half = 1; }
        else {
            half = 0;
            uint16_t v = swap ? b << 8 | hi : hi << 8 | b;
            int col = madctl >> 5 & 1 ? py : px, row = madctl >> 5 & 1 ? px : py;      /* MV: rows and columns change places */
            int X = (madctl >> 6 & 1) != g_mx ? W - 1 - col : col, Y = (madctl >> 7 & 1) != g_my ? H - 1 - row : row;
            if (py <= y1 && X >= 0 && X < W && Y >= 0 && Y < H) ram[Y * W + X] = v;
            if (++px > x1) { px = x0; py++; }
        }
    }
    n++;
}
int spi_device_polling_transmit(spi_device_handle_t d, spi_transaction_t* t) { for (size_t i = 0; i < t->length / 8; i++) byte(((const uint8_t*)t->tx_buffer)[i]); return 0; }
int main(int c, char** a) {     /* w h | is7789 bgr inv mx my mode | the settings: mode madctl invert | picture | flips; out: PPM */
    W = atoi(a[1]); H = atoi(a[2]); is7789 = atoi(a[3]); g_bgr = atoi(a[4]); g_inv = atoi(a[5]); g_mx = atoi(a[6]); g_my = atoi(a[7]); g_mode = atoi(a[8]);
    ram = calloc(W * H, 2);
    panel_pins_t p = {13, 12, 14, 15, 2, -1};
    int across = atoi(a[10]) >> 5 & 1;
    panel_set_t s = {atoi(a[9]), 20000, atoi(a[10]), atoi(a[11]), across ? H : W, across ? W : H};
    if (panel_start(&p, &s)) return 1;
    for (int r = 0; r < 256; r++) {                                       /* what is refused: everything that would stay in the controller */
        const char* e = panel_reg((uint8_t)r, (uint8_t[]){0}, 0);
        if (!e && (r == 0xD0 || r == 0xD1 || r == 0xD2 || r >= 0xFA || r < 0x26)) return 2;
    }
    panel_start(&p, &s);
    if (!strcmp(a[12], "rows")) {                                         /* a picture, a few rows at a time: red grows to the right, green downwards */
        if (panel_rows(s.h - 1, 2) || panel_rows(-1, 1) || panel_rows(0, 1000)) return 4;
        for (int y = 0; y < s.h; y += 8) {
            int n = panel_rows(y, 8);
            uint8_t* d = panel_rows_at();
            for (int i = 0; i < n / 2; i++) { uint16_t v = (i % s.w) * 31 / (s.w - 1) << 11 | (y + i / s.w) * 63 / (s.h - 1) << 5; d[2 * i] = v >> 8; d[2 * i + 1] = v; }
            if (panel_rows_show(y, n)) return 5;
        }
    } else if (panel_show(a[12], 500, 500)) return 3;
    for (int i = atoi(a[13]); i; i--) panel_flip();
    printf("P6 %d %d 255\n", W, H);
    for (int i = 0; i < W * H; i++) {
        uint16_t v = ram[i];
        int r = v >> 11, g = v >> 5 & 63, b = v & 31;
        if ((madctl >> 3 & 1) != g_bgr) { int k = r; r = b; b = k; }
        if (inv != g_inv) { r = 31 - r; g = 63 - g; b = 31 - b; }
        if (!on || !awake || colmod != 0x55) r = g = b = 0;
        putchar(r * 255 / 31); putchar(g * 255 / 63); putchar(b * 255 / 31);
    }
    return 0;
}
"""}


class Glass:
    def __init__(self, tmp):
        for n, s in STUBS.items():
            p = os.path.join(tmp, n)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(s)
        self.exe = os.path.join(tmp, "glass")
        main = os.path.join(ROOT, "boards", "esp32", "look", "main")
        r = subprocess.run(["gcc", "-std=gnu17", "-O1", "-Wall", "-I", tmp, "-I", main, os.path.join(tmp, "main.c"), os.path.join(main, "panel.c"), "-o", self.exe], capture_output=True, text=True)
        if r.returncode:
            print(r.stderr)
            sys.exit(1)

    def show(self, w, h, panel, setting, name, flips=0):
        """panel: (is7789, bgr, inverted, mx, my, mode); setting: (mode, madctl, invert). Returns the pixels as (r, g, b) rows"""
        r = subprocess.run([self.exe] + [str(int(x)) for x in (w, h) + tuple(panel) + tuple(setting)] + [name, str(flips)], capture_output=True)
        if r.returncode:
            return None
        return r.stdout.split(b"255\n", 1)[1]


NODE = """
import fs from "node:fs";
const s = fs.readFileSync(process.argv[1], "utf8"), part = s.slice(s.indexOf("const RGB"), s.indexOf("function picture"));
const { rects, RGB } = await import("data:text/javascript," + encodeURIComponent(part + "\\nexport { rects, RGB };"));
const out = {};
for (const [w, h] of [[240, 320], [320, 480]]) for (const n of ["fields", "whole", "ring", "red", "f"]) out[n + w] = rects(n, w, h).map(r => [...r.slice(0, 4), RGB[r[4]]]);
console.log(JSON.stringify(out));
"""


def drawn(rs, w, h):
    a = bytearray(3 * w * h)
    for x, y, rw, rh, c in rs:
        px = bytes(int(ch * 2, 16) for ch in c[1:])
        for j in range(max(0, y), min(h, y + rh)):
            i = max(0, x)
            n = min(w, x + rw) - i
            a[3 * (j * w + i):3 * (j * w + i + n)] = px * n
    return bytes(a)


def turned(b, w, h, mx, my, swap, inv):
    rows = [b[3 * w * j:3 * w * (j + 1)] for j in range(h)]
    if my:
        rows.reverse()
    out = bytearray()
    for r in rows:
        ps = [r[k:k + 3] for k in range(0, 3 * w, 3)]
        for p in reversed(ps) if mx else ps:
            p = p[::-1] if swap else p
            out += bytes(255 - x for x in p) if inv else p
    return bytes(out)


def pictures(tmp):
    g = Glass(tmp)
    js = json.loads(subprocess.run(["node", "--input-type=module", "-e", NODE, os.path.join(ROOT, "tools", "onboard", "page.js")], capture_output=True, text=True, check=True).stdout)
    for w, h in ((240, 320), (320, 480)):
        good = all(g.show(w, h, (1, 1, 0, 0, 0, 0), (0, 0x08, 0), n) == drawn(js[n + str(w)], w, h) for n in ("fields", "whole", "ring", "red", "f"))
        ok(good, "%d x %d: every picture on the glass is the one the page shows" % (w, h))
    want, w, h = drawn(js["whole240"], 240, 320), 240, 320
    bad = 0
    for bits in range(16):                               # every way a panel can differ from the settings, and what the page offers for it
        bgr, inv, mx, my = (bits >> k & 1 for k in range(4))
        bad += g.show(w, h, (1, bgr, inv, mx, my, 0), (0, 0, 0), "whole") != turned(want, w, h, mx, my, bgr, inv)
        bad += g.show(w, h, (1, bgr, inv, mx, my, 0), (0, bgr << 3 | mx << 6 | my << 7, inv), "whole") != want
    ok(bad == 0, "16 kinds of panel: set up wrongly they look as the page draws it, set up as answered they are right")
    red, blue = drawn(js["red240"], w, h), turned(drawn(js["red240"], w, h), w, h, 0, 0, 1, 0)
    a, b, c = (g.show(w, h, (1, 0, 0, 0, 0, 0), (0, 0, 0), "red", k) for k in (0, 1, 2))
    # F800 with its bytes swapped is 00F8: blue with a little green
    ok(a == red and b != red and b[3 * (160 * w + 120) + 2] > 180 and b[3 * (160 * w + 120)] == 0 and c == red, "the field changes its colour on an ST7789")
    ok(all(g.show(w, h, (0, 0, 0, 0, 0, 0), (0, 0, 0), "red", k) == red for k in (0, 1, 2)) and red != blue, "and stays red on an ILI9341")
    ok(not any(g.show(w, h, (1, 0, 0, 0, 0, 3), (0, 0, 0), "fields")) and g.show(w, h, (1, 0, 0, 0, 0, 3), (3, 0, 0), "fields") == drawn(js["fields240"], w, h), "another SPI mode: nothing to be seen until it is tried")
    refused = all(g.show(w, h, (1, 0, 0, 0, 0, 0), (0, 0, 0), n) is not None for n in ("tones", "cross"))
    ok(refused, "tones and cross are drawn; display commands that stay for good are refused")


def held_across(tmp):
    """the setting for a board held across: in the firmware (disp.c), on the page (page.js), and what is then on the glass"""
    g = Glass(tmp)
    with open(os.path.join(ROOT, "boards", "esp32", "board", "disp.c"), encoding="utf-8") as f:
        c = f.read()
    c = c[c.index("    bool mx = DEV_DISP_MIRROR_X"):]
    c = c[:c.index(";", c.index("uint8_t madctl")) + 1]
    with open(os.path.join(ROOT, "tools", "onboard", "page.js"), encoding="utf-8") as f:
        j = f.read()
    j = j[j.index("    let mx = d.mirror_x"):]
    j = j[:j.index("    const [w, h]")]
    w, h, bad = 240, 320, []
    for turn in (0, 90, 270):
        for mx, my in ((0, 0), (1, 0), (0, 1), (1, 1)):
            with open(os.path.join(tmp, "m.c"), "w") as f:
                f.write("#include <stdio.h>\n#include <stdint.h>\n#include <stdbool.h>\n#define DEV_DISP_BGR 1\n#define DEV_DISP_TURN %d\n#define DEV_DISP_MIRROR_X %d\n#define DEV_DISP_MIRROR_Y %d\nint main(void) {\n%s\nprintf(\"%%d\", madctl); }\n" % (turn, mx, my, c))
            subprocess.run(["gcc", "-o", os.path.join(tmp, "m"), os.path.join(tmp, "m.c")], check=True)
            m = int(subprocess.run([os.path.join(tmp, "m")], capture_output=True, text=True).stdout)
            js = "const d = {turn: %d, mirror_x: %s, mirror_y: %s}, across = d.turn !== 0;\n%s; console.log(8 | (across ? 32 : 0) | (mx ? 64 : 0) | (my ? 128 : 0))" % (turn, "ft"[mx] == "t" and "true" or "false", "ft"[my] == "t" and "true" or "false", j)
            k = int(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
            glass = g.show(w, h, (0, 1, 0, mx, my, 0), (0, m, 0), "rows")
            at = lambda x, y: (glass[3 * (y * w + x)] > 127, glass[3 * (y * w + x) + 1] > 127)      # right half?, lower half? of the picture
            top_left = {0: (0, 0), 90: (w - 1, 0), 270: (0, h - 1)}[turn]
            top_right = {0: (w - 1, 0), 90: (w - 1, h - 1), 270: (0, 0)}[turn]
            if m != k or at(*top_left) != (False, False) or at(*top_right) != (True, False):
                bad.append((turn, mx, my, m, k))
    ok(not bad, "held across: the firmware and the page set the same, and the picture stands upright, for every way a panel is built %s" % (bad or ""))


# ---- the page in Chrome, its serial port tied to QEMU ----------------------------------------------------------
MOCK = """<script>
window.sent = []; window.gone = false; window.finger = null;
class Port extends EventTarget {
  getInfo() { return {usbVendorId: 0x1A86, usbProductId: 0x7523}; }
  async open(o) {
    const me = {on: true}; this.now = me; this.baud = o.baudRate;
    this.readable = new ReadableStream({ async pull(c) { while (me.on) { const r = await (me.wait = fetch("/rx")); const b = new Uint8Array(await r.arrayBuffer()); if (b.length) { try { c.enqueue(b); } catch (e) {} return; } } } }, {highWaterMark: 0});
    this.writable = new WritableStream({ async write(b) { const s = new TextDecoder().decode(b); if (s[0] === "@") sent.push(s.trim()); await fetch("/tx", {method: "POST", body: b}); } });
  }
  async close() { this.now.on = false; await this.now.wait; this.readable = this.writable = null; }
  async setSignals(s) {
    sent.push("signals " + JSON.stringify(s));
    if ("dataTerminalReady" in s) this.dtr = s.dataTerminalReady;
    if ("requestToSend" in s && s.requestToSend !== this.rts) { this.rts = s.requestToSend; if (!this.rts) { const dl = this.dtr ? 1 : 0; if (window.resets || !dl) await fetch("/reset?" + (dl || !window.resets ? 1 : 0)); } }
  }
}
const P = new Port();
Object.defineProperty(navigator, "serial", {value: {requestPort: async () => P, getPorts: async () => [P], addEventListener() {}}, configurable: true});
</script>"""


class Emulator:
    """an ESP32 in QEMU; reset() starts it anew, with the boot strap held (the boot loader waits) or not (its flash runs)"""
    def __init__(self, q, tmp, fill=None):
        self.q, self.flash, self.p, self.c, self.waits, self.lock, self.damage = q, os.path.join(tmp, "flash.bin"), None, None, None, threading.Lock(), 0
        with open(self.flash, "wb") as f:
            f.write(fill or b"\xff" * (4 << 20))
        self.reset(True)

    def reset(self, waits):
        with self.lock:
            self.stop()
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
            s.close()
            self.p = subprocess.Popen([self.q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % self.flash, "-monitor", "none"] +
                                      (["-global", "driver=esp32.gpio,property=strap_mode,value=0x0f"] if waits else []) + ["-serial", "tcp:127.0.0.1:%d,server" % port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(100):
                try:
                    self.c = socket.create_connection(("127.0.0.1", port))
                    break
                except OSError:
                    time.sleep(0.1)
            self.c.settimeout(0.2)
            self.waits = waits
            if waits:
                time.sleep(2)

    def read(self):
        try:
            b = self.c.recv(65536)
        except OSError:                              # nothing yet, or just being reset
            return b""
        if self.damage and len(b) > 200:             # one byte wrong on the way
            self.damage -= 1
            b = b[:100] + bytes([b[100] ^ 1]) + b[101:]
        return b

    def stop(self):
        if self.p:
            self.c.close()
            self.p.terminate()
            self.p.wait()


def serve(body, emu):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _out(self, b, kind="application/octet-stream"):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/docs/onboard.html":
                return self._out(body, "text/html; charset=utf-8")
            if self.path == "/rx":
                return self._out(emu.read())
            if self.path.startswith("/reset?"):
                emu.reset(self.path[-1] == "1")
                return self._out(b"")
            if self.path.startswith(("/firmware/", "/docs/preview/")) and ".." not in self.path:
                with open(os.path.join(ROOT, *self.path.split("/")), "rb") as f:
                    return self._out(f.read())
            self.send_error(404)

        def do_POST(self):
            b = self.rfile.read(int(self.headers["Content-Length"]))
            if self.path == "/kept":
                emu.kept = b
            else:
                try:
                    emu.c.sendall(b)
                except OSError:
                    pass
            self._out(b"")
    http.server.ThreadingHTTPServer.handle_error = lambda *a: None       # a browser that goes away in the middle is no news
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def older_helper():
    """esptool-js brings Espressif's newer helper program for the RAM; it stops in QEMU, with esptool on the PC as well. The older one,
    which esptool on the PC uses by itself, runs there: the test takes it. The newer one is seen on real boards only."""
    import esptool
    with open(os.path.join(os.path.dirname(esptool.__file__), "targets", "stub_flasher", "1", "esp32.json"), encoding="utf-8") as f:
        j = f.read()
    return """tool.runStub = async () => {
      const j = %s, b = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
      for (const [d, a] of [[b(j.text), j.text_start], [b(j.data), j.data_start]]) { await tool.memBegin(d.length, Math.ceil(d.length / 0x1800), 0x1800, a); for (let i = 0; i * 0x1800 < d.length; i++) await tool.memBlock(d.slice(i * 0x1800, (i + 1) * 0x1800), i); }
      await tool.memFinish(j.entry); await line.read(3000); tool.IS_STUB = true; return tool.chip; };
    """ % j.strip()


def visit(q, change=lambda h: h, fill=None):
    """(page, everything to close, the emulator) of the onboarding page with an emulated board"""
    tmp = tempfile.mkdtemp()
    emu = Emulator(q, tmp, fill)
    first = open(emu.flash, "rb").read()
    html = change(onboard.page())
    for a, b in (('"baud":230400', '"baud":115200'), ('"speeds":[230400,115200]', '"speeds":[115200]'), ('this.about = await tool.main("default_reset");', older_helper() + 'this.about = await tool.main("default_reset");'), ('<script type="module">', MOCK + '<script type="module">')):
        assert html.count(a) == 1, a
        html = html.replace(a, b)
    s = serve(html.encode(), emu)
    page = chrome.Page("http://127.0.0.1:%d/docs/onboard.html" % s.server_address[1], 1000, 1000)

    def end():
        page.close()
        s.shutdown()
        emu.stop()
        same = open(emu.flash, "rb").read() == first
        shutil.rmtree(tmp, ignore_errors=True)
        return same
    page.wait("!!document.getElementById('go')")
    return page, end, emu


def at(page, key, secs=25):
    r = page.wait("document.getElementById('card').dataset.ask === %s" % json.dumps(key), secs)
    if not r:
        print("      the page is at: %s | %s" % (page.ask("document.getElementById('card').dataset.ask"), page.ask("document.getElementById('card').textContent")))
    return r


def say(page, value):
    page.ask("document.querySelector('[data-answer=\"%s\"]').click()" % value)


def as_board(i):
    """the emulator has no wires: its pins are given out as those of the board"""
    pins = next(b for b in onboard.boards() if b["id"] == i)["marks"]["pins"]

    def f(h):
        a = "const marks = await b.marks(), list"
        assert h.count(a) == 2                           # the questions, and "show it on your board"
        return h.replace(a, "const marks = {...await b.marks(), pins: %s}, list" % json.dumps(pins))
    return f


def walk(page, answers):
    page.ask("document.getElementById('go').click()")
    for key, value in answers:
        if not at(page, key, 90 if key in ("found", "known") else 25):
            return False
        if value is not None:
            say(page, value)
    return True


def in_chrome(q):
    page, end, emu = visit(q)
    page.ask("document.getElementById('go').click()")
    ok(at(page, "foreign", 90) and "GPIO" in page.ask("document.getElementById('card').textContent"), "a board whose wiring we do not know: said so, by the real pins of the emulator")
    ok(not page.ask("sent.some(x => x[0] === '@')"), "and not one pin of it was driven")
    page.ask("(() => { const i = document.getElementById('my_share_name'); i.value = 'My & board'; i.oninput(); })()")
    x = json.loads(page.ask("JSON.stringify({text: document.getElementById('facts').textContent, url: document.getElementById('give').href})"))
    body = urllib.parse.parse_qs(urllib.parse.urlparse(x["url"]).query)
    ok(x["text"].startswith("Board: My & board\n") and "Pins: 0:" in x["text"] and "Chip: esp32" in x["text"] and x["text"] in body["body"][0] and "CC0" in body["body"][0] and body["title"] == ["New board: My & board"]
       and x["url"].startswith("https://github.com/artkeller/Target-XS/issues/new?"), "its data may be given to us: what stands there is what goes into the message, and nothing is sent from here")
    ok(not re.search(r"(?:[0-9A-Fa-f]{2}[:-]?){6}", x["text"].split("Pins:")[0]) and "mac" not in x["url"].lower(), "no MAC address is in it")
    page.ask("document.querySelector('#share .clear').click()")
    ok(page.ask("document.getElementById('my_share_name').value") == "", "the cross empties the field")
    ok(end(), "its flash is as before")

    # the Yellow Board as the community describes one batch: colours the other way round, inverted, mirrored, SPI mode 3
    page, end, emu = visit(q, as_board("cyd2usb"))
    r = walk(page, [("found", "go"), ("blink", "yes"), ("see", "no"), ("now", "yes"), ("same", "no"), ("ground", "white"), ("colour", "blue"), ("letter", "11"), ("same", "yes"), ("still", "st7789"), ("nicer", "1")])
    page.wait("sent.some(x => / reg E1 /.test(x))", 20)
    say(page, "ok")
    r = r and at(page, "pale")
    say(page, "ends")
    r = r and at(page, "tap")
    say(page, "no")
    r = r and at(page, "lamp") and page.wait("sent.some(x => / lamp 0 0 1 /.test(x))", 20)
    say(page, "yes")
    r = r and at(page, "done")
    x = json.loads(page.ask("document.getElementById('card').dataset.result") or "{}")
    ok(r and x.get("display") == {"spi_mode": 3, "khz_seen": 20000, "color_order": "rgb", "invert": True, "mirror_x": False, "mirror_y": True}, "the long way: every answer leads to its setting (%s)" % x.get("display"))
    ok(x.get("seen") == {"light": True, "picture": True, "controller": "st7789", "look": "tuned", "pale": "ends", "touch": False, "led": "yes"} and x.get("board") == "cyd2usb", "and the result says what was seen")
    ok(not page.ask("!!document.getElementById('toapp')"), "a display our image is not for: no app is offered")
    ok(x and "mac" not in json.dumps(x).lower() and page.ask("sent[sent.length - 1]").startswith("signals"), "no MAC in it, and the board is reset at the end")
    ok(end(), "the flash is as before")

    page, end, emu = visit(q, as_board("cyd2usb"))
    r = walk(page, [("found", "go"), ("blink", "yes"), ("see", "yes"), ("same", "yes"), ("still", "other"), ("nicer", "ok"), ("pale", "sides"), ("tap", "no"), ("lamp", "colours"), ("done", None)])
    ok(r and page.ask("!!document.getElementById('toapp')"), "the short way: nine answers, and an app may follow")
    ok("upright" in page.ask("document.getElementById('card').textContent"), "and how this one is best held")
    page.ask("document.getElementById('lang').click()")
    ok(page.ask("document.querySelector('h1').textContent").startswith("Fertig"), "in German as well")
    end()

    page, end, emu = visit(q, as_board("cyd2usb"))
    ok(walk(page, [("found", "go"), ("blink", "yes"), ("see", "no")] + [("now", "no")] * 1) and page.wait("document.querySelector('p').textContent.includes('3 of 4')", 20), "nothing to be seen: the next setting")
    say(page, "no")
    page.wait("document.querySelector('p').textContent.includes('4 of 4')", 20)
    say(page, "no")
    ok(at(page, "nopicture") and json.loads(page.ask("document.getElementById('card').dataset.result"))["display"] is None, "and when none brings a picture: the end, no guess")
    end()

    page, end, emu = visit(q, as_board("fnk0114s"))
    ok(walk(page, [("known", "go"), ("blink", "yes"), ("see", "yes"), ("same", "yes"), ("pale", "none"), ("tap", None)]), "a board we know, its touch on the lines of the display")
    n = page.ask("sent.length")
    time.sleep(1)
    ok(page.ask("sent.length") > n + 3, "and the touch panel is read all the while")
    page.ask("P.dispatchEvent(new Event('disconnect'))")
    ok(at(page, "lost"), "the cable pulled out: said in words")
    end()


def teaser(q):
    """show it on your board: the picture arrives, damaged pieces go again, and the flash is neither read nor written"""
    page, end, emu = visit(q, as_board("cyd2usb"))
    page.ask("location.hash = '#show'")
    r = page.wait("!!document.getElementById('prove')")
    text = page.ask("document.getElementById('card').textContent")
    ok(r and "black hole" in text and "Cheap Yellow Display" in text, "it says what it does before it does it, and for which boards")
    page.ask("(() => { const f = window.fetch; let n = 0; window.fetch = (u, o) => { if (u === '/tx' && sent.some(x => / img /.test(x)) && o.body.length > 4000 && ++n === 2) { const b = o.body.slice(); b[100] ^= 1; o = {...o, body: b}; } if (u === '/tx') window.raw = (window.raw || []).concat([[...o.body.slice(0, 3)]]); return f(u, o); }; })()")
    page.ask("document.getElementById('go').click()")
    r = at(page, "shown", 120)
    n = page.ask("sent.filter(x => / img /.test(x)).map(x => x.split(' ').slice(2, 4).join(' '))")
    ok(r and n[0] == "0 12" and n[-1] == "228 12" and len(n) == 21 and n[1] == n[2], "the picture, 320 x 240, went over in pieces, a damaged one twice (%d)" % len(n))
    ok(page.ask("sent.some(x => / disp 0 20000 232 0 320 240 /.test(x))"), "for a board held across")
    page.ask("window.resets = 1")
    say(page, "yes")
    ok(at(page, "back", 30) and "gone" in page.ask("document.getElementById('card').textContent") and not page.ask("!!document.getElementById('proof')"), "and it is gone again")
    # what the boot loader was told: a frame begins C0 00 <command>. 05 06 07 memory, 08 hello, 0A a register of the chip, 0F the speed, 14 which chip it is
    told = {x[2] for x in page.ask("raw") if x[:2] == [0xC0, 0]}
    ok({5, 6, 7, 8} <= told <= {5, 6, 7, 8, 10, 15, 20}, "the boot loader got no command that reads or writes a flash, not even one that asks who it is: %s" % sorted(told))
    ok(end(), "the flash is as before")

    page, end, emu = visit(q, as_board("cyd2usb"), bytes(range(256)) * (4 << 12))
    page.ask("location.hash = '#show'")
    page.wait("!!document.getElementById('prove')")
    page.ask("window.resets = 1; document.getElementById('prove').click(); document.getElementById('go').click()")
    r = at(page, "shown", 200)
    say(page, "no")
    import hashlib
    want = hashlib.md5(bytes(range(256)) * (4 << 12)).hexdigest()
    ok(r and at(page, "back", 120) and page.ask("document.getElementById('proof').textContent").count(want) == 1, "with proof: the chip works out its checksum before and after, the true one")
    ok(page.ask("document.getElementById('tolook').textContent").startswith("To the display"), "a picture that looks wrong leads to the display test")
    page.ask("document.getElementById('tolook').click()")
    ok(at(page, "start") and not page.ask("!!document.getElementById('prove')"), "which is the page's usual beginning")
    ok(end(), "the flash is as before")


def write(q):
    """the whole way: keep the factory software, write an app, hear it"""
    fw = os.path.join(ROOT, "firmware", "smoketest_fnk0114b_P1V1R20.bin")
    old = bytearray(b"\xff" * (4 << 20))                 # a factory flash: something in places, most of it empty
    old[0x1000:0x9000] = os.urandom(0x8000)
    old[0x10000:0x40000] = os.urandom(0x30000)
    old[0x3FFF00:] = bytes(range(256))
    page, end, emu = visit(q, as_board("fnk0114b"), bytes(old))
    page.ask("window.resets = 1; document.getElementById('go').click()")
    r = at(page, "known", 90)
    say(page, "skip")
    ok(r and at(page, "keep", 60), "a board we know goes on at once; first its software is kept")
    emu.damage = 1
    say(page, "read")
    r = at(page, "save", 200)
    ok(r and page.ask("document.getElementById('goon').disabled"), "read out, one piece damaged on the way; no going on before it is saved")
    page.ask("(async () => { const a = document.getElementById('save'); await fetch('/kept', {method: 'POST', body: await (await fetch(a.href)).blob()}); a.addEventListener('click', e => e.preventDefault()); a.click(); })()")
    page.wait("!document.getElementById('goon').disabled")
    z = zipfile.ZipFile(io.BytesIO(emu.kept))
    names = sorted(z.namelist())
    ok(z.testzip() is None and len(names) == 3 and z.read(names[0]) == bytes(old), "the backup holds the flash byte for byte, in a sound ZIP")
    tmp = tempfile.mkdtemp()
    z.extractall(tmp)
    x = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "factory.py"), "list"], capture_output=True, text=True, env=dict(os.environ, TGXS_BACKUPS=tmp))
    ok("ok" in x.stdout and "1970" not in x.stdout and "no backups" not in x.stdout, "factory list knows it: %s" % x.stdout.strip())
    shutil.rmtree(tmp)
    page.ask("document.getElementById('goon').click()")
    r = at(page, "which") and page.wait("[...document.querySelectorAll('.pic img')].length === 2 && [...document.querySelectorAll('.pic img')].every(i => i.naturalWidth > 100)")
    ok(r, "two apps to choose from, with their pictures")
    say(page, "1")
    r = at(page, "refused", 200)
    ok(r and "ST7789" in page.ask("document.getElementById('card').textContent"), "written and started; without a display there the app's own check stops it, and the page says why")
    with open(fw, "rb") as f:
        img = f.read()
    with open(emu.flash, "rb") as f:
        now = f.read()
    ok(now[0x1000:0x9000] == img[:0x8000] and now[0x10000:0x1000 + len(img)] == img[0xF000:] and now[0x3FFF00:] == bytes(range(256)), "the image is in the flash byte for byte, the rest as before")
    # a second app: what the first one keeps in its NVS stays
    emu.stop()
    emu.p = None
    with open(emu.flash, "r+b") as f:
        f.seek(0x9000)
        f.write(b"\x5a" * 64)
    page.ask("document.getElementById('another').click()")
    ok(at(page, "ours", 60) and "P1V1R20" in page.ask("document.getElementById('card').textContent"), "an app of ours is on it: nothing new to keep")
    say(page, "skip")
    at(page, "which")
    say(page, "0")
    ok(at(page, "refused", 200), "another app")
    emu.stop()
    emu.p = None
    with open(emu.flash, "rb") as f:
        f.seek(0x9000)
        ok(f.read(64) == b"\x5a" * 64, "the settings on the board stayed")
    end()

    # an image that was changed: not written
    page, end, emu = visit(q, lambda h: as_board("fnk0114b")(h).replace('"sha256":"', '"sha256":"0', 2), bytes(old))
    page.ask("window.resets = 1; document.getElementById('go').click()")
    at(page, "known", 90)
    say(page, "skip")
    at(page, "keep", 60)
    page.ask("HTMLInputElement.prototype.click = function () { const d = new DataTransfer(); d.items.add(new File([window.file], 'x.bin')); this.files = d.files; this.onchange(); }; window.file = new Uint8Array(4 << 20)")
    say(page, "have")
    ok(at(page, "notsame", 60), "a file that is not of this board is not taken for its backup")
    import base64
    page.ask("window.file = Uint8Array.from({length: 4 << 20}, () => 255)")
    for a in (0x1000, 0x10000, 0x3F0000):                 # the parts that are not empty
        for k in range(a, a + {0x1000: 0x8000, 0x10000: 0x30000, 0x3F0000: 0x10000}[a], 0x8000):
            page.ask("window.file.set(Uint8Array.from(atob('%s'), c => c.charCodeAt(0)), %d)" % (base64.b64encode(bytes(old[k:k + 0x8000])).decode(), k))
    say(page, "have")
    r = at(page, "which", 60)
    ok(r, "its own is, by the MD5 the chip works out")
    say(page, "0")
    ok(at(page, "noimage", 30), "an image that is not the one of this release: not written")
    ok(end(), "and the flash is as before")


def words():
    """the line that sets the clock, as tools/clocklink.py writes it"""
    import clocklink
    d = clocklink.db()
    code = """
import fs from "node:fs";
const s = fs.readFileSync(process.argv[1], "utf8"), DATA = {tz: JSON.parse(fs.readFileSync(process.argv[2], "utf8"))};
const cut = (a, b) => s.slice(s.indexOf(a), s.indexOf(b, s.indexOf(a)));
const f = new Function("DATA", cut("function crc", "// ---- the flash") + cut("function timeLine", "\\n\\n//") + cut("function md5", "const hex") + "const hex = b => Array.from(b, x => x.toString(16).padStart(2, '0')).join('');" + "; return [Object.keys(DATA.tz.zones).map(z => timeLine(1800000000, z, 'pc')), [0, 1, 55, 56, 64, 65536].map(n => md5(new Uint8Array(n).fill(7)))];");
console.log(JSON.stringify(f(DATA)));
"""
    p = subprocess.run(["node", "--input-type=module", "-e", code.replace("\\\\", "\\"), os.path.join(ROOT, "tools", "onboard", "page.js"), os.path.join(ROOT, "catalog", "timezones.json")], capture_output=True, text=True)
    if p.returncode:
        print(p.stderr[:600])
        return ok(False, "the page's own functions run in node")
    lines, sums = json.loads(p.stdout)
    import hashlib
    ok(lines == [clocklink.line(1800000000, z, "pc") for z in d["zones"]], "the line that sets the clock is that of factory settime, for all %d time zones" % len(lines))
    ok(sums == [hashlib.md5(b"\x07" * n).hexdigest() for n in (0, 1, 55, 56, 64, 65536)], "MD5 as everybody works it out")


HEAR = """
import fs from "node:fs";
const s = fs.readFileSync(process.argv[1], "utf8"), DATA = {tz: JSON.parse(fs.readFileSync(process.argv[2], "utf8"))}, told = [];
const cut = (a, b) => s.slice(s.indexOf(a), s.indexOf(b, s.indexOf(a)));
const f = new Function("DATA", "const sleep = ms => new Promise(r => setTimeout(r, ms));" + cut("function crc", "// ---- the flash") + cut("async function hear", "// ---- which board") + "return hear;")(DATA);
function port(first, answers) {
  let c; const enc = new TextEncoder(), dec = new TextDecoder(), put = x => setTimeout(() => { try { c.enqueue(enc.encode(x)); } catch (e) {} }, 20);
  return { async open() { this.readable = new ReadableStream({start(x) { c = x; }}); this.writable = new WritableStream({write(b) { const l = dec.decode(b).trim(); told.push(l); if (answers && l === "clock?") put("TGXS clock: board=x rtc=none\\r\\n"); if (answers && l.startsWith("settime")) put("TGXS settime: ok rtc=none utc=1\\r\\n"); }}); put(first.slice(0, 9)); put(first.slice(9)); }, async close() {} };
}
const good = await f(port("I (90) board check passed: cyd2usb\\r\\n", true), {}, () => told.push("tell")), bad = await f(port("board check failed: GPIO 27 not pulled up - nothing is driven\\r\\n", false), {}, () => {});
console.log(JSON.stringify([good, bad, told])); process.exit(0);
"""


def hears():
    p = subprocess.run(["node", "--input-type=module", "-e", HEAR.replace("\\\\", "\\"), os.path.join(ROOT, "tools", "onboard", "page.js"), os.path.join(ROOT, "catalog", "timezones.json")], capture_output=True, text=True, timeout=60)
    if p.returncode:
        print(p.stderr[:600])
        return ok(False, "the page's console functions run in node")
    good, bad, told = json.loads(p.stdout)
    ok(good["check"] == "passed" and good["clock"] and told[0] == "tell" and "clock?" in told and told[-1].startswith("settime "), "the running app: its board check passed, then its clock is set")
    ok(bad["check"] == "failed" and bad["why"] == "GPIO 27 not pulled up", "and a check that failed is told with its reason")


def main():
    tx = yaml.safe_load(open(os.path.join(ROOT, "tools", "onboard", "data.yaml"), encoding="utf-8"))["text"]
    js = open(os.path.join(ROOT, "tools", "onboard", "page.js"), encoding="utf-8").read()
    ok(all(set(v) == {"en", "de"} and all(isinstance(x, str) and x for x in v.values()) for v in tx.values()), "every sentence in English and German")
    lost = [k for k in tx if '"%s"' % k.removesuffix("_more") not in js and not k.startswith(("look_", "app_", "hold_"))]
    ok(not lost, "no sentence without a use %s" % lost)
    with open(onboard.PAGE, encoding="utf-8") as f:
        s = f.read()
    ok(s == onboard.page(), "docs/onboard.html is made of the sources as they are")
    ids = [b["id"] for b in onboard.boards()]
    ok("cyd2usb" in ids and "fnk0114b" in ids and "fnk0114s" in ids, "boards on the page: %s" % ", ".join(ids))
    tmp = tempfile.mkdtemp()
    if shutil.which("gcc") and shutil.which("node"):
        pictures(tmp)
        held_across(tmp)
        words()
        hears()
    else:
        print("skip  pictures: gcc and node are needed")
    shutil.rmtree(tmp, ignore_errors=True)
    q = os.environ.get("QEMU_XTENSA") or shutil.which("qemu-system-xtensa")
    if q and chrome.find():
        for name, f in (("chrome", in_chrome), ("teaser", teaser), ("write", write)):
            if not [a for a in sys.argv[1:] if a.startswith("--")] or "--" + name in sys.argv:
                f(q)
    else:
        print("skip  the page in Chrome: Chrome and QEMU are needed")
    print("test_onboard: %d FAIL" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
