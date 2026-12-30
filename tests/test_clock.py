#!/usr/bin/env python3
# Target-XS - the clock: line format, RTC registers, battery judgement, and 'factory settime' in the emulator
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The first part needs a C compiler. The second builds tests/clock_app (idf.py on the PATH) and runs it in
# ESP-IDF's QEMU: the real clock service and the real factory.py, with a stand-in for the RTC chip.
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
KEEP = os.path.join(ROOT, "boards", "esp32", "timekeep")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import clocklink                                            # noqa: E402
from test_factory_qemu import find_qemu, free_port          # noqa: E402
FAILS = []
# esptool 5 and 4 name the same thing differently
MERGE = ["merge-bin", "--pad-to-size"] if subprocess.run(["python", "-c", "import esptool; print(esptool.__version__)"], capture_output=True, text=True).stdout[:2] != "4." else ["merge_bin", "--fill-flash-size"]
T = 1798300000                                              # 2026-12-26 15:46:40 UTC


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


C = r'''
#include <stdio.h>
#include <string.h>
#include "rtc_battery.h"
#include "timelink.h"
static void judge(const char* name, cell_t c, int stopped, int runs, long gap, tk_power_t p) {
    cell_judge(&c, stopped, runs, gap, p);
    printf("%s %s set%d\n", name, c.cell == CELL_OK ? "ok" : c.cell == CELL_BAD ? "missing" : "unknown", c.was_set);
}
int main(void) {
    char l[400];
    tl_cmd_t c;
    while (fgets(l, sizeof l, stdin)) {
        l[strcspn(l, "\n")] = 0;
        if (!l[0]) break;
        tl_parse(l, &c);
        printf("%d|%lld|%s|%s|%s|%d|%s\n", c.kind, (long long)c.utc, c.zone, c.rule, c.iana, c.mode, c.kind == TL_BAD ? c.why : "");
    }
    uint8_t w[1 + PCF_LEN], a[1 + CELL_LEN];
    int64_t raw, utc;
    int off, k, bad = 0;
    for (int64_t t = TZ_SINCE; t < 4102444800LL; t += 86399 * 7 + 13) {
        pcf_encode(t, w);
        if (pcf_decode(w + 1, &raw, &utc, &off) != PCF_OK || utc != t) bad++;
        cell_stamp(t, a);
        if (cell_gap(a + 1, t + 400) != 400 || cell_gap(a + 1, t) != 0 || cell_gap(a + 1, t + 20 * 86400) != 20 * 86400) bad++;
    }
    printf("rtc and stamp round trips bad %d\n", bad);
    pcf_encode(1798300000 + 3600, w); w[1] = 0x84;          /* local time, UTC+01:00, as releases up to P1V1R6 wrote it */
    k = pcf_decode(w + 1, &raw, &utc, &off);
    printf("local %d %lld %d\n", k, (long long)utc, off);
    pcf_encode(1798300000 - 34200, w); w[1] = 0x80 | (-38 & 0x7F);
    k = pcf_decode(w + 1, &raw, &utc, &off);
    printf("local %d %lld %d\n", k, (long long)utc, off);
    w[1] = 0x00; printf("foreign %d\n", pcf_decode(w + 1, &raw, &utc, &off));
    w[1] = PCF_UTC; w[2] |= 0x80; printf("stopped %d\n", pcf_decode(w + 1, &raw, &utc, &off));
    uint8_t none[4] = {0x80, 0x80, 0x80, 0x80};
    printf("no stamp %lld\n", (long long)cell_gap(none, 1798300000));
    cell_t set = {1, 1, CELL_UNKNOWN}, fresh = {0, 0, CELL_UNKNOWN}, badc = {1, 0, CELL_BAD}, unarmed = {1, 0, CELL_UNKNOWN}, okc = {1, 1, CELL_OK};
    judge("first-start", fresh, 1, 0, -1, TK_POWER_LOST);
    judge("lost-its-time", set, 1, 0, -1, TK_POWER_LOST);
    judge("ran-on-off-10min", set, 0, 1, 600, TK_POWER_LOST);
    judge("ran-on-off-20s", set, 0, 1, 20, TK_POWER_LOST);
    judge("reset-button", set, 0, 1, 2, TK_POWER_KEPT);
    judge("power-kept-long", set, 0, 1, 90000, TK_POWER_KEPT);
    judge("set-by-analyzer", unarmed, 0, 1, 600, TK_POWER_LOST);
    judge("cannot-tell-10min", set, 0, 1, 600, TK_POWER_UNKNOWN);
    judge("cannot-tell-2h", set, 0, 1, 7200, TK_POWER_UNKNOWN);
    judge("bad-then-10min", badc, 0, 1, 600, TK_POWER_UNKNOWN);
    judge("bad-reset-button", badc, 0, 1, 2, TK_POWER_UNKNOWN);
    judge("ok-then-lost", okc, 1, 0, -1, TK_POWER_LOST);
    return 0;
}
'''


def host():
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc:
        print("skip  no C compiler on this host")
        return
    good = [clocklink.line(T, z, m).strip() for z, m in (("Europe/Berlin", "pc"), ("America/Argentina/ComodRivadavia", "fix"),
                                                          ("Asia/Gaza", "auto"), ("America/Nuuk", "pc"), ("Etc/GMT+12", "pc"))]
    longest = max((clocklink.line(T, z, "auto") for z in clocklink.db()["zones"]), key=len)
    ok(len(longest) < 200, "the longest line fits the board's buffer (%d of 200)" % len(longest))
    b = good[0]
    def again(s):
        return "%s *%04X" % (s, clocklink.crc(s.encode()))
    body = b[:b.rindex(" *")]
    bad = [b.replace("Berlin", "Berlim"), b[:-1], b[:-1] + "x", "settime", "settime *FFFF", "settime 1 *", again("settime 5 UTC UTC0 2026f pc"),
           again(body.replace("CET-1CEST", "C1")), again(body.replace(" pc", " px")), again(body + " more"), again("settime %d UTC UTC0 2026f" % T)]
    other = ["hello", "clock", "settim 1", "CLOCK?"]
    tmp = tempfile.mkdtemp()
    try:
        src = os.path.join(tmp, "t.c")
        open(src, "w").write(C)
        exe = os.path.join(tmp, "t")
        subprocess.check_call([gcc, "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-I", os.path.join(KEEP, "include"), src]
                              + [os.path.join(KEEP, f) for f in ("tz.c", "tz_data.c", "timelink.c")] + ["-o", exe])
        r = subprocess.run([exe], input="\n".join(["clock?"] + good + bad + other + [longest.strip(), "x" * 390]) + "\n\n", capture_output=True, text=True)
        out = r.stdout.strip().splitlines()
        ok(r.returncode == 0, "no memory fault in the boards' code (address and undefined behaviour checks) %s" % r.stderr[:200])
    finally:
        shutil.rmtree(tmp)
    db = clocklink.db()
    want = ["2|%d|%s|%s|%s|%d|" % (T, z, db["rules"][db["zones"][z]], db["iana"], m) for z, m in
            (("Europe/Berlin", 0), ("America/Argentina/ComodRivadavia", 1), ("Asia/Gaza", 2), ("America/Nuuk", 0), ("Etc/GMT+12", 0))]
    n = 1 + len(good)
    ok(out[0].startswith("1|") and out[1:n] == want, "the board reads each line as the PC meant it")
    b_out = out[n:n + len(bad)]
    ok(all(x.startswith(("3|", "0|")) for x in b_out) and "damaged" in b_out[0], "damaged, wrong and impossible lines are refused: %s" % ", ".join(sorted({x.split("|")[-1] for x in b_out if x.split("|")[-1]})))
    ok(all(x.startswith("0|") for x in out[n + len(bad):n + len(bad) + len(other)]), "lines for someone else are left alone")
    rest = out[n + len(bad) + len(other) + 2:]
    ok(rest[0] == "rtc and stamp round trips bad 0", "RTC registers and off-time stamp, there and back, to 2099")
    ok(rest[1] == "local 2 %d 60" % T and rest[2] == "local 2 %d -570" % T, "a clock set to local time by an earlier release gives the exact UTC time")
    ok(rest[3:6] == ["foreign 1", "stopped 0", "no stamp -1"], "set by others, stopped, never stamped: told apart")
    ok(rest[6:] == ["first-start unknown set0", "lost-its-time missing set0", "ran-on-off-10min ok set1", "ran-on-off-20s unknown set1", "reset-button unknown set1",
                    "power-kept-long unknown set1", "set-by-analyzer unknown set1", "cannot-tell-10min unknown set1", "cannot-tell-2h ok set1",
                    "bad-then-10min unknown set1", "bad-reset-button missing set1", "ok-then-lost missing set0"], "RTC battery judgement in 12 cases")
    f = clocklink.findings
    ok(any("another zone" in x for x in f({"rtc": "ok", "raw": str(T + 3600), "battery": "ok"}, T)) and any("was right" in x for x in f({"rtc": "ok", "raw": str(T + 1)}, T))
       and any("41 min behind" in x for x in f({"rtc": "ok", "raw": str(T - 2460)}, T)), "findings: whole hours, right, drift")


def emulator():
    q = find_qemu()
    py = os.environ.get("FACTORY_PYTHON", sys.executable)
    if not q or not shutil.which("idf.py") or subprocess.run([py, "-c", "import esptool, tzlocal"], capture_output=True).returncode:
        print("skip  emulator part: needs idf.py on the PATH, ESP-IDF's QEMU, esptool and tzlocal")
        return
    app = os.path.join(HERE, "clock_app")
    tmp = tempfile.mkdtemp()
    r = subprocess.run(["idf.py", "-C", app, "-B", os.path.join(tmp, "b"), "-D", "SDKCONFIG=" + os.path.join(tmp, "sdkconfig"), "build"], capture_output=True, text=True)
    if r.returncode:
        ok(False, "the test app builds: %s" % (r.stdout + r.stderr)[-1500:])
        return
    flash = os.path.join(tmp, "flash.bin")
    subprocess.check_call(["python", "-m", "esptool", "--chip", "esp32", *MERGE, "4MB", "-o", flash, "@flash_args"],
                          cwd=os.path.join(tmp, "b"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def start(*args, tz="Europe/Berlin", log=None):
        """one start of the emulated board; the given factory commands one after the other; their output"""
        port = free_port()
        p = subprocess.Popen([q, "-nographic", "-machine", "esp32", "-m", "4M", "-drive", "file=%s,if=mtd,format=raw" % flash, "-monitor", "none",
                              "-serial", "tcp:127.0.0.1:%d,server,nowait" % port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(4)
        out = []
        for a in args:
            r = subprocess.run([py, os.path.join(ROOT, "tools", "factory.py")] + a + ["--port", "socket://127.0.0.1:%d" % port],
                               capture_output=True, text=True, env=dict(os.environ, TZ=tz), timeout=60)
            out.append((r.returncode, r.stdout + r.stderr))
            time.sleep(0.5)
        p.terminate()
        p.wait()
        return out

    (rc, t), (rc2, t2), (rc3, t3) = start(["settime"], ["settime"], ["settime", "--zone", "Asia/Kathmandu"])
    ok(rc == 0 and "had stopped" in t and "zone Europe/Berlin" in t and re.search(r"clock set: \S+ \S+\+0[12]:00,", t), "settime: a clock that never ran is set, in the PC's zone")
    ok(rc2 == 0 and "the RTC was right" in t2, "settime again: the RTC was right")
    ok(rc3 == 0 and "+05:45, zone Asia/Kathmandu\n" in t3 and "keeps this zone" in t3, "settime --zone: the board keeps that zone, and that is said")
    (rc, t), (rc2, t2) = start(["log", "--seconds", "4"], ["settime"], tz="America/New_York")
    ok("battery=ok" in t and "TGXS settime: ok" in t and "zone=Asia/Kathmandu fixed=1 kept=1" in t, "second start: the clock went on, battery ok; the zone is still there; 'log' sets the time on the way")
    ok(rc2 == 0 and "zone Asia/Kathmandu\n" in t2 and "keeps this zone" in t2 and "settime --zone auto" in t2, "a PC in another zone does not change a zone the board keeps; the way back is named")
    (rc, t), (rc2, t2) = start(["settime"], ["settime", "--zone", "auto"], tz="America/New_York")
    ok(rc == 0 and "had stopped" in t and "missing or empty" in t, "third start: the time was lost, battery missing or empty")
    ok(rc2 == 0 and re.search(r"-0[45]:00, zone America/New_York\n", t2), "settime --zone auto: the board follows the PC's zone again")
    (rc, t), (rc2, t2) = start(["-v", "settime"], ["settime"])
    ok(rc == 0 and "still held local time (UTC+60 min" in t and "it holds UTC now" in t, "fourth start: a clock in local time is rewritten to UTC")
    m = re.search(r"stack=(\d+)", start(["-v", "settime"])[0][1])
    ok(m and int(m.group(1)) >= 1024, "clock task: %s of 4096 bytes of its stack never used" % (m and m.group(1)))
    shutil.rmtree(tmp)


PORT = r"""
// a board on a stand-in for the serial port: it knows one zone it may keep, as boards/esp32/timekeep does
window.sent = []; window.kept = "";
Object.defineProperty(navigator, "serial", { value: { requestPort: async () => {
  let out; const enc = new TextEncoder(), dec = new TextDecoder();
  const answer = (l) => out.enqueue(enc.encode(l + "\n"));
  return { open: async () => {}, close: async () => {}, setSignals: async () => {},
    readable: new ReadableStream({ start: (c) => { out = c; } }),
    writable: new WritableStream({ write: (b) => { const s = dec.decode(b);
      if (s.includes("clock?")) answer("TGXS clock: board=ws43b app=smoketest rtc=stopped battery=unknown was=- raw=0");
      const m = /^settime (\d+) (\S+) \S+ \S+ (\w+) \*/.exec(s);
      if (m) { sent.push(m[3] + " " + m[2]); if (m[3] === "fix") kept = m[2]; if (m[3] === "auto") kept = "";
        answer("TGXS settime: ok local=2026-12-30T05:00:00+01:00 zone=" + (kept || m[2]) + " fixed=" + (kept ? 1 : 0) + " kept=1 rtc=ok"); } } }) }; } } });
"""


def the_page():
    """docs/settime.html in a browser, with a stand-in for the board: the same words as the command, and the way back"""
    import chrome
    if not chrome.find():
        return print("skip  no Chrome or Chromium: the page is not tried")
    c = chrome.Page("file://" + os.path.join(ROOT, "docs", "settime.html"))
    try:
        ok(c.wait("typeof timeLine === 'function'"), "settime.html opens")
        c.ask(PORT)
        text = "document.getElementById('out').textContent"

        def go(js, n):
            c.ask(js)
            return c.wait("sent.length >= %d && !document.getElementById('go').disabled" % n)
        ok(go("zone.value = 'Europe/Berlin'; go.click()", 1) and "zone Europe/Berlin." in c.ask(text) and "keeps" not in c.ask(text), "the page sets the clock; the board keeps no zone, so nothing is said of it")
        ok(go("zone.value = 'Africa/Bangui'; fix.checked = true; go.click()", 2) and "The board keeps this zone." in c.ask(text) and c.ask("sent[1]") == "fix Africa/Bangui", "with the tick the board keeps the zone, in the words of the command")
        ok(go("zone.value = 'Europe/Berlin'; fix.checked = false; go.click()", 3) and "zone Africa/Bangui." in c.ask(text) and "Europe/Berlin was not taken" in c.ask(text), "a board that keeps another zone than the one chosen: said")
        c.ask("lang = 'de', texts()")
        ok(go("follow.click()", 4) and c.ask("sent[3]").startswith("auto ") and c.ask("kept") == "" and "behält" not in c.ask(text), "one click, and the board follows the PC's zone again")
        ok("Zone behalten, auch wenn" in c.ask("document.body.textContent"), "in German: the same in simple words")
    finally:
        c.close()


def main():
    host()
    the_page()
    emulator()
    print("test_clock: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
