#!/usr/bin/env python3
# Target-XS - many starts of one image in the emulator: at rest, under load, with words from the PC, with the emulator held up
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tests/stress_start.py <image.bin> [starts]          an ESP32 image that starts without a board's parts, e.g. the C++ test app
                                                                for the stand-in board that tests/test_apps_qemu.py --keep <folder> leaves

Not part of run_tests.sh: it takes some minutes and is made for looking for a fault that shows only now and then. It found
the emulator's fault with a character before the app starts (P1V1R15). The last two
parts are not tests but answers: what the emulator itself does wrong, although nothing is wrong with the program."""
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_factory_qemu import find_qemu, free_port                  # noqa: E402

ALARM = re.compile(r"Guru Meditation|assert failed|abort\(\)|watchdog|WDT_SYS_RESET|reset by WDT")
BEFORE = (b"2nd stage bootloader", b"Loaded app")                            # before the app maps its interrupts
MARKS = (b"Calling app_main", b"tgxs: layout", b"board check passed", b"clock:", b"TGXS clock:", b"tgxs: app:")


def start(image, secs=30, words=(), hold=None):
    """one start; the log, until the app's loop has said something twice. words: [(seconds or a word in the log, bytes)]; hold: (a word in the log, seconds)"""
    tmp, port = tempfile.mkdtemp(), free_port()
    flash = os.path.join(tmp, "f.bin")
    with open(image, "rb") as f:
        b = f.read()
    with open(flash, "wb") as f:
        f.write((b"\xff" * 0x1000 + b).ljust(4 << 20, b"\xff"))
    p = subprocess.Popen([find_qemu(), "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash, "-monitor", "none",
                          "-serial", "tcp:127.0.0.1:%d,server,wait" % port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                c = socket.create_connection(("127.0.0.1", port))
                break
            except OSError:
                time.sleep(0.05)
        c.settimeout(0.05)
        out, t0, words = b"", time.time(), list(words)
        while time.time() - t0 < secs:
            while words and (words[0][0] in out if isinstance(words[0][0], bytes) else time.time() - t0 >= words[0][0]):
                c.sendall(words.pop(0)[1])
            if hold and hold[0] in out:
                p.send_signal(signal.SIGSTOP)
                time.sleep(hold[1])
                p.send_signal(signal.SIGCONT)
                hold = None
            try:
                out += c.recv(4096)
            except socket.timeout:
                pass
            if not hold and not words and (out.count(b"never used (running)") > 1 or ALARM.search(out.decode("utf-8", "replace"))):
                secs = min(secs, time.time() - t0 + 1)          # a second more, for the rest of what it says
                words = hold = None
        c.close()
    finally:
        p.terminate()
        p.wait()
        shutil.rmtree(tmp, ignore_errors=True)
    return out.decode("utf-8", "replace")


def judge(text):
    bad = [x.strip() for x in text.splitlines() if ALARM.search(x)]
    return bad[0] if bad else "" if "never used (running)" in text else "stood still after: %r" % (text.strip().splitlines() or ["nothing"])[-1][:90]


def many(image, n, side):
    bad, lock = [], threading.Lock()

    def some(k):
        for _ in range(k, n, side):
            j = judge(start(image, 30 + 10 * side))
            if j:
                with lock:
                    bad.append(j)
    ts = [threading.Thread(target=some, args=(k,)) for k in range(side)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return bad


def main(argv):
    if len(argv) < 2 or not os.path.isfile(argv[1]) or not find_qemu():
        print(__doc__)
        return 2
    image, n, fails = argv[1], int(argv[2]) if len(argv) > 2 else 24, 0
    for side in (1, 3 * (os.cpu_count() or 2)):
        bad = many(image, n if side > 1 else max(4, n // 4), side)
        fails += len(bad)
        print("%s  %d at a time: %s" % ("FAIL" if bad else "ok  ", side, bad[:3] or "every start runs"), flush=True)
    bad = []
    for mark in MARKS:
        for word in (b"x", b"clock?\n"):
            j = judge(start(image, 45, [(mark, word)]))
            bad += ["%r at %r: %s" % (word, mark, j)] if j else []
    fails += len(bad)
    print("%s  a word from the PC at %d moments, from the start of the app on: %s" % ("FAIL" if bad else "ok  ", 2 * len(MARKS), bad[:3] or "every start runs"), flush=True)
    early = sum(bool(judge(start(image, 45, [(mark, b"x")]))) for mark in BEFORE)
    print("note  a word before the app starts: the watchdog struck in %d of %d starts - that is the emulator: its interrupt matrix leaves a raised line up\n"
          "      when the program maps it anew (hw/xtensa/esp32_intc.c, esp32_intmatrix_write); on the chip it falls" % (early, len(BEFORE)))
    struck = sum("Interrupt wdt" in start(image, 25, hold=(at, 3)) for at in (b"Calling app_main", b"board check passed", b"clock:"))
    print("note  the emulator held up for 3 s: the interrupt watchdog struck in %d of 3 starts - that is the PC, not the program" % struck)
    print("stress_start: %d FAIL" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
