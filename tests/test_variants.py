#!/usr/bin/env python3
# Target-XS - known, to the doctor, or foreign: fingerprints judged against the released variants
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""No board needed. The recordings are made up from the released variants, with the swings measured on our boards on 2026-12-28."""
import copy
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import tgxs                                                         # noqa: E402
import variants as V                                                # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


RAWS = tgxs.raw_all()
DS = {i: tgxs.resolve(i, RAWS) for i in RAWS}
VS = V.released()


def rec(board, cold=False, **over):
    """a recording as the analyzer makes it, of the released variant `first`"""
    m = dict(next(v for v in VS if v["board"] == board and v["variant"] == "first")["marks"])
    d = DS[board]
    pins = dict(t.split(":") for t in m.pop("pins").split())
    swing, rest = V.swinging(d)
    pins.update({str(p): "u" if cold else "d" for p in swing})
    pins.update({str(p): "x" if cold else "o" for p in rest})
    out = {"chip": "%s rev %s package %s cores 2" % (m["chip"], m["chip.revision"], m["chip.package"]),
           "flash": "id %s, %s KB" % (m["flash.id"], m["flash.kb"]), "psram": m.get("psram", "not looked for"), "usb": m["usb"] + " "}
    for k, v in m.items():
        if k.endswith(".touch"):
            out[k[:-6]] = " ".join(sorted(m[k[:-6]].split() + ["14" if cold else "5D"]))
        elif k == "gt911":
            out["gt911.14" if cold else "gt911.5D"] = v
        elif k.startswith("panel.") or k.startswith("qmi8658"):
            out[k] = v
    out["pins"] = " ".join("%s:%s" % p for p in pins.items())
    out.update(over)
    return {"tool": "Target-XS P1V1R20", "board": board, "result": board, "marks": out}


def pin(r, n, c):
    r = copy.deepcopy(r)
    r["marks"]["pins"] = " ".join("%d:%s" % (n, c) if t.split(":")[0] == str(n) else t for t in r["marks"]["pins"].split())
    return r


def judged(r):
    return V.judge(r, DS[r["board"]], VS)


def rules():
    ok(sorted(v["board"] for v in VS) == sorted(DS) and {v["board"] for v in VS if v["evidence"] != "tested"} == {"cyd2usb"},
       "every board has one released variant, tested; only the Yellow Board, sold with one of two displays, is looked at each time")
    ok(not any(len(x) == 12 and all(c in "0123456789ABCDEF" for c in x) for v in VS for x in open(v["_file"]).read().replace('"', " ").split()),
       "no released file names a device")
    for b in sorted(DS):
        want = "documented" if b == "cyd2usb" else "known"
        ok(judged(rec(b))["verdict"] == want and judged(rec(b, cold=True))["verdict"] == want, "%s: %s after the Smoketest and cold" % (b, want))
    r = rec("ws28b", cold=True)
    r["tool"], r["marks"]["qmi8658.6B"] = "Target-XS P1V1R11", "05 05"
    ok(judged(r)["verdict"] == "known", "a recording of P1V1R11 with the sensor's register read twice is understood")
    r["tool"] = "Target-XS P1V1R20"
    ok(judged(r)["findings"][0][0] == "qmi8658.6B", "from P1V1R12 on the same bytes are another revision, and a finding")
    j = judged(rec("ws28b", flash="id C84018, 16384 KB"))
    ok(j["verdict"] == "doctor" and [f[0::3] for f in j["findings"]] == [("flash.id", "variant")], "another maker of the flash: to the doctor, speaks for a variant")
    j = judged(pin(rec("ws28b"), 8, "u"))
    ok(j["verdict"] == "doctor" and j["findings"] == [("pin 8", "o", "u", "board")], "another pin: to the doctor, speaks for a board of its own")
    ok("display" in V.words(j["findings"][0], DS["ws28b"]) or "not used" in V.words(j["findings"][0], DS["ws28b"]), "and says what the pin is for: " + V.words(j["findings"][0], DS["ws28b"]))
    r = rec("ws43b")
    r["marks"]["i2c.8.9"] = "51 5D 6B"
    ok([f[0] for f in judged(r)["findings"]] == ["i2c.8.9"], "a part nobody knows on the bus: to the doctor")
    ok(judged(rec("ws28b", **{"i2c.15.7": "20 36 51 5D 6B"}))["verdict"] == "known", "a battery gauge the user added is no finding: it is reported as an added part")
    r["marks"]["i2c.8.9"] = "51"
    ok([f[0] for f in judged(r)["findings"]] == ["i2c.8.9.touch"], "a touch controller that answers at neither address is a finding")
    j = judged(rec("fnk0114s", **{"panel.D3": "00 00 94 88 00"}))
    ok(("panel", "00 77 96", "not recognised", "board") in j["findings"], "another panel: speaks for a board of its own")
    r = rec("ws28b")
    del r["marks"]["usb"]
    ok(judged(r)["verdict"] == "known", "a PC that does not say the USB part changes nothing")
    ok(V.judge(rec("ws28b"), DS["ws28b"], [])["verdict"] == "doctor", "a board without a released variant: every device goes to the doctor")
    paper = dict(next(v for v in VS if v["board"] == "ws28b"), variant="paper", evidence="documented")
    paper["marks"] = dict(paper["marks"], **{"flash.id": "C84018"})
    ok(V.judge(rec("ws28b", flash="id C84018, 16384 KB"), DS["ws28b"], VS + [paper])["verdict"] == "documented", "known from papers only: not taken for known")
    ok(judged(pin(rec("ws28b"), 43, "d"))["verdict"] == "known" and judged(pin(rec("ws28b"), 43, "u"))["verdict"] == "doctor",
       "a pin found low without a pull-up stands for held down or open, not for held up")


def confusion():
    ds = list(DS.values())
    ok(V.confusions(ds, VS) == [], "no board and no variant can be taken for another")
    b = next(v for v in VS if v["board"] == "fnk0114b")
    twin = dict(b, board="fnk0114s", variant="twin")
    e = V.confusions(ds, VS + [twin])
    ok(any("its own board check stops it: identity of the panel" in x for x in e) and any("the board check of fnk0114b lets it pass" in x for x in e)
       and any("only 0 marks" in x for x in e), "a variant filed under the wrong board is found in three ways")
    e = V.confusions(ds, VS + [dict(b, variant="same")])
    ok(len(e) == 1 and "no mark tells them apart" in e[0], "two variants of a board that nothing tells apart")
    loose = copy.deepcopy(DS["fnk0114b"])
    del loose["guard"]["panel_id"]
    ok(any("the board check of fnk0114b lets it pass" in x for x in V.confusions([loose if d["id"] == "fnk0114b" else d for d in ds], VS)),
       "a board check without the panel's identity would let the sister board pass")


def factory():
    """doctor and release, as a person uses them"""
    tmp = tempfile.mkdtemp()
    gov = os.path.join(tmp, "gov")
    env = dict(os.environ, TGXS_BACKUPS=os.path.join(tmp, "b"), TGXS_GOVERNANCE=gov)
    os.makedirs(os.path.join(tmp, "b", "fingerprints"))

    def put(mac, stamp, r):
        with open(os.path.join(tmp, "b", "fingerprints", "esp32s3_%s_%s.json" % (mac, stamp)), "w") as f:
            json.dump(r, f)

    def run(*a, stdin=""):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "factory.py")] + list(a), input=stdin, capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr
    code = "import sys; sys.path.insert(0, %r); import factory; print(factory._stop_unknown(sys.argv[1], sys.argv[2]))" % os.path.join(ROOT, "tools")

    def stop(mac, dev="ws28b"):
        return subprocess.run([sys.executable, "-c", code, mac, dev], capture_output=True, text=True, env=env).stdout.strip()
    put("B81F3F000001", "20270101T100000Z", rec("ws28b"))
    put("B81F3F000002", "20270101T110000Z", rec("ws28b", flash="id C84018, 16384 KB"))
    foreign = dict(rec("ws43b", resembles="m5cores3l (axp2101 answers)"), board=None, result="none")
    put("B81F3F000003", "20270101T120000Z", foreign)
    rc, t = run("doctor")
    ok(rc == 1 and "000001  ws28b     20270101T100000Z  known: variant first (tested)" in t and "TO THE DOCTOR, nearest is variant first" in t
       and "speaks for a variant: flash (maker, type, size code): C84018, known is 204018" in t and "FOREIGN" in t and "resembles the planned board m5cores3l" in t,
       "factory doctor: one known, one to the doctor with its difference, one foreign")
    ok(stop("B8:1F:3F:00:00:01") == "None" and stop("B8:1F:3F:00:00:09") == "None" and "factory doctor" in stop("B8:1F:3F:00:00:02")
       and "none of our boards" in stop("B8:1F:3F:00:00:03"), "flash is stopped for a device with the doctor and for a foreign one, not for a known one or one never looked at")
    rc, t = run("release", "0003")
    ok(rc != 0 and "needs a board file" in t, "a foreign board cannot be released")
    rc, t = run("release", "0001")
    ok(rc != 0 and "known already" in t, "a known one need not be")
    rc, t = run("release", "0002", "--for-all", stdin="ALL\n")
    ok(rc != 0 and "first for the one device" in t, "not for all before it was released for one device")
    for answers, what in (("winbond\nother flash\nyes\n", "without RELEASE"), ("first\nx\nRELEASE\n", "with the name of another variant"), ("winbond\n\nRELEASE\n", "without a reason"), ("", "without an answer")):
        rc, t = run("release", "0002", stdin=answers)
        ok(rc != 0 and "not released" in t and "TO THE DOCTOR" in run("doctor", "0002")[1], "release %s: nothing changes" % what)
    rc, t = run("release", "0002", stdin="winbond\nother flash maker, print and plugs the same\nRELEASE\n")
    fs = glob.glob(os.path.join(tmp, "b", "released", "*.yaml"))
    ok(rc == 0 and len(fs) == 1 and stop("B8:1F:3F:00:00:02") == "None" and "released for this device only" in run("doctor", "0002")[1], "released for one device: it is known now")
    put("B81F3F000004", "20270102T100000Z", rec("ws28b", flash="id C84018, 16384 KB"))
    ok("TO THE DOCTOR" in run("doctor", "0004")[1], "its twin still goes to the doctor")
    put("B81F3F000002", "20270102T110000Z", pin(rec("ws28b", flash="id C84018, 16384 KB"), 8, "u"))
    ok("TO THE DOCTOR" in run("doctor", "0002")[1], "the released device itself goes back to the doctor when it changes")
    put("B81F3F000002", "20270102T120000Z", rec("ws28b", cold=True, flash="id C84018, 16384 KB"))
    rc, t = run("release", "0002", "--for-all", stdin="ALL\n")
    f = os.path.join(gov, "variants", "ws28b-winbond.yaml")
    ok(rc == 0 and os.path.isfile(f) and "B81F3F" not in open(f).read() and "device" not in V.load(f) and not glob.glob(os.path.join(tmp, "b", "released", "*.yaml")),
       "released for all: a file in the governance folder, without the device")
    ok("known: variant winbond (tested)" in run("doctor", "0004")[1], "and the twin is known")
    shutil.rmtree(tmp)


def documented():
    """a variant from papers: the first device proves it and gives it its evidence"""
    tmp = tempfile.mkdtemp()
    gov = os.path.join(tmp, "gov", "variants")
    os.makedirs(gov)
    os.makedirs(os.path.join(tmp, "b", "fingerprints"))
    p = dict(next(v for v in VS if v["board"] == "ws28b"), variant="paper", evidence="documented", seen="the vendor's change list")
    p["marks"] = dict(p["marks"], **{"flash.id": "C84018"})
    f = os.path.join(gov, "ws28b-paper.yaml")
    open(f, "w").write(V.dump(p))
    json.dump(rec("ws28b", flash="id C84018, 16384 KB"), open(os.path.join(tmp, "b", "fingerprints", "esp32s3_B81F3F000005_20270101T100000Z.json"), "w"))
    env = dict(os.environ, TGXS_BACKUPS=os.path.join(tmp, "b"), TGXS_GOVERNANCE=os.path.dirname(gov))
    run = lambda *a, i="": subprocess.run([sys.executable, os.path.join(ROOT, "tools", "factory.py")] + list(a), input=i, capture_output=True, text=True, env=env)   # noqa: E731
    r = run("doctor")
    ok("TO THE DOCTOR" in r.stdout and "from papers only" in r.stdout, "doctor: known from papers only")
    a, b = run("release", "0005", i="measured, fits the papers\nRELEASE\n"), run("release", "0005", "--for-all", i="ALL\n")
    ok(a.returncode == 0 and b.returncode == 0 and V.load(f)["evidence"] == "tested", "released: the same variant, now tested" + (a.stderr + b.stderr)[-300:])
    shutil.rmtree(tmp)


def looked_at():
    """the probe's first step: the pins alone, before anything is asked"""
    import factory as F
    F.MARKS = F.RELEASED = os.path.join(tempfile.gettempdir(), "tgxs-none")
    target = {"esp32": ["cyd2usb", "fnk0114b", "fnk0114s"], "esp32s3": ["ws28b", "ws43b"]}
    for b in sorted(DS):
        ids = target[DS[b]["chip"]["target"]]
        for cold in (False, True):
            m = {k: v for k, v in rec(b, cold)["marks"].items() if k in ("pins", "chip", "flash", "psram")}
            f = F._pins_fit(m, ids, "X")
            ok([x[1] for x in f if x[0] == 0] == [b] and f[1][0] >= (2 if {b, f[1][1]} == {"cyd2usb", "fnk0114b"} else 5),      # the Yellow Board is wired like the small Freenove but for two pins
               "%s%s: its pins fit it, and not %s (%d marks apart)" % (b, ", cold" if cold else "", f[1][1], f[1][0]))
    m = pin(rec("ws28b"), 8, "u")["marks"]
    f = F._pins_fit(m, target["esp32s3"], "X")
    ok(f[0][:2] == (1, "ws28b") and "pin 8" in f[0][2][0], "one pin apart: nothing is asked, the nearest board and the pin are named")
    m = rec("ws28b")["marks"]
    m["pins"] = " ".join("%s:d" % t.split(":")[0] for t in m["pins"].split())
    ok(F._pins_fit(m, target["esp32s3"], "X")[0][0] > 10, "a board with other wiring fits none")

    class Esp:                                              # what the PC asks of the boot loader
        def flash_id(self):
            return 0x184020

    class Cmds:
        attach_flash = staticmethod(lambda e: None)
    x = F._probe_pc_marks(Cmds, Esp(), ["Wi-Fi", "Embedded PSRAM 8MB (AP_3v3)"])
    ok(x == {"flash": "id 204018, 16384 KB", "psram": "octal 8192 KB"}, "flash and PSRAM read by the PC look like the analyzer's: %s" % x)


rules()
confusion()
looked_at()
factory()
documented()
print("test_variants: %d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
