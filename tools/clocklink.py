# Target-XS - the PC's side of the clock line (boards/esp32/timekeep/include/timelink.h): zone, line, findings
# Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Used by tools/factory.py; without a board in it, so it can be tested alone."""
import json
import os
import re
import time

HERE = os.path.dirname(os.path.abspath(__file__))
_DB = None


def db():
    global _DB
    if _DB is None:
        with open(os.path.join(HERE, "..", "catalog", "timezones.json"), encoding="utf-8") as f:
            _DB = json.load(f)
    return _DB


def pc_zone():
    """the PC's zone as an IANA name (on Windows translated from its own name), or None"""
    try:
        import tzlocal
        name = tzlocal.get_localzone_name()
    except Exception:
        return None
    return name if name in db()["zones"] else None


def find_zone(text):
    """the database's spelling of a zone name, or None and names that contain the text"""
    zones = db()["zones"]
    low = text.strip().lower().replace(" ", "_")
    for z in zones:
        if z.lower() == low:
            return z, []
    return None, [z for z in zones if low and low in z.lower()][:8]


def crc(data):
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return c


def line(utc, zone, mode):
    """'settime ...' for a whole second, a zone of the database, and pc | fix | auto"""
    d = db()
    s = "settime %d %s %s %s %s" % (utc, zone, d["rules"][d["zones"][zone]], d["iana"], mode)
    return "%s *%04X\n" % (s, crc(s.encode("ascii")))


def fields(text):
    """'k=v k=v' as a dictionary"""
    return dict(re.findall(r"(\S+?)=(\S*)", text))


def span(s):
    s = abs(int(s))
    if s < 120:
        return "%d s" % s
    if s < 7200:
        return "%d min" % round(s / 60)
    if s < 172800:
        return "%d h %d min" % (s // 3600, s % 3600 // 60)
    return "%d days" % (s // 86400)


def findings(c, now):
    """what a clock line says about the clock before it is set, one sentence per item; now: the PC's UTC time"""
    out = []
    st = c.get("rtc", "")
    raw, was = int(c.get("raw", 0)), c.get("was", "-")
    pc_off = int(time.localtime(now).tm_gmtoff or 0)
    if st == "none":
        out.append("this board has no RTC: it keeps the time until its next restart")
    elif st == "no_answer":
        out.append("the RTC does not answer")
    elif st == "stopped":
        out.append("the RTC had stopped: it was never set, or it was without power")
    else:
        d = raw - now
        if st == "foreign":
            if abs(d - pc_off) <= 120 and pc_off:
                out.append("the RTC was set by other software, to this PC's local time (%+d min from UTC)" % (pc_off // 60))
            else:
                out.append("the RTC was set by other software; read as UTC it is %s %s" % (span(d), "ahead" if d > 0 else "behind"))
        elif abs(d) <= 2:
            out.append("the RTC was right")
        elif abs(d) >= 1800 and abs(abs(d) % 900 - 450) >= 448:
            out.append("the RTC was %s %s, to the second: set from a clock in another zone, or as local time" % (span(d), "ahead" if d > 0 else "behind"))
        else:
            out.append("the RTC was %s %s" % (span(d), "ahead" if d > 0 else "behind"))
    if was != "-":
        out.append("at its last start it still held local time (UTC%+d min, set by an earlier release); it holds UTC now" % int(was))
    b = c.get("battery")
    if b == "ok":
        out.append("RTC battery: ok, the clock went on while the board was off")
    elif b == "missing":
        out.append("RTC battery: missing or empty, the clock lost its time while the board was off")
    elif b == "unknown":
        out.append("RTC battery: not judged yet; that takes a time without power after the clock was set")
    return out
