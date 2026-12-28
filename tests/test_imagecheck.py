#!/usr/bin/env python3
# Target-XS - tests of the backup content check (tools/imagecheck.py), no board needed
# Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import glob
import hashlib
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import imagecheck as ic  # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def ent(t, st, off, size, label):
    return b"\xaa\x50" + bytes([t, st]) + struct.pack("<II", off, size) + label.encode().ljust(16, b"\0") + b"\0" * 4


def otadata(d, sector, seq):
    raw = struct.pack("<I", seq)
    d[sector:sector + 4] = raw
    d[sector + 28:sector + 32] = struct.pack("<I", zlib.crc32(raw, 0xFFFFFFFF) & 0xFFFFFFFF)


def main():
    fw = sorted(glob.glob(os.path.join(ROOT, "firmware", "smoketest_fnk0114b_*.bin")))
    if not fw:
        print("skip  no fnk0114b image in firmware/")
        return 0
    b = open(fw[-1], "rb").read()
    # an Arduino-style layout as on the Freenove board: nvs, otadata, app0, app1, spiffs
    d = bytearray(b"\xff" * (4 << 20))
    d[0x1000:0x8000] = b[:0x7000]
    app = b[0xF000:]
    d[0x10000:0x10000 + len(app)] = app
    pt = (ent(1, 2, 0x9000, 0x5000, "nvs") + ent(1, 0, 0xE000, 0x2000, "otadata") + ent(0, 0x10, 0x10000, 0x140000, "app0")
          + ent(0, 0x11, 0x150000, 0x140000, "app1") + ent(1, 0x82, 0x290000, 0x160000, "spiffs"))
    pt += b"\xeb\xeb" + b"\xff" * 14 + hashlib.md5(pt).digest()
    d[0x8000:0x8000 + len(pt)] = pt
    d[0x150000:0x150100] = b"\x7c" * 256          # leftovers in the second slot, as found on our Freenove

    r = ic.check(bytes(d), "ESP32")
    ok(not r["problems"] and r["boot_slot"] is None and r["notes"], "empty otadata: ota_0 starts, leftovers in app1 are a note")
    otadata(d, 0xE000, 1)
    r = ic.check(bytes(d), "ESP32")
    ok(not r["problems"] and r["boot_slot"] == 0, "otadata sequence 1: app0 starts, app1 leftovers are a note")
    otadata(d, 0xF000, 2)
    r = ic.check(bytes(d), "ESP32")
    ok(r["boot_slot"] == 1 and any("the one that starts" in p for p in r["problems"]), "sequence 2: app1 starts and holds no image - fails")
    d[0xF01C] ^= 1                                 # a damaged entry does not count
    r = ic.check(bytes(d), "ESP32")
    ok(r["boot_slot"] == 0 and not r["problems"], "an otadata entry with a wrong CRC is ignored")
    d2 = bytearray(d)
    d2[0x10000 + 1000] ^= 1
    r = ic.check(bytes(d2), "ESP32")
    ok(any("app0, the one that starts" in p for p in r["problems"]), "a changed byte in the starting app fails")
    print("test_imagecheck: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
