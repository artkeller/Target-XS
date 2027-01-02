#!/usr/bin/env python3
# Target-XS - factory backup, refusal, Smoketest flash and restore against an emulated ESP32 (QEMU)
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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


def _flash_line(text):
    return next((l for l in text.splitlines() if l.startswith("factory: writing")), "")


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


def tables():
    """the board analyzer and the Smoketest have the same data partitions, so the analyzer step keeps the NVS"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("factory_mod", FACTORY)
    f = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f)
    for chip, addr, board in (("esp32", 0x1000, "fnk0114b"), ("esp32s3", 0x0, "ws28b")):
        a = os.path.join(ROOT, "firmware", "analyzer_%s_%s.bin" % (chip, f.VERSION))
        b = os.path.join(ROOT, "firmware", "smoketest_%s_%s.bin" % (board, f.VERSION))
        if not (os.path.isfile(a) and os.path.isfile(b)):
            continue
        data = []
        for x in (a, b):
            raw = open(x, "rb").read()[f.PT_OFF - addr:f.PT_OFF - addr + f.PT_LEN]
            data.append([e[:4] for e in f._ptable(raw) if e[0] == 1])
        ok(data[0] == data[1] and len(data[0]) == 2, "%s: analyzer and Smoketest share their data partitions (NVS kept between them)" % chip)


def fingerprints():
    """recording and comparing, without a board"""
    tmp = tempfile.mkdtemp()
    code = """
import json, os, sys
sys.path.insert(0, %r)
import factory as f
f._firmware_marks = lambda b: {"starts": "x"}
f._ports = lambda: []
info = {"chip": "ESP32", "description": "ESP32-D0WD-V3", "features": ["Wi-Fi"]}
def rec(mac, stamp, board, **m):
    class D(f.datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.strptime(stamp, "%%Y%%m%%dT%%H%%M%%SZ")
    real, f.datetime.datetime = f.datetime.datetime, D
    f._keep_marks(mac, info, "COM1", board, {"fnk0114b": "passed" if board != "none" else "failed: x"}, {"fnk0114b": "81"}, None, m, {})
    f.datetime.datetime = real
rec("8C:94:DF:AB:CD:24", "20261227T100000Z", "fnk0114b", pins="0:u 4:o", flash="id C46016, 4096 KB")
rec("8C:94:DF:AB:CD:24", "20261227T110000Z", "fnk0114b", pins="0:u 4:o", flash="id C46016, 4096 KB")
rec("8C:94:DF:AB:CD:24", "20261227T120000Z", "fnk0114b", pins="0:u 4:u", flash="id C46016, 4096 KB")
rec("8C:94:DF:AB:CD:25", "20261227T130000Z", "fnk0114b", pins="0:u 4:o", flash="id C84016, 4096 KB")
rec("8C:94:DF:AB:CD:26", "20261227T140000Z", "none", pins="0:u 4:o", flash="id C84016, 4096 KB")
print("==")
f.marks_cmd()
""" % os.path.join(ROOT, "tools")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=dict(os.environ, TGXS_BACKUPS=tmp))
    t, _, m = r.stdout.partition("==")
    ok("the same as at the last time" in t and "differs from the last time in 1: pin 4: o -> u" in t and "against another fnk0114b: 2 differences: pin 4: u -> o; flash.id: C46016 -> C84016" in t,
       "fingerprints: the same device, a changed pin, another device of the same board" + ("" if r.returncode == 0 else r.stderr[-500:]))
    ok(len(m.strip().splitlines()) == 7 and "unknown" in m and "8C94DFABCD24 against 8C94DFABCD25" in m, "factory marks lists five recordings and compares the two boards; an unknown board is recorded too")
    fs = glob.glob(os.path.join(tmp, "fingerprints", "*.json"))
    ok(len(fs) == 5 and not any("AB:CD" in open(x).read() or "ABCD2" in open(x).read() for x in fs), "the file itself does not hold the device's MAC, only its maker's part")
    shutil.rmtree(tmp)


def probes(q, py):
    """the probe in the RAM of an emulated ESP32 and ESP32-S3: reports, and leaves every byte of the flash as it was"""
    import hashlib
    env = dict(os.environ)
    for chip, mode, mb, board in (("esp32", "0x0f", 4, "fnk0114b"), ("esp32s3", "0x07", 16, "ws43b")):
        if not glob.glob(os.path.join(ROOT, "firmware", "probe_%s_P1V1R20.bin" % chip)):
            continue
        for args, what in (([], "looks only"), (["--board", board], "runs the board check of %s" % board), (["--ask"], "asks around")):
            tmp = tempfile.mkdtemp()
            env["TGXS_BACKUPS"] = os.path.join(tmp, "b")
            flash, port = os.path.join(tmp, "f.bin"), free_port()
            data = random.Random(7).randbytes(1 << 16) + b"\xff" * ((mb << 20) - (1 << 16))
            open(flash, "wb").write(data)
            p = subprocess.Popen([q, "-nographic", "-machine", chip, "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash, "-monitor", "none",
                                  "-global", "driver=%s.gpio,property=strap_mode,value=%s" % (chip, mode), "-serial", "tcp:127.0.0.1:%d,server,nowait" % port],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
            try:
                rc, _, text = run(py, env, "probe", "--port", "socket://127.0.0.1:%d" % port, "--baud", "115200", *args)
            finally:
                p.terminate()
                p.wait()
            fs = glob.glob(os.path.join(tmp, "b", "fingerprints", "*.json"))
            r = json.load(open(fs[0])) if len(fs) == 1 else {"marks": {}}
            said = {"looks only": "Nothing on it was asked, only looked at" in text and r.get("result") == "not asked",
                    "asks around": r.get("result") == "not asked" and "Nothing on it was asked" not in text}.get(what, "%s " % board in text and "failed" in text and r.get("result") == "none")
            ok(rc == 1 and said and r.get("how") == "probe" and r["marks"].get("chip", "").startswith(chip + " rev") and "pins" in r["marks"]
               and r["marks"].get("flash", "").endswith("%d KB" % (mb << 10)), "probe on an emulated %s without a backup: %s (%s)" % (chip, what, r["marks"].get("flash")))
            if not said:
                print(text)
            ok(hashlib.sha256(open(flash, "rb").read()).digest() == hashlib.sha256(data).digest(), "  and not one byte of its flash has changed")
            shutil.rmtree(tmp)
        if chip == "esp32s3":
            # over its own USB, as on our boards, the ESP32-S3 keeps still on the UART: GPIO 43 is a line of RS485 or CAN on the ws43b
            tmp = tempfile.mkdtemp()
            flash, port = os.path.join(tmp, "f.bin"), free_port()
            open(flash, "wb").write(b"\xff" * (mb << 20))
            p = subprocess.Popen([q, "-nographic", "-machine", chip, "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash, "-monitor", "none",
                                  "-global", "driver=%s.gpio,property=strap_mode,value=%s" % (chip, mode), "-serial", "tcp:127.0.0.1:%d,server,nowait" % port],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
            code = ("import sys, time; sys.path.insert(0, %r); import factory as f; from esptool.cmds import load_ram\n"
                    "t, c, e = f._probe_connect('socket://127.0.0.1:%d', 115200); load_ram(e, f._probe_image('esp32s3', f.ASK_NOTHING)[0])\n"
                    "s = e._port; s.timeout = 0.2; b = b''; end = time.time() + 6\n"
                    "while time.time() < end: b += s.read(512)\n"
                    "print('HEARD', b.count(b'TGXS'))") % (os.path.join(ROOT, "tools"), port)
            try:
                r = subprocess.run([py, "-c", code], capture_output=True, text=True, env=env, timeout=120)
            finally:
                p.terminate()
                p.wait()
            ok("HEARD 0" in r.stdout, "probe on an emulated esp32s3 without a serial bridge: not a word on the UART")
            if "HEARD" not in r.stdout:
                print(r.stdout[-500:] + r.stderr[-1500:])
            shutil.rmtree(tmp)


def main():
    tables()
    fingerprints()
    q = find_qemu()
    py = os.environ.get("FACTORY_PYTHON", sys.executable)
    has_esptool = subprocess.run([py, "-c", "import esptool"], capture_output=True).returncode == 0
    if not q or not has_esptool:
        print("skip  QEMU (%s) or esptool in %s missing" % (q, py))
        return 0
    probes(q, py)
    if "--probes" in sys.argv:
        return 1 if FAILS else 0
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
        fw_b = os.path.join(ROOT, "firmware", "smoketest_fnk0114b_P1V1R20.bin")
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
        json.dump({"00:00:00:00:00:00": "fnk0114b"}, open(os.path.join(tmp, "backups", "boards.json"), "w"))
        rc, last, text = run(py, env, "list")
        os.remove(os.path.join(tmp, "backups", "boards.json"))
        ok(rc == 0 and " ok " in last[0], "list shows the backup as complete: %s" % last[0])
        ok("BAD" not in text and "boards" not in text, "list: the record of known boards (boards.json) is not taken for a backup")
        # the emulated board's MAC is all zeros; real ones have letters, written large in the file name
        base = os.path.join(tmp, "backups", "esp32_8C94DFABCD24_20261227T062250Z")
        shutil.copy(bins[0], base + ".bin")
        meta = json.load(open(bins[0][:-4] + ".json"))
        json.dump(dict(meta, mac="8C:94:DF:AB:CD:24"), open(base + ".json", "w"))
        rc, last, text = run(py, env, "list")
        for x in (".bin", ".json"):
            os.remove(base + x)
        ok(rc == 0 and any("8C:94:DF:AB:CD:24" in z and " ok " in z for z in text.splitlines()), "list: a backup whose MAC has letters is found")
        rc, last, _ = run(py, env, "flash", "--port", url, "--baud", "115200", "ws28b")
        ok(rc != 0 and "needs an esp32s3" in last[0], "an ESP32-S3 image is refused on an ESP32")
        rc, last, _ = run(py, env, "flash", "--port", url, "--baud", "115200", "nosuch")
        ok(rc != 0 and "no image of smoketest" in last[0] and "fnk0114b" in last[0], "an unknown board id is refused with the list of images")
        if built:
            rc, last, text = run(py, env, "flash", "--port", url, "--baud", "115200", "fnk0114b")
            now = open(flash, "rb").read()
            b = open(fw_b, "rb").read()
            # the emulated board stays in download mode after the reset, so no app reports back here
            ok(now[0x1000:0x1000 + len(b)] == b and "no verdict" in last[0], "the shipped Smoketest image is flashed at 0x1000 with a backup present")
            ok("written whole" in _flash_line(text), "on a board without our partition table the image is written whole")
            # something in the NVS, as a calibrated board has it; the next flash keeps it, the app is written
            mark = bytes(range(256)) * 16
            mf = os.path.join(tmp, "mark.bin")
            open(mf, "wb").write(mark)
            subprocess.run([py, "-m", "esptool", "--port", url, "--baud", "115200", "--after", "no-reset",
                            "write-flash", "0x9000", mf], capture_output=True, text=True, timeout=200)
            _, _, text = run(py, env, "flash", "--port", url, "--baud", "115200", "fnk0114b")
            now = open(flash, "rb").read()
            ok(now[0x9000:0x9000 + len(mark)] == mark and now[0x10000:0x10000 + len(b) - 0xF000] == b[0xF000:]
               and "kept as they were: nvs (0x9000, 24 KB)" in _flash_line(text),
               "an update keeps the NVS (the calibration) and writes the app: %s" % _flash_line(text))
            bj = os.path.join(tmp, "backups", "boards.json")
            rc, last, _ = run(py, env, "recal", "--port", url, "--baud", "115200", stdin="RECAL\n")
            ok(rc != 0 and "is not known" in last[0] and open(flash, "rb").read()[0x9000:0x9000 + len(mark)] == mark,
               "recal on a board nobody has named (no app answers, nothing recorded) erases nothing")
            json.dump({"00:00:00:00:00:00": "ws43b"}, open(bj, "w"))
            rc, last, _ = run(py, env, "recal", "--port", url, "--baud", "115200", stdin="RECAL\n")
            ok(rc != 0 and "ws43b has capacitive touch (gt911), it needs no calibration" in last[0]
               and open(flash, "rb").read()[0x9000:0x9000 + len(mark)] == mark,
               "recal on a board without calibration (ws43b, capacitive) erases nothing: %s" % last[0])
            json.dump({"00:00:00:00:00:00": "fnk0114b"}, open(bj, "w"))
            rc, last, _ = run(py, env, "recal", "--port", url, "--baud", "115200", stdin="no\n")
            ok(rc != 0 and "not erased" in last[0] and open(flash, "rb").read()[0x9000:0x9000 + len(mark)] == mark,
               "recal without RECAL erases nothing")
            rc, last, _ = run(py, env, "recal", "--port", url, "--baud", "115200", stdin="RECAL\n")
            now2 = open(flash, "rb").read()
            ok(rc == 0 and now2[0x9000:0xF000] == b"\xff" * 0x6000 and now2[:0x9000] == now[:0x9000] and now2[0xF000:] == now[0xF000:],
               "recal on fnk0114b (resistive, calibrated) erases the NVS partition and nothing else")
            # how much is said: -q nothing on success, normal one line per step, -v esptool's own lines too
            rc, _, tq = run(py, env, "-q", "flash", "--port", url, "--baud", "115200", "fnk0114b")
            rc2, _, tn = run(py, env, "flash", "--port", url, "--baud", "115200", "fnk0114b")
            rc3, _, tv = run(py, env, "flash", "-v", "--port", url, "--baud", "115200", "fnk0114b")
            ok("factory: writing" not in tq and "factory: writing" in tn and "factory: writing" in tv
               and "Hard resetting" not in tn and "Hard resetting" in tv and len(tq.splitlines()) <= 2,
               "-q says only what went wrong, normal one line per step, -v esptool's lines as well (%d/%d/%d lines)"
               % (len(tq.splitlines()), len(tn.splitlines()), len(tv.splitlines())))
        rc, last, text = run(py, env, "restore", "--port", url, "--baud", "115200", stdin="")
        ok(rc != 0 and "2 backups of 00:00:00:00:00:00" in text and "(the oldest)" in text and "not restored" in last[0],
           "restore without a file: of several backups none is taken without an answer")
        rc, last, _ = run(py, env, "restore", "--port", url, "--baud", "115200", bins[0], stdin="1234\n")
        ok(rc != 0 and "not restored" in last[0], "restore with the wrong confirmation does nothing")
        rc, last, _ = run(py, env, "restore", "--port", url, "--baud", "115200", bins[0], stdin="0000\n")
        ok(rc == 0 and open(flash, "rb").read() == bytes(img), "restore brings back the factory flash, byte for byte")
    finally:
        p.terminate()
        p.wait()
    # verify: a flash with a real layout (the Smoketest image), backed up, then compared with the board
    fw = os.path.join(ROOT, "firmware", "smoketest_fnk0114b_P1V1R20.bin")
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
            ok(rc == 0 and "matches the board" in last[0] and "smoketest P1V1R20" in text and "MD5 of the table matches" in text,
               "verify: file, bootloader, partition table, app and every region against the chip")
        finally:
            p.terminate()
            p.wait()
        rc, last, _ = run(py, env2, "list")
        ok("[smoketest P1V1R20" in last[0], "list says which app starts in a backup: %s" % last[0])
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
        # a bootloader whose own SHA-256 does not fit: 1. the flashing tool changed its header (Cheap Yellow Display, 2026-12-31),
        # 2. something else in it differs. Both are the same on the board: the backup is a true copy
        for what, places, word in (("header", ((0x1002, 0x03), (0x1003, 0x0F)), "changed its header"),
                                   ("contents", ((0x1080, 1), (0x1090, 1)), "It is the same on the board")):
            env3 = dict(env, TGXS_BACKUPS=os.path.join(tmp, "backups_" + what))
            odd = bytearray(b"\xff" * (4 << 20))
            b = open(fw, "rb").read()
            odd[0x1000:0x1000 + len(b)] = b
            for at, x in places:
                odd[at] ^= x
            open(flash, "wb").write(odd)
            p = qemu(q, flash, True, None, port)
            try:
                run(py, env3, "backup", "--port", url, "--baud", "115200")
                rc, last, text = run(py, env3, "verify", "--port", url, "--baud", "115200")
                ok(rc == 0 and word in text and "matches the board" in last[0], "verify: bootloader with other %s than its SHA-256, the same on the board: passes, says so" % what)
            finally:
                p.terminate()
                p.wait()
            rc, last, text = run(py, env3, "verify", "--no-board")
            ok(rc == 0 if what == "header" else rc != 0 and "With the board attached" in text, "verify --no-board, the same backup: %s" % ("passes" if what == "header" else "fails, and says what would tell"))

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
        ok("smoketest P1V1R20 for fnk0114b" in text and rc == 0, "factory log reads the running app without a reset (version and board in each verdict line)")
        m = re.search(r"stack: (\d+) of \d+ bytes never used \(after the board check\)", text)
        ok(bool(m), "Smoketest: reports its measured stack after the board check (%s bytes never used)" % (m.group(1) if m else "-"))
    # the board analyzer for the ESP32, started directly: no panel answers, so "none", and no clock service
    an = os.path.join(ROOT, "firmware", "analyzer_esp32_P1V1R20.bin")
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
                "r = factory._analyzer_session('socket://127.0.0.1:%d', ('Europe/Berlin', 'pc'), max_s=30); "
                "print(json.dumps([r[0], r[1], r[2], r[3].found, r[4], r[6]]))" % (os.path.join(ROOT, "tools"), port))
        out = subprocess.run([py, "-c", code], capture_output=True, text=True, env=env, timeout=60).stdout
        try:
            result, boards, panels, clock, stack, marks = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            result, boards, panels, clock, stack, marks = None, {}, {}, None, None, {}
        p.terminate()
        p.wait()
        ok(result == "none" and set(boards) == {"cyd2usb", "fnk0114b", "fnk0114s"} and clock is None,
           "analyzer: all three ESP32 boards checked, none fits without a panel, so no clock is touched (%s)" % result)
        pins = dict(t.split(":") for t in marks.get("pins", "").split())
        ok(marks.get("chip", "").startswith("esp32 rev") and marks.get("flash", "").startswith("id ") and len(pins) == 35
           and all(pins[str(n)] == "-" for n in (1, 3, 6, 7, 8, 9, 10, 11)) and "-" not in [pins[str(n)] for n in (4, 13, 21, 22, 34)],
           "analyzer: the fingerprint of a board it does not know; pins of flash and console are marked as not looked at (%s)" % marks.get("pins"))
        ok(bool(stack) and re.match(r"\d+ of \d+ bytes never used$", stack or ""), "analyzer: reports its measured stack (%s)" % stack)
    shutil.rmtree(tmp)
    print("test_factory_qemu: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
