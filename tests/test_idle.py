#!/usr/bin/env python3
# Target-XS - nobody is there: dimming, sleep and what brings the board back, in the preview
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""tests/idle_app dims after 2 s and sleeps after 5. The states, the light and the swallowed finger are the same code as on the board
(boards/esp32/lvgl_port/idle.c). What the preview cannot show is the chip's sleep itself (boards/esp32/board/doze.c)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import cleaner    # noqa: E402
import preview    # noqa: E402
import tgxs       # noqa: E402

FAILS = []
APP = os.path.join(HERE, "idle_app")


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


class App:
    """a copy of the test app, changed, and what it says on a board"""

    def __init__(self, change=lambda s: s, code=""):
        self.top = tempfile.mkdtemp()
        self.dir = os.path.join(self.top, "idle_app")
        shutil.copytree(APP, self.dir, ignore=shutil.ignore_patterns("out", "firmware"))
        y, c = os.path.join(self.dir, "requires.yaml"), os.path.join(self.dir, "main", "main.c")
        with open(y, encoding="utf-8") as f:
            s = change(f.read())
        with open(y, "w", encoding="utf-8") as f:
            f.write(s)
        with open(c, encoding="utf-8") as f:
            s = code + f.read()
        with open(c, "w", encoding="utf-8") as f:
            f.write(s)

    def run(self, board, *events):
        t = tempfile.mkdtemp(dir=self.top)
        exe = preview.compile_app(self.dir, board, t)
        r = subprocess.run([exe] + list(events), capture_output=True, text=True, cwd=t, env=dict(os.environ, ASAN_OPTIONS="detect_leaks=0:detect_stack_use_after_return=0"))
        return r.stdout if r.returncode == 0 else "stopped with %d: %s" % (r.returncode, r.stderr[-1500:])

    def end(self):
        shutil.rmtree(self.top, ignore_errors=True)


def light(out, ms):
    m = re.search(r"light at %d: (-?\d+)" % ms, out)
    return int(m.group(1)) if m else out[-300:]


def lights(*ms):
    return ["light:%d" % x for x in ms]


def states():
    a = App()
    try:
        for b in ("ws28b", "ws43b", "fnk0114s", "fnk0114b"):
            d = tgxs.resolve(b)
            can = d["backlight"]["kind"] == "gpio_pwm"
            o = a.run(b, "light:1500", "light:4500", "light:7000", "tap:9000:50:60", "light:9800", "tap:10500:50:60", "light:11500", "light:15000")
            ok(light(o, 1500) == 100 and light(o, 4500) == (5 if can else 100), "%s: %s after 2 s (%s %%)" % (b, "dims to 5 %" if can else "a light that is on or off stays on", light(o, 4500)))
            ok(light(o, 7000) == 0 and "asleep after 5 s" in o, "%s: dark and asleep after 5 s" % b)
            ticks = [int(x) for x in re.findall(r"^tick (\d+)", o, re.M)]
            ok(not [x for x in ticks if 6 <= x <= 8] and 11 in ticks, "%s: asleep the app does not run, awake it goes on" % b)
            taps = [int(x) for x in re.findall(r"^tapped at (\d+)", o, re.M)]
            ok(light(o, 9800) == 100 and len(taps) == 1 and 10500 <= taps[0] < 11000, "%s: the touch that wakes presses nothing, the next one does (%s)" % (b, taps))
            ok(light(o, 11500) == 100 and light(o, 15000) == (5 if can else 100), "%s: from the last touch on it begins anew" % b)
        o = a.run("ws28b", "tap:3800:50:60", "light:4100", "tap:4600:50:60", "light:5500")
        taps = re.findall(r"^tapped at (\d+)", o, re.M)
        ok(light(o, 4100) == 100 and len(taps) == 1 and int(taps[0]) >= 4600, "dimmed: the first touch only makes it bright (%s)" % taps)
    finally:
        a.end()


def wishes():
    a = App(code="#define IDLE_STAY 8000\n")
    try:
        o = a.run("ws28b", *lights(7000, 9500, 12800, 14900))
        ok([light(o, x) for x in (7000, 9500, 12800, 14900)] == [100, 100, 5, 0], "an app that wants to stay awake does; then the time begins: %s" % [light(o, x) for x in (7000, 9500, 12800, 14900)])
    finally:
        a.end()
    a = App(code="#define IDLE_AT 8000\n")
    try:
        o = a.run("ws28b", *lights(6500, 8600, 14500))
        ok([light(o, x) for x in (6500, 8600, 14500)] == [0, 100, 0], "an app that wants to be woken is, once")
    finally:
        a.end()
    a = App(lambda s: s.replace("  sleep: {after: 5 s}\n", ""))
    try:
        o = a.run("ws28b", *lights(20000))
        ok(light(o, 20000) == 5 and "tick 19" in o, "without sleep: it stays dim and goes on")
    finally:
        a.end()
    a = App(lambda s: s.replace("to: 5", "to: 0"))
    try:
        ok(light(a.run("ws43b", *lights(4500)), 4500) == 0, "to: 0 is dark on a light that is on or off as well")
    finally:
        a.end()


def says():
    ok([tgxs.seconds(x) for x in (30, "30 s", "10 min", "1.5h")] == [30, 30, 600, 5400], "30, 30 s, 10 min, 1.5h")
    for change, word in ((lambda s: s.replace("after: 5 s", "after: 1 s"), "has to dim before it sleeps"), (lambda s: s.replace("5 s", "5 days"), "idle"),
                         (lambda s: s.replace("imu, boot", "voice"), "only: touch, imu, boot")):
        a = App(change)
        try:
            m = tgxs.load_app(a.dir)
            tgxs.idle_macros(m)
            said = "-"
        except SystemExit as e:
            said = str(e)
        a.end()
        ok(word in said, "said in words: %s" % said.splitlines()[-1].strip()[:140])
    a = App(lambda s: s.replace("optional: [imu, rtc]", "optional: [rtc]"))
    ok(any("idle: wake: imu" in f["en"] for f in cleaner.look(tgxs.load_app(a.dir))), "wake: imu without imu in optional is said")
    a.end()
    m = tgxs.load_app("smoketest")
    ok(tgxs.idle_macros(m) == ["#define %-28s 0" % "APP_IDLE"], "an app without idle: nothing changes")


def boot():
    got = {}
    for b in tgxs.raw_all():
        h = tgxs.gen_header(tgxs.resolve(b))
        got[b] = re.search(r"DEV_BOOT_SHARED +(\d)", h).group(1)
    ok(got["ws43b"] == "1" and got["ws28b"] == "0" and got["fnk0114b"] == "0", "the BOOT key's pin is a data line of the display on the 4.3B only: %s" % got)


def main():
    if not (shutil.which("gcc") or os.path.isfile(os.path.join(preview.KIT, "ready.txt"))):
        print("skip  no compiler")
    else:
        states()
        wishes()
    says()
    boot()
    print("test_idle: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
