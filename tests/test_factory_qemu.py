#!/usr/bin/env python3
# Target-XS - factory backup, refusal, Smoketest flash and restore against an emulated ESP32 (QEMU)
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Needs qemu-system-xtensa from ESP-IDF (QEMU_XTENSA, or found under IDF_TOOLS_PATH) and a Python with
# esptool (FACTORY_PYTHON, default: this one). Skipped, not failed, when either is missing.
# The emulated board starts in download mode; its flash is a temporary file. Then, with the firmware
# for fnk0114b, the board check is run in the emulator: no panel answers, so nothing may be driven.
import glob
import json
import os
import re
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
FACTORY = os.path.join(ROOT, "tools", "factory.py")
FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def find_qemu():
    q = os.environ.get("QEMU_XTENSA")
    if q and os.path.isfile(q):
        return q
    base = os.environ.get("IDF_TOOLS_PATH", os.path.expanduser("~/.espressif"))
    hits = sorted(glob.glob(os.path.join(base, "tools", "qemu-xtensa", "*", "qemu", "bin", "qemu-system-xtensa")))
    return hits[-1] if hits else shutil.which("qemu-system-xtensa")


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def qemu(q, flash, download, log, port=None):
    args = [q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash, "-monitor", "none"]
    if download:
        args += ["-global", "driver=esp32.gpio,property=strap_mode,value=0x0f", "-serial", "tcp:127.0.0.1:%d,server,nowait" % port]
    else:
        args += ["-serial", "file:%s" % log]
    p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)
    return p


def run(py, env, *a, stdin=None, fault=False):
    cmd = [py, FACTORY] + list(a)
    if fault:
        # the first read of the piece at 0x40000 arrives damaged, as seen on the S3's own USB under Windows;
        # the retry connects again (at a lower rate over a bridge)
        cmd = [py, "-c", FAULT, FACTORY] + list(a)
    r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, env=env, timeout=500)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or [""], r.stdout + r.stderr


FAULT = """
import runpy, sys
import esptool.loader as L
orig = L.ESPLoader.read_flash
hit = []
def read_flash(self, offset, length, progress_fn=None):
    if offset == 0x40000 and not hit:
        hit.append(1)
        raise L.FatalError("Corrupt data, expected 0x1000 bytes but received 0xf69 bytes.")
    return orig(self, offset, length, progress_fn)
L.ESPLoader.read_flash = read_flash
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def main():
    q = find_qemu()
    py = os.environ.get("FACTORY_PYTHON", sys.executable)
    has_esptool = subprocess.run([py, "-c", "import esptool"], capture_output=True).returncode == 0
    if not q or not has_esptool:
        print("skip  QEMU (%s) or esptool in %s missing" % (q, py))
        return 0
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, TGXS_BACKUPS=os.path.join(tmp, "backups"))
    flash = os.path.join(tmp, "flash.bin")
    rnd = random.Random(4004)
    img = bytearray(b"\xff" * (4 << 20))
    img[0x1000:0x60000] = bytes(rnd.getrandbits(8) for _ in range(0x5F000))
    open(flash, "wb").write(img)
    port = free_port()
    p = qemu(q, flash, True, None, port)
    url = "socket://127.0.0.1:%d" % port
    try:
        fw_b = os.path.join(ROOT, "firmware", "smoketest_fnk0114b_P1V1R1.bin")
        built = os.path.isfile(fw_b)
        if built:
            rc, last, _ = run(py, env, "flash", "--port", url, "--baud", "115200", "fnk0114b")
            ok(rc != 0 and "no complete backup" in last[0], "flash refused without a backup: %s" % last[0])
        rc, last, text = run(py, env, "backup", "--port", url, "--baud", "115200")
        bins = glob.glob(os.path.join(tmp, "backups", "*.bin"))
        ok("KB were erased flash" in text, "erased pieces are recognised by the chip's MD5 and not transferred")
        ok(rc == 0 and len(bins) == 1 and open(bins[0], "rb").read() == bytes(img), "backup reads the whole flash, byte for byte")
        ok(len(glob.glob(os.path.join(tmp, "backups", "*.json"))) == 1 and len(glob.glob(os.path.join(tmp, "backups", "*.sha256"))) == 1,
           "backup writes .json and .sha256 beside it")
        rc, last, text = run(py, env, "backup", "--port", url, "--baud", "115200", fault=True)
        bins2 = sorted(glob.glob(os.path.join(tmp, "backups", "*.bin")))
        ok(rc == 0 and "connecting again at 115200 baud, try 2" in text and len(bins2) == 2 and open(bins2[-1], "rb").read() == bytes(img),
           "a damaged piece is read again after reconnecting; the backup is still byte for byte")
        rc, last, _ = run(py, env, "list")
        ok(rc == 0 and " ok " in last[0], "list shows the backup as complete: %s" % last[0])
        rc, last, _ = run(py, env, "flash", "--port", url, "--baud", "115200", "ws28b")
        ok(rc != 0 and "needs an esp32s3" in last[0], "an ESP32-S3 image is refused on an ESP32")
        rc, last, _ = run(py, env, "flash", "--port", url, "--baud", "115200", "nosuch")
        ok(rc != 0 and "no Smoketest image" in last[0], "an unknown board id is refused with the list of images")
        if built:
            rc, last, _ = run(py, env, "flash", "--port", url, "--baud", "115200", "fnk0114b")
            now = open(flash, "rb").read()
            b = open(fw_b, "rb").read()
            # the emulated board stays in download mode after the reset, so no app reports back here
            ok(now[0x1000:0x1000 + len(b)] == b and "no verdict" in last[0], "the shipped Smoketest image is flashed at 0x1000 with a backup present")
        rc, last, _ = run(py, env, "restore", "--port", url, "--baud", "115200", bins[0], stdin="1234\n")
        ok(rc != 0 and "not restored" in last[0], "restore with the wrong confirmation does nothing")
        rc, last, _ = run(py, env, "restore", "--port", url, "--baud", "115200", bins[0], stdin="0000\n")
        ok(rc == 0 and open(flash, "rb").read() == bytes(img), "restore brings back the factory flash, byte for byte")
    finally:
        p.terminate()
        p.wait()
    # verify: a flash with a real layout (the Smoketest image), backed up, then compared with the board
    fw = os.path.join(ROOT, "firmware", "smoketest_fnk0114b_P1V1R1.bin")
    if os.path.isfile(fw):
        env2 = dict(env, TGXS_BACKUPS=os.path.join(tmp, "backups2"))
        lay = bytearray(b"\xff" * (4 << 20))
        b = open(fw, "rb").read()
        lay[0x1000:0x1000 + len(b)] = b
        lay[0x300000:0x300100] = bytes(range(256))          # something outside the partitions
        open(flash, "wb").write(lay)
        port = free_port()
        url = "socket://127.0.0.1:%d" % port
        p = qemu(q, flash, True, None, port)
        try:
            run(py, env2, "backup", "--port", url, "--baud", "115200")
            rc, last, text = run(py, env2, "verify", "--port", url, "--baud", "115200")
            ok(rc == 0 and "matches the board" in last[0] and "smoketest P1V1R1" in text and "MD5 of the table matches" in text,
               "verify: file, bootloader, partition table, app and every region against the chip")
        finally:
            p.terminate()
            p.wait()
        rc, last, text = run(py, env2, "verify", "--no-board")
        ok(rc == 0 and "intact" in last[0], "verify --no-board checks the file alone")
        # the firmware wrote into NVS after the backup: allowed, named
        lay[0x9000:0x9010] = b"\x00" * 16
        open(flash, "wb").write(lay)
        p = qemu(q, flash, True, None, port)
        try:
            rc, last, text = run(py, env2, "verify", "--port", url, "--baud", "115200")
            ok(rc == 0 and "changed (data the firmware may write)" in text, "verify: a changed NVS is reported, not failed")
        finally:
            p.terminate()
            p.wait()
        # the app on the board differs from the backup: fails, with the block
        lay[0x20000] ^= 0xFF
        open(flash, "wb").write(lay)
        p = qemu(q, flash, True, None, port)
        try:
            rc, last, text = run(py, env2, "verify", "--port", url, "--baud", "115200")
            ok(rc != 0 and "DIFFERENT in 1 blocks of 64 KB, from 0x020000" in text, "verify: a changed app fails and names the block")
        finally:
            p.terminate()
            p.wait()
        # a damaged backup file fails without a board
        bk = glob.glob(os.path.join(tmp, "backups2", "*.bin"))[0]
        raw = bytearray(open(bk, "rb").read())
        raw[0x10000 + 100] ^= 1
        open(bk, "wb").write(raw)
        rc, last, text = run(py, env2, "verify", "--no-board")
        ok(rc != 0 and "SHA-256 CHANGED" in text and "checksum" in text, "verify: a changed backup file fails (hash and app checksum)")

    if os.path.isfile(fw):
        img = bytearray(b"\xff" * (4 << 20))
        b = open(fw, "rb").read()
        img[0x1000:0x1000 + len(b)] = b
        open(flash, "wb").write(img)
        # the app runs (no download mode); 'factory log' reads its console without resetting it
        port = free_port()
        args = [q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash,
                "-monitor", "none", "-serial", "tcp:127.0.0.1:%d,server,nowait" % port]
        p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        rc, last, text = run(py, env, "log", "--port", "socket://127.0.0.1:%d" % port, "--seconds", "12")
        p.terminate()
        p.wait()
        ok("board check failed" in text and "nothing is driven" in text and "panel %dx%d up" not in text,
           "Smoketest in the emulator: no panel answers, the board check stops it")
        ok("Smoketest P1V1R1 for fnk0114b" in text and rc == 0, "factory log reads the running app without a reset (version and board in each verdict line)")
        m = re.search(r"stack: (\d+) of \d+ bytes never used \(after the board check\)", text)
        ok(bool(m), "Smoketest: reports its measured stack after the board check (%s bytes never used)" % (m.group(1) if m else "-"))
    # the board analyzer for the ESP32, started directly: no panel answers, so "none"; it takes the time
    an = os.path.join(ROOT, "firmware", "analyzer_esp32_P1V1R1.bin")
    if os.path.isfile(an):
        img = bytearray(b"\xff" * (4 << 20))
        b = open(an, "rb").read()
        img[0x1000:0x1000 + len(b)] = b
        open(flash, "wb").write(img)
        port = free_port()
        args = [q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash,
                "-monitor", "none", "-serial", "tcp:127.0.0.1:%d,server,nowait" % port]
        p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        code = ("import json, sys; sys.path.insert(0, %r); import factory; "
                "print(json.dumps(factory._analyzer_session('socket://127.0.0.1:%d', max_s=30)))" % (os.path.join(ROOT, "tools"), port))
        out = subprocess.run([py, "-c", code], capture_output=True, text=True, env=env, timeout=60).stdout
        try:
            result, boards, panels, rtc, stack = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            result, boards, panels, rtc, stack = None, {}, {}, None, None
        p.terminate()
        p.wait()
        ok(result == "none" and set(boards) == {"fnk0114b", "fnk0114s"} and rtc == "no board",
           "analyzer: both ESP32 boards checked, none fits without a panel, the time is answered (%s, %s)" % (result, rtc))
        ok(bool(stack) and re.match(r"\d+ of \d+ bytes never used$", stack or ""), "analyzer: reports its measured stack (%s)" % stack)
    shutil.rmtree(tmp)
    print("test_factory_qemu: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
