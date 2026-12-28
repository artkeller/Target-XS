#!/usr/bin/env python3
# Target-XS - is this board one we know? A fingerprint judged against the released variants of its board
# Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
Used by factory.py (analyze, marks, doctor, release, flash) and tgxs.py (check). The rules are in
governance/policies/board-variants.md; a released variant is a file in governance/variants/.

A mark is one measured fact of a board. Its class says what it is good for:
  board    another value speaks for a board of its own: chip, flash size, PSRAM, the panel's identity, the wiring (pins)
  variant  another value speaks for a variant: maker of the flash, chip revision, a part that is there or not, its revision
  swing    depends on what ran before: the address and the interrupt line of a touch controller that takes its address at
           its reset. Known values are no finding
  restless not the same twice: an analog pin. Written down, never judged
Nothing here accepts anything by itself: what differs from every released variant is a finding for a person."""
import glob
import json
import os
import re

import yaml

import tgxs

KEYS = ("kind", "board", "variant", "evidence", "seen", "by", "date", "reason", "marks")
EVIDENCE = ("tested", "reported", "documented")     # documented: from papers only; the first device still goes to the doctor
WORDS = {"u": "held up", "d": "held down", "o": "open", "l": "low", "x": "not steady", "1": "reads 1", "0": "reads 0"}


def folders(root=tgxs.ROOT):
    """where released variants are: this repository's, and a governance folder of the user's own"""
    out = [os.path.join(root, "governance", "variants")]
    own = os.environ.get("TGXS_GOVERNANCE")
    if own and os.path.abspath(own) != os.path.abspath(os.path.join(root, "governance")):
        out.append(os.path.join(os.path.abspath(own), "variants"))
    return out


def load(path):
    with open(path, encoding="utf-8") as f:
        v = yaml.safe_load(f)
    if not isinstance(v, dict):
        raise SystemExit("variants: %s is no variant file" % path)
    miss = [k for k in KEYS if v.get(k) in (None, "")]
    if miss or v["kind"] != "board-variant" or v["evidence"] not in EVIDENCE or not isinstance(v["marks"], dict):
        raise SystemExit("variants: %s: %s" % (path, "lacks " + ", ".join(miss) if miss else "kind, evidence or marks is wrong"))
    v["marks"] = {str(k): str(x) for k, x in v["marks"].items()}
    v["_file"] = path
    return v


def released(root=tgxs.ROOT):
    return [load(p) for d in folders(root) for p in sorted(glob.glob(os.path.join(d, "*.yaml")))]


# ---- from a recording to marks -------------------------------------------------------------------------
def _found(raw, want):
    """whether the bytes `want` are in the answer at any bit offset, as the board check looks for them (devguard.c)"""
    a, w = int.from_bytes(raw, "big"), int.from_bytes(want, "big")
    n, k = 8 * len(raw), 8 * len(want)
    return any((a >> (n - k - i)) & ((1 << k) - 1) == w for i in range(n - k + 1))


def _hex(s):
    try:
        return bytes.fromhex(s.replace(" ", ""))
    except ValueError:
        return b""


def swinging(d):
    """(pins that depend on what ran before, restless pins) of a board, from its file: nobody has to list them"""
    t, s = d["touch"], d["sound"]
    swing = {t["int"]} if len(t.get("addrs", [])) > 1 and isinstance(t.get("int"), int) and t["int"] >= 0 else set()
    return swing, {s["dac_gpio"]} if s["kind"] == "dac" else set()


def _parts(root=tgxs.ROOT):
    return {a["addr"] for o in tgxs.options(root) for a in o["addrs"]}


def marks(rec, d, root=tgxs.ROOT):
    """a recording as {mark: value}, only what can be judged on this board; pins as "pin 12": "o" """
    m, out = rec["marks"], {}
    x = re.match(r"(\S+) rev (\S+) package (\d+)", m.get("chip", ""))
    if x:
        out.update({"chip": x.group(1), "chip.revision": x.group(2), "chip.package": x.group(3)})
    x = re.match(r"id (\w+), (\d+) KB", m.get("flash", ""))
    if x:
        out.update({"flash.id": x.group(1), "flash.kb": x.group(2)})
    if m.get("psram") and m["psram"] != "not looked for":
        out["psram"] = m["psram"]
    x = re.search(r"Embedded PSRAM \S+ \(([^)]+)\)", m.get("esptool", ""))
    if x:
        out["psram.maker"] = x.group(1)
    x = re.match(r"([0-9A-F]{4}:[0-9A-F]{4})", m.get("usb", ""))
    if x:
        out["usb"] = x.group(1)
    swing, restless = swinging(d)
    for t in m.get("pins", "").split():
        n, _, c = t.partition(":")
        if n.isdigit() and c and c != "-" and int(n) not in swing | restless:
            out["pin " + n] = c
    touch = {"%02X" % a for a in d["touch"].get("addrs", [])}
    for k, v in m.items():
        if re.fullmatch(r"i2c\.\d+\.\d+", k):
            seen = [] if v == "none" else v.split()
            if len(touch) > 1:
                out[k + ".touch"] = "answers" if touch & set(seen) else "no answer"
                seen = [a for a in seen if a not in touch]
            # a part the user may add is not the board's: it is reported as an added part (catalog/options)
            free = _parts(root) - tgxs.taken(d)
            out[k] = " ".join(a for a in seen if int(a, 16) not in free) or "none"
        elif re.fullmatch(r"panel\.[0-9A-F]{2}", k):
            out[k] = v
        elif re.fullmatch(r"[a-z0-9_]+\.[0-9A-F]{2}", k) and not k.startswith("panel"):
            what, addr = k.split(".")
            b = v.split()
            if "P1V1R11" in rec.get("tool", "") and what == "qmi8658" and len(b) == 2 and b[0] == b[1]:
                v = b[0] + " ?"                 # R11 read two bytes at once; without its start-up the part gives the first twice
            out[what if addr in touch and len(touch) > 1 else k] = v
    pid = d["guard"].get("panel_id")
    raw = m.get("panel.%02X" % pid["cmd"]) if pid else None
    if raw:
        hit = next((w for w in [pid["expect"]] + pid.get("also", []) if _found(_hex(raw), bytes(w))), None)
        out["panel"] = " ".join("%02X" % b for b in hit) if hit else "not recognised"
    return out


def kind(k):
    """'board' or 'variant': what a difference in this mark speaks for"""
    return "board" if k in ("chip", "flash.kb", "psram", "panel") or k.startswith("pin ") else "variant"


def same(a, b):
    """equal values; ? stands for a byte that could not be read"""
    if a == b:
        return True
    x, y = a.split(), b.split()
    return len(x) == len(y) and "?" in x + y and all(p == q or "?" in (p, q) for p, q in zip(x, y))


def unpack(ms):
    """the marks of a variant file: the pins are one line there"""
    out = {k: v for k, v in ms.items() if k != "pins"}
    out.update({"pin " + t.split(":")[0]: t.split(":")[1] for t in ms.get("pins", "").split()})
    return out


def pack(ms):
    pins = sorted((int(k[4:]), v) for k, v in ms.items() if k.startswith("pin "))
    out = {k: ms[k] for k in sorted(ms) if not k.startswith("pin ")}
    out["pins"] = " ".join("%d:%s" % p for p in pins)
    return out


ONLY_WHERE_SEEN = ("usb", "psram.maker")    # the PC says them, and not every PC does


def _pin_same(a, b):
    """l: a pin found low that was not pulled up (a line of CAN or RS485 on another board): held down or open, not known which"""
    return a == b or "l" in (a, b) and {a, b} <= {"l", "d", "o"}


def differences(known, now):
    """[(mark, known value, value now, class)]: every mark the variant states; what it does not state is no finding"""
    out = []
    for k in sorted(known, key=lambda z: (kind(z), z.split()[0], int(z[4:]) if z.startswith("pin ") else 0)):
        if k not in now and k in ONLY_WHERE_SEEN:
            continue
        v = now.get(k, "not there")
        if not (_pin_same if k.startswith("pin ") else same)(known[k], v):
            out.append((k, known[k], v, kind(k)))
    return out


def judge(rec, d, vs, root=tgxs.ROOT):
    """{verdict: known | documented | doctor, variant, findings, notes} for a recording whose board check named board d"""
    now = marks(rec, d, root)
    mine = [v for v in vs if v["board"] == d["id"]]
    best = None
    for v in mine:
        f = differences(unpack(v["marks"]), now)
        rank = (len([x for x in f if x[3] == "board"]), len(f), EVIDENCE.index(v["evidence"]), "device" not in v)
        if best is None or rank < best[0]:
            best = (rank, v, f)
    if best is None:
        return {"verdict": "doctor", "variant": None, "findings": [], "marks": now}
    _, v, f = best
    verdict = "doctor" if f else "documented" if v["evidence"] == "documented" else "known"
    return {"verdict": verdict, "variant": v, "findings": f, "marks": now}


def label(k, d):
    """a mark in words, with what the board file knows of it"""
    if not k.startswith("pin "):
        return {"chip": "chip", "chip.revision": "chip revision", "chip.package": "chip package", "flash.id": "flash (maker, type, size code)",
                "flash.kb": "flash size in KB", "psram": "PSRAM", "psram.maker": "PSRAM maker", "panel": "identity of the panel", "usb": "USB part"}.get(k, k)
    use = [w for p, w in tgxs._pins(d) if p == int(k[4:])]
    return "%s (%s)" % (k, ", ".join(use) if use else "not used by us")


def words(f, d):
    k, a, b, _ = f
    w = (lambda c: WORDS.get(c, c)) if k.startswith("pin ") else (lambda c: c)
    return "%s: %s, known is %s" % (label(k, d), w(b), w(a))


# ---- no board taken for another ----------------------------------------------------------------------------
def stopped(ms, g, d, own):
    """why board d's check (guard g) stops a board with the marks ms, or None: nothing measured speaks against it.
    own: d is the board ms belong to, so its panel was asked on the right pins"""
    if ms.get("chip") and ms["chip"] != g["chip"]:
        return "chip"
    if int(ms.get("flash.kb", 1 << 30)) < g.get("min_flash_mb", 0) * 1024:
        return "flash size"
    mb = int((re.search(r"(\d+) KB", ms.get("psram", "")) or [0, 0])[1]) // 1024
    if g.get("min_psram_mb", 0) and "psram" in ms and mb < g["min_psram_mb"]:
        return "PSRAM"
    for p in g.get("pulled_up", []):
        if ms.get("pin %d" % p, "u") != "u":
            return "pin %d is not held up" % p
    for p in g.get("not_pulled_up", []):
        if ms.get("pin %d" % p) == "u":
            return "pin %d is held up" % p
    bus = d.get("i2c")
    for x in g.get("i2c_ids", []) if bus else []:
        seen = ms.get("i2c.%d.%d" % (bus["sda"], bus["scl"]))
        if seen is None:
            if any(ms.get("pin %d" % p, "u") != "u" for p in (bus["sda"], bus["scl"])):
                return "no I2C bus on pins %d and %d" % (bus["sda"], bus["scl"])
        elif not {"%02X" % a for a in x.get("addrs", [x.get("addr")])} & set(seen.split()):
            return "no %s" % x["what"]
    pid = g.get("panel_id")
    raw = ms.get("panel.%02X" % pid["cmd"]) if pid else None
    if raw and not any(_found(_hex(raw), bytes(w)) for w in [pid["expect"]] + pid.get("also", [])):
        return "identity of the panel"
    return None


def confusions(ds, vs):
    """every variant against every board check and every other variant: [what could be taken for something else]"""
    by, errs = {d["id"]: d for d in ds}, []
    un = [(v, unpack(v["marks"])) for v in vs]
    for v, ms in un:
        name = "%s, variant %s" % (v["board"], v["variant"])
        if v["board"] not in by:
            errs.append("%s: no such board" % name)
            continue
        own = stopped(ms, by[v["board"]]["guard"], by[v["board"]], True)
        if own:
            errs.append("%s: its own board check stops it: %s" % (name, own))
        for d in ds:
            if d["id"] != v["board"] and stopped(ms, d["guard"], d, False) is None:
                errs.append("%s: the board check of %s lets it pass" % (name, d["id"]))
    for i, (a, x) in enumerate(un):
        for b, y in un[i + 1:]:
            apart = [k for k in set(x) & set(y) if not (_pin_same if k.startswith("pin ") else same)(x[k], y[k])]
            hard = [k for k in apart if kind(k) == "board"]
            pair = "%s, variant %s, and %s, variant %s" % (a["board"], a["variant"], b["board"], b["variant"])
            if a["board"] == b["board"]:
                if a["variant"] == b["variant"]:
                    errs.append("%s: the name is given twice" % pair)
                elif not apart:
                    errs.append("%s: no mark tells them apart" % pair)
            elif len(hard) < 2:
                errs.append("%s: only %d marks of their own tell them apart, two are asked for" % (pair, len(hard)))
    return errs


# ---- writing ---------------------------------------------------------------------------------------------------
def dump(v):
    """a variant file as text"""
    q = lambda s: json.dumps(str(s), ensure_ascii=False)                    # noqa: E731
    L = ["# Target-XS - a released variant of a board (rules: governance/policies/board-variants.md)",
         "# " + tgxs.HEADER.replace("\n", "\n# "), "kind: board-variant", "board: %s" % v["board"], "variant: %s" % v["variant"], "evidence: %s" % v["evidence"]]
    if v.get("device"):
        L.append("device: %s           # released for this one device only; the file stays on this PC" % q(v["device"]))
    L += ["seen: %s" % q(v["seen"]), "by: %s" % q(v["by"]), "date: %s" % q(v["date"]), "reason: %s" % q(v["reason"]),
          "marks:                             # pins: u held up, d held down, o open, l low, 0 and 1 as read"]
    L += ["  %s: %s" % (q(k) if not re.fullmatch(r"[a-z0-9_.A-F]+", k) else k, q(x)) for k, x in pack(unpack(v["marks"])).items()]
    return "\n".join(L) + "\n"
