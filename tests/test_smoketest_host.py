#!/usr/bin/env python3
# Target-XS - host tests of Smoketest parts that need no board: panel identity matching, the font
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
MAIN = os.path.join(ROOT, "boards", "esp32", "devguard", "include")
FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


C = r'''
#include <stdio.h>
#include "panel_match.h"
static int t(const unsigned char* rx, int n, const unsigned char* w) { return panel_match(rx, n, w, 3); }
int main(void) {
    const unsigned char st7789[3] = {0x85, 0x85, 0x52}, st7796[3] = {0x00, 0x77, 0x96};
    const unsigned char a[5] = {0x00, 0x85, 0x85, 0x52, 0x00};          /* dummy byte */
    const unsigned char b[5] = {0x42, 0xC2, 0xA9, 0x00, 0x00};          /* dummy bit: 85 85 52 shifted right by 1 */
    const unsigned char c[5] = {0x00, 0x00, 0x77, 0x96, 0x00};          /* ST7796 with dummy byte */
    const unsigned char z[5] = {0, 0, 0, 0, 0}, f[5] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
    printf("%d %d %d %d %d %d %d\n", t(a, 5, st7789), t(b, 5, st7789), t(c, 5, st7796), t(z, 5, st7789),
           t(f, 5, st7789), t(z, 5, st7796), t(a, 5, st7796));
    return 0;
}
'''


ZONE_C = r'''
#include <stdio.h>
#include "rtc_zone.h"
static void p(unsigned char b) { char l[24], s[12]; rtc_zone_text(b, l, sizeof l); rtc_zone_short(b, s, sizeof s); printf("%02X %s %s\n", b, l, s); }
int main(void) {
    p(rtc_zone_byte(1, 0)); p(rtc_zone_byte(0, 60)); p(rtc_zone_byte(0, 120)); p(rtc_zone_byte(0, 345));
    p(rtc_zone_byte(0, -660)); p(rtc_zone_byte(0, 840)); p(0x00); p(0x51);
    return 0;
}
'''


def main():
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc:
        print("skip  no C compiler on this host")
    else:
        tmp = tempfile.mkdtemp()
        try:
            src = os.path.join(tmp, "t.c")
            open(src, "w").write(C)
            exe = os.path.join(tmp, "t")
            subprocess.check_call([gcc, "-Wall", "-Werror", "-I", MAIN, src, "-o", exe])
            got = subprocess.check_output([exe], text=True).split()
            ok(got == ["1", "1", "1", "0", "0", "0", "0"], "panel identity: dummy byte, dummy bit, ST7796, no reply refused (%s)" % got)
            # which time the RTC holds: the zone byte, there and back
            src = os.path.join(tmp, "z.c")
            open(src, "w").write(ZONE_C)
            exe = os.path.join(tmp, "z")
            subprocess.check_call([gcc, "-Wall", "-Werror", "-I", MAIN, src, "-o", exe])
            got = subprocess.check_output([exe], text=True).strip().splitlines()
            want = ["C0 UTC UTC", "84 local UTC+01:00 +01:00", "88 local UTC+02:00 +02:00", "97 local UTC+05:45 +05:45",
                    "D4 local UTC-11:00 -11:00", "B8 local UTC+14:00 +14:00", "00 zone not known zone?", "51 zone not known zone?"]
            ok(got == want, "RTC zone byte: UTC, local offsets (also 45 minutes and negative), unknown (%s)" % got)
        finally:
            shutil.rmtree(tmp)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import factory
        ok(factory._time_cmd(True, 1766686800) == "time 1766686800 utc\n", "factory: --utc sends 'time <s> utc'")
        ok(re.match(r"^time 1766686800 -?\d+\n$", factory._time_cmd(False, 1766686800)) is not None,
           "factory: default sends the PC's offset in minutes")
        # an analyzer of the predecessor ESP32-DeviceDB still on a board: its DEVDB lines are read as TGXS lines
        import socket, threading
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]

        def board():
            c, _ = srv.accept()
            c.sendall(b"DEVDB board ws28b: passed\nDEVDB result: ws28b\nDEVDB stack: 6000 of 8192 bytes never used\n")
            c.recv(64)                                   # the time
            c.sendall(b"DEVDB rtc: set 2026-12-25 20:00:00 local UTC+01:00\n")
            done.wait(10)                                # open until the session has read it all
            c.close()
        done = threading.Event()
        threading.Thread(target=board, daemon=True).start()
        res = factory._analyzer_session("socket://127.0.0.1:%d" % port, max_s=10)
        done.set()
        srv.close()
        ok(res[0] == "ws28b" and res[1] == {"ws28b": "passed"} and res[3].startswith("set 2026-12-25") and res[4].startswith("6000"),
           "factory reads an old analyzer's DEVDB lines as well (%s)" % (res,))
    except ImportError as e:
        print("skip  factory not importable here (%s)" % e)
    font = open(os.path.join(ROOT, "apps", "smoketest", "main", "font8x16.c"), encoding="utf-8").read()
    rows = re.findall(r"\{((?:0x[0-9A-F]{2}, ){15}0x[0-9A-F]{2})\}", font)
    ok(len(rows) == 95, "font: 95 glyphs of 16 rows")
    ok(all(v == "0x00" for v in rows[0].split(", ")), "font: the space is empty")
    # static decision: a part the board lacks has no code at all - no stand-in that answers "not there"
    src = "".join(open(os.path.join(ROOT, "apps", "smoketest", "main", f), encoding="utf-8").read() for f in ("hal.c", "touch.c", "main.c", "hal.h"))
    ok(not re.search(r"\b(snd_present|led_present|touch_present|hal_log_caps)\b", src), "Smoketest: no presence stand-ins left")
    ok(not re.search(r"bool (imu_init|imu_read|rtc_read)\([^)]*\) \{[^}]*return false; \}", src), "Smoketest: no sensor stubs that return false")
    for f in ("SOUND", "LED", "IMU", "RTC"):
        ok("#if APP_FEAT_%s" % f in src, "Smoketest: %s is built in only by APP_FEAT_%s" % (f.lower(), f))
    print("test_smoketest_host: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
