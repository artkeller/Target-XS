#!/usr/bin/env python3
# Target-XS - test: added parts (options), the battery's tendency, the hardware directory
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import copy
import glob
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import tgxs  # noqa: E402

FAILS = []
# esptool 5 and 4 name the same thing differently
MERGE = ["merge-bin", "--pad-to-size"] if subprocess.run(["python", "-c", "import esptool; print(esptool.__version__)"], capture_output=True, text=True).stdout[:2] != "4." else ["merge_bin", "--fill-flash-size"]


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


C = r'''
#include <stdio.h>
#include <stdlib.h>
#include "options.h"
#include "battery_trend.h"
#include "devboards_opt.h"
static int g_at, g_val, g_n; static uint8_t g_asked[128];
static bool rd(uint8_t a, uint8_t reg, uint16_t* v) { (void)reg; g_asked[g_n++] = a; if (a != g_at) return false; *v = (uint16_t)g_val; return true; }
static void run(const char* what, int b, int at, int val) {
    opt_profile_t p; char l[200]; g_at = at; g_val = val; g_n = 0;
    opt_check(OPT_PARTS, OPT_PARTS_N, &DG_OPTIONS[b], rd, &p);
    opt_line(&p, NAMES[b], l, sizeof l);
    printf("%s|%s|%d|", what, l, opt_find(&p, "max17048") != 0);
    for (int i = 0; i < g_n; i++) printf("%02X ", g_asked[i]);
    printf("\n");
}
static float noise(float mv) { return ((rand() % 2001) - 1000) / 1000.0f * mv; }
static int count(float slope, float nz, int n, trend_t want) {      // of 1000 curves: how many are judged so
    int k = 0;
    for (int r = 0; r < 1000; r++) {
        tr_t t = {0}; float s, b;
        for (int i = 0; i < n; i++) tr_add(&t, 3850 + slope * i * TR_STEP_S / 3600 + noise(nz));
        k += tr_judge(&t, &s, &b) == want;
    }
    return k;
}
int main(void) {
    for (int b = 0; b < N_NAMES; b++) { run("nobody", b, 0, 0); run("part", b, 0x36, 0x0012); run("translated", b, 0x76, 0x0011); run("stranger", b, 0x36, 0x1234); }
    char s[24]; opt_profile_t p; g_at = 0x36; g_val = 0x12;
    opt_check(OPT_PARTS, OPT_PARTS_N, &DG_OPTIONS[WS28B], rd, &p);
    int k = opt_line(&p, "a-very-long-board-name-indeed", s, sizeof s);
    printf("short %d %d\n", k >= (int)sizeof s, s[23] == 0);
    srand(1);
    printf("trend %d %d %d %d %d\n", count(-60, 1, TR_N, TR_FALLING), count(60, 1, TR_N, TR_RISING), count(0, 1, TR_N, TR_STEADY), count(-60, 1, TR_FIRST - 1, TR_MEASURING), count(0, 1, TR_N, TR_FALLING) + count(0, 1, TR_N, TR_RISING));
    tr_t t = {0}; float sl, bl;
    for (int i = 0; i < 500; i++) tr_add(&t, 3850 - 30.0f * i * TR_STEP_S / 3600);
    tr_judge(&t, &sl, &bl);
    printf("slope %.1f %d\n", (double)sl, t.n);
    printf("gauge %d %d %d %d\n", max17048_mv(49536), max17048_soc(0x4080), max17048_rate((uint16_t)-40), max17048_rate(40));
    return 0;
}
'''


def host():
    raws = tgxs.raw_all()
    ds = [tgxs.resolve(i, raws) for i in sorted(raws)]
    ids = [d["id"] for d in ds]
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc:
        print("skip  no C compiler on this host")
        return
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "devboards_opt.h"), "w") as f:
            f.write("\n".join(tgxs.options_c(ds, False)) + "\nstatic const char* const NAMES[] = {%s};\n#define N_NAMES %d\n#define WS28B %d\n"
                    % (", ".join('"%s"' % i for i in ids), len(ids), ids.index("ws28b")))
        with open(os.path.join(tmp, "t.c"), "w") as f:
            f.write(C)
        L = os.path.join(ROOT, "boards", "esp32")
        exe = os.path.join(tmp, "t")
        subprocess.check_call([gcc, "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-I", tmp, "-I", os.path.join(L, "options", "include"),
                               "-I", os.path.join(L, "battery", "include"), os.path.join(tmp, "t.c"), os.path.join(L, "options", "options.c"), "-lm", "-o", exe])
        r = subprocess.run([exe], capture_output=True, text=True)
        out = r.stdout.splitlines()
        ok(r.returncode == 0, "no memory fault in the boards' code %s" % r.stderr[:300])
    finally:
        shutil.rmtree(tmp)
    got, asked = {}, {i: set() for i in ids}
    for x in out[:4 * len(ids)]:
        what, line, found, addrs = x.split("|")
        b = line.split("board=")[1].split()[0]
        got[(b, what)] = (line.split("max17048=")[1], found)
        asked[b] |= {int(a, 16) for a in addrs.split()}
    ok(got[("ws28b", "nobody")] == ("no_answer", "0") and got[("ws28b", "part")] == ("found@0x36", "1"), "ws28b: nobody, then the gauge at 0x36")
    ok(got[("ws28b", "stranger")] == ("other@0x36", "0"), "ws28b: a stranger at 0x36 is not taken for the gauge")
    ok(got[("ws43b", "part")] == ("no_answer", "0") and got[("ws43b", "translated")] == ("found@0x76", "1"), "ws43b: 0x36 is never asked; behind a translator the gauge is found at 0x76")
    ok(got[("fnk0114b", "part")] == ("no_port", "0") and not asked["fnk0114b"],
       "Freenove 2.8: no I2C, and nothing is asked")
    ok(got[("fnk0114s", "nobody")] == ("no_answer", "0") and got[("fnk0114s", "part")] == ("found@0x36", "1"), "Freenove 4.0: looked for at 0x36 (plug P4) and found")
    bad = {d["id"]: ["0x%02X" % a for a in asked[d["id"]] & tgxs.taken(d)] for d in ds}
    ok(not any(bad.values()) and asked["ws43b"] == {0x76, 0x56, 0x46}, "an address a board uses is never asked: %s" % {k: sorted("0x%02X" % a for a in v) for k, v in asked.items() if v})
    rest = out[4 * len(ids):]
    ok(rest[0] == "short 1 1", "a line longer than the buffer is cut, not overrun")
    n = [int(x) for x in rest[1].split()[1:]]
    ok(n[0] >= 990 and n[1] >= 990 and n[2] >= 950 and n[3] == 1000 and n[4] <= 20,
       "tendency, 1000 simulated curves each, 1 mV noise: falling %d, rising %d, steady %d, too early %d; false alarms %d of 2000" % tuple(n))
    ok(rest[2] == "slope -30.0 60", "a straight 30 mV per hour is measured as such, over the last 60 values: %s" % rest[2])
    ok(rest[3] == "gauge 3870 65 -83 83", "MAX17048 registers as values: %s" % rest[3])


def spoken():
    """what 'factory options' says: the board and its I2C first, and never less than our own data knows"""
    import contextlib
    import io
    import factory

    def said(line):
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            old = factory._options_report(line)
        return old, b.getvalue()
    old, t = said("board=fnk0114s max17048=port_unknown")
    ok(old and "Display 4.0" in t and "SDA GPIO32, SCL GPIO25, at: P4" in t and "factory flash" in t and "not known yet" not in t, "4.0 with older firmware: board and port named, and what to do")
    old, t = said("board=fnk0114b max17048=no_port")
    ok(not old and "Display 2.8" in t and "none on this board" in t and "not possible" in t, "2.8: named, and no I2C stated")
    old, t = said("board=ws43b max17048=no_answer")
    ok(not old and "ws43b" in t and "SDA GPIO8, SCL GPIO9" in t and "terminal block" in t, "4.3B: named, with its terminals")
    old, t = said("board=stranger max17048=no_port")
    ok(not old and "stranger" in t, "a board we do not know is named by its id")


def catalog():
    raws = tgxs.raw_all()
    o = tgxs.options()[0]
    w = {i: tgxs.option_words(o, tgxs.resolve(i, raws)) for i in raws}
    ok(w["ws28b"] == "yes, at 0x36" and "translator" in w["ws43b"] and w["fnk0114b"].startswith("no:") and w["fnk0114s"] == "yes, at 0x36", "which board takes the gauge: %s" % w)

    def errs(dev, change):
        d = copy.deepcopy(tgxs.resolve(dev, raws))
        change(d)
        return tgxs.check_one(d, raws)
    ok(any("missing" in e for e in errs("ws28b", lambda d: d["i2c_port"]["taken"].remove(0x51))), "a part of the board that is not in the list of taken addresses is refused")
    ok(any("connector family" in e for e in errs("ws28b", lambda d: d["connectors"][0].__setitem__("family", "jst125"))), "an unknown plug is refused")
    ok(any("used twice" in e for e in errs("ws28b", lambda d: d["battery"].__setitem__("pin", d["i2c"]["sda"]))), "the battery input is a pin like any other")
    ok(any("needs pin and factor" in e for e in errs("ws28b", lambda d: d["battery"].pop("factor"))), "a battery input without its divider is refused")
    ids = set(raws)
    pl = tgxs.planned()
    ok(len(pl) == 5 and not {p["id"] for p in pl} & ids, "planned boards: %s - not among the boards that are built" % ", ".join(p["id"] for p in pl))
    path = os.path.join(ROOT, "docs", "HARDWARE.md")
    before = open(path, encoding="utf-8").read()
    tgxs.hardware()
    now = open(path, encoding="utf-8").read()
    ok(before == now, "docs/HARDWARE.md is up to date")
    ok(all("### `%s`" % i in now for i in ids) and all(p["name"] in now for p in pl), "the directory has every board and every planned one")


def emulator():
    q = os.environ.get("QEMU_XTENSA") or shutil.which("qemu-system-xtensa")
    py = os.environ.get("FACTORY_PYTHON", sys.executable)
    q = (glob.glob(q) or [None])[0] if q else None
    if not q or not shutil.which("idf.py") or subprocess.run([py, "-c", "import esptool, tzlocal"], capture_output=True).returncode:
        print("skip  emulator part: needs idf.py on the PATH, ESP-IDF's QEMU, esptool and tzlocal")
        return
    import re
    import socket
    import time
    tmp = tempfile.mkdtemp()
    raws = tgxs.raw_all()
    with open(os.path.join(tmp, "devoptions.h"), "w") as f:
        f.write("#pragma once\n" + "\n".join(tgxs.options_c([tgxs.resolve("ws28b", raws)], True)) + "\n")
    r = subprocess.run(["idf.py", "-C", os.path.join(HERE, "options_app"), "-B", os.path.join(tmp, "b"), "-D", "SDKCONFIG=" + os.path.join(tmp, "sdkconfig"),
                        "-D", "GEN=" + tmp, "build"], capture_output=True, text=True)
    if r.returncode:
        ok(False, "the test app builds: %s" % (r.stdout + r.stderr)[-1500:])
        return
    flash = os.path.join(tmp, "flash.bin")
    subprocess.check_call(["python", "-m", "esptool", "--chip", "esp32", *MERGE, "4MB", "-o", flash, "@flash_args"],
                          cwd=os.path.join(tmp, "b"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def start(args, wait=4):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        p = subprocess.Popen([q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash, "-monitor", "none",
                              "-serial", "tcp:127.0.0.1:%d,server,nowait" % port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(wait)
        out = []
        for a in args:
            r = subprocess.run([py, os.path.join(ROOT, "tools", "factory.py")] + a + ["--port", "socket://127.0.0.1:%d" % port], capture_output=True, text=True, timeout=60)
            out.append((r.returncode, r.stdout + r.stderr))
            time.sleep(0.5)
        p.terminate()
        p.wait()
        return out

    a = start([["log", "--seconds", "4"], ["options"], ["log", "--seconds", "6"], ["settime"]])
    ok("profile none" in a[0][1] and "bus reads 0" in a[0][1] and "BAT" not in a[0][1], "first start: no profile, and the bus is not searched")
    ok(a[1][0] == 0 and "MAX17048 battery gauge: found at 0x36" in a[1][1], "factory options: the stand-in gauge is found")
    ok("BAT 3.87 V 65% -8.3%/h" in a[2][1], "from then on its values are shown")
    ok(a[3][0] == 0 and "clock set" in a[3][1], "settime works beside it")
    b = start([["log", "--seconds", "6"]])
    ok("profile max17048=found@0x36" in b[0][1] and "BAT 3.87 V 65%" in b[0][1], "second start: the profile is still there, the gauge is used without a search")
    m = re.findall(r"stack=(\d+)", start([["options"], ["-v", "settime"]])[1][1])
    ok(m and int(m[-1]) >= 1024, "clock task after the search: %s of 4096 bytes of its stack never used" % (m and m[-1]))
    c = start([["log", "--seconds", "4"], ["options"]])
    ok(c[1][0] == 0 and "no answer - not there, or without a battery" in c[1][1], "fourth start, battery taken off: no answer, said as what it is")
    shutil.rmtree(tmp)


def main():
    host()
    spoken()
    catalog()
    emulator()
    print("test_options: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
