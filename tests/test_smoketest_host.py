#!/usr/bin/env python3
# Target-XS - host tests of Smoketest parts that need no board: panel identity matching, the font
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
        finally:
            shutil.rmtree(tmp)
    font = open(os.path.join(ROOT, "boards", "esp32", "board", "font8x16.c"), encoding="utf-8").read()
    rows = re.findall(r"\{((?:0x[0-9A-F]{2}, ){15}0x[0-9A-F]{2})\}", font)
    ok(len(rows) == 95, "font: 95 glyphs of 16 rows")
    ok(all(v == "0x00" for v in rows[0].split(", ")), "font: the space is empty")
    # static decision: a part the board lacks has no code at all - no stand-in that answers "not there"
    src = "".join(open(os.path.join(ROOT, *f.split("/")), encoding="utf-8").read() for f in ("boards/esp32/board/hal.c", "boards/esp32/board/touch.c", "boards/esp32/board/hal.h",
                                                                                              "boards/esp32/board/start.c", "boards/esp32/board/sound.c", "apps/smoketest/main/main.c"))
    ok(not re.search(r"\b(snd_present|led_present|touch_present|hal_log_caps)\b", src), "Smoketest: no presence stand-ins left")
    ok(not re.search(r"bool (imu_init|imu_read|rtc_read)\([^)]*\) \{[^}]*return false; \}", src), "Smoketest: no sensor stubs that return false")
    for f in ("SOUND", "LED", "IMU", "RTC"):
        ok("#if APP_FEAT_%s" % f in src, "Smoketest: %s is built in only by APP_FEAT_%s" % (f.lower(), f))
    # Windows takes at most 32767 characters in one command; LVGL has several hundred object files
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import preview
    kept, cmds = (preview.ROOT, preview._run, os.environ.get("TGXS_LVGL")), []

    def note(cmd, what, cwd=None):
        cmds.append(len(subprocess.list2cmdline(cmd)))
        with open(os.path.join(cwd, "liblvgl.a.tmp" if "rcs" in cmd else cmd[-1]), "w"):
            pass
    with tempfile.TemporaryDirectory() as t:
        far = os.path.join(t, "a folder with a rather long name, as downloads have it", "and another one")
        os.makedirs(os.path.join(far, "lvgl", "src"))
        for i in range(1000):
            open(os.path.join(far, "lvgl", "src", "%d.c" % i), "w").close()
        open(os.path.join(far, "lvgl", "lvgl.h"), "w").close()
        os.environ["TGXS_LVGL"] = os.path.join(far, "lvgl")
        preview.ROOT, preview._run = far, note
        try:
            preview.lvgl_lib()
        finally:
            preview.ROOT, preview._run = kept[:2]
            os.environ.pop("TGXS_LVGL")
            if kept[2]:
                os.environ["TGXS_LVGL"] = kept[2]
    ok(len(cmds) == 1001 and max(cmds) < 32767, "preview: no command is longer than Windows allows, with 1000 files in a deep folder (longest: %d)" % max(cmds))
    print("test_smoketest_host: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
