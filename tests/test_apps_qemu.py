#!/usr/bin/env python3
# Target-XS - runs the Smoketest and an LVGL app past the board check in the emulator, on a stand-in board
# Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""No panel answers in QEMU, so the board check rightly stops every image there. For this test a copy of the repository
gets a board "standin": the Freenove 2.8 inch without the panel's identity in its guard and without calibration. What it
shows: the start, the loop, the console service beside it, settings over a restart, stack and memory on an ESP32 without
PSRAM. What it cannot show: a picture or a touch. Takes some minutes; skips itself without ESP-IDF, QEMU or esptool."""
import glob
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def main():
    q = os.environ.get("QEMU_XTENSA") or shutil.which("qemu-system-xtensa")
    q = (glob.glob(q) or [None])[0] if q else None
    py = os.environ.get("FACTORY_PYTHON", sys.executable)
    if not q or not shutil.which("idf.py") or subprocess.run([py, "-c", "import esptool, tzlocal"], capture_output=True).returncode:
        print("skip  needs idf.py on the PATH, ESP-IDF's QEMU, esptool and tzlocal")
        return 0
    tmp = tempfile.mkdtemp()
    try:
        t = os.path.join(tmp, "target-xs")
        shutil.copytree(ROOT, t, ignore=shutil.ignore_patterns("out", "_local", "firmware", "backups", "__pycache__", ".git"))
        dev = os.path.join(t, "boards", "esp32", "devices")
        d = yaml.safe_load(open(os.path.join(dev, "fn_fnk0114b.yaml"), encoding="utf-8"))
        d["id"], d["status"] = "standin", "untested"
        d["guard"].pop("panel_id")
        d["touch"]["calibrate"] = False
        yaml.safe_dump(d, open(os.path.join(dev, "standin.yaml"), "w", encoding="utf-8"))
        env = dict(os.environ, PYTHON=py)
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import lvgl
        env["TGXS_LVGL"] = lvgl.folder()

        def build(app):
            r = subprocess.run([os.path.join(t, "build.sh"), "--app", app, "standin"], capture_output=True, text=True, env=env)
            ok(r.returncode == 0, "%s builds for the stand-in board %s" % (os.path.basename(app), r.stderr[-800:] if r.returncode else ""))
            return r.returncode == 0

        def flash(img):
            f = bytearray(b"\xff" * (4 << 20))
            b = open(img, "rb").read()
            f[0x1000:0x1000 + len(b)] = b
            p = os.path.join(tmp, "flash.bin")
            open(p, "wb").write(f)
            return p

        def run(fl, *cmds):
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
            s.close()
            p = subprocess.Popen([q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % fl, "-monitor", "none",
                                  "-serial", "tcp:127.0.0.1:%d,server,nowait" % port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(5)
            out = []
            for c in cmds:
                r = subprocess.run([py, os.path.join(t, "tools", "factory.py")] + c + ["--port", "socket://127.0.0.1:%d" % port],
                                   capture_output=True, text=True, timeout=90, env=dict(env, TZ="Europe/Berlin"))
                out.append(r.stdout + r.stderr)
            p.terminate()
            p.wait()
            return out

        def care(text, name):
            m = re.findall(r"stack: (\d+) of (\d+) bytes never used \(running\); free memory: (\d+), at least (\d+)", text)
            ok(bool(m) and int(m[-1][0]) >= 1024, "%s: main task stack, %s of %s bytes never used" % ((name,) + (m[-1][:2] if m else ("?", "?"))))
            ok(bool(m) and int(m[-1][3]) >= 40000, "%s: free memory %s bytes, never below %s" % ((name,) + (m[-1][2:] if m else ("?", "?"))))
            ok("Guru Meditation" not in text and "assert failed" not in text and "abort()" not in text and "watchdog" not in text, "%s: no crash, no watchdog" % name)

        if build("smoketest"):
            fl = flash(os.path.join(t, "firmware", "smoketest_standin_P1V1R14.bin"))
            a = run(fl, ["log", "--seconds", "14"], ["settime"], ["options"])
            ok("status: board check passed" in a[0] and "display 240x320 up" in a[0] and "features: display ok" in a[0], "Smoketest: starts every part and runs")
            care(a[0], "Smoketest")
            ok("clock set" in a[1] and "no I2C a user can reach" in a[2], "Smoketest: settime and options answer beside it")
        if build(os.path.join(t, "tests", "lvgl_app")):
            fl = flash(os.path.join(t, "tests", "lvgl_app", "firmware", "lvgl_app_standin_P1V1R1.bin"))
            a = run(fl, ["log", "--seconds", "14"], ["settime"])
            ok("lvgl_app P1V1R1 status: board check passed" in a[0], "LVGL app: starts, draws and runs its loop")
            care(a[0], "LVGL app")
            ok("clock set" in a[1], "LVGL app: settime answers beside it")
        if build(os.path.join(t, "tests", "keys_app")):
            fl = flash(os.path.join(t, "tests", "keys_app", "firmware", "keys_app_standin_P1V1R1.bin"))
            a = run(fl, ["log", "--seconds", "14"], ["settime"])
            ok(a[0].count("keys: 00000000") > 2, "keys app: starts, draws with a font of its own and runs")
            care(a[0], "keys app")
        if build(os.path.join(t, "tests", "cpp_app", "app")):
            fl = flash(os.path.join(t, "tests", "cpp_app", "app", "firmware", "cpp_app_standin_P1V1R1.bin"))
            a = run(fl, ["log", "--seconds", "14"], ["settime"])
            n = [int(x) for x in re.findall(r"count (\d+), behind", a[0])]
            ok(len(n) > 2 and n[-1] > n[0] > 0 and "no worker" not in a[0] and "two workers" not in a[0], "C++ app: the worker counts on the second core (%s)" % ", ".join(map(str, n)))
            m = re.findall(r"worker stack: (\d+) of (\d+)", a[0])
            ok(bool(m) and int(m[-1][0]) >= 512, "C++ app: worker stack, %s of %s bytes never used" % (m[-1] if m else ("?", "?")))
            ok("partition 3072 KB" in a[0], "C++ app: an app partition of 3 MB")
            care(a[0], "C++ app")
            ok("clock set" in a[1], "C++ app: settime answers beside it")
    finally:
        shutil.rmtree(tmp)
    print("test_apps_qemu: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
