#!/usr/bin/env python3
# Target-XS - keep the factory firmware before anything of ours is flashed; flash only after that
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/factory.py ports                          the serial ports, boards marked
    python tools/factory.py backup  [--port P]             read the whole flash into backups/ (read only)
    python tools/factory.py list                           the backups, one line each, with the app that starts in it
    python tools/factory.py verify  [--port P] [file.bin]  check a backup (default: the newest): its SHA-256, what is
                                                           inside (bootloader, partition table, apps), and - with the
                                                           board attached - region by region against the MD5s the
                                                           chip computes over its flash (reads no flash data: seconds)
    python tools/factory.py restore [--port P] [file.bin]  write a backup back (asks, the same board only); without
                                                           a file the backup of the attached board, and where there
                                                           are several, it shows what is in them and asks which
    python tools/factory.py settime [--port P] [--zone Z]  set the clock of the board from this PC and say how it was
                                                           found (difference, RTC battery); writes no firmware, needs
                                                           no backup, no restart. Z: an IANA name (Europe/Berlin) fixes
                                                           the zone on the board, auto takes the PC's again
    python tools/factory.py options [--port P]             let the running firmware look for parts you added (a battery
                                                           gauge, ...) and keep the result on the board; writes no
                                                           firmware, needs no backup, no restart
    python tools/factory.py log     [--port P] [--reset]   the board's serial log (Ctrl+C ends); with --reset the
                                                           board restarts first and the log begins at its boot; an app
                                                           with a clock gets the time on the way
    python tools/factory.py analyze [--port P] [--zone Z]  flash the board analyzer, report which board this is, set
                                                           its clock and time zone - with a backup only
                                                           It also records the board's fingerprint in
                                                           backups/fingerprints and compares it with the released
                                                           variants of that board: one that differs goes to the
                                                           doctor, no app is flashed. Best with nothing plugged in
    python tools/factory.py probe   [--port P]             which board is this? Without writing anything: the analyzer runs in
                                                           the board's RAM, after a reset its own firmware runs again;
                                                           no backup needed. It looks at the pins, and asks the parts
                                                           only when the pins fit a board we know. --board <id> or --ask
                                                           ask them nevertheless
    python tools/factory.py marks                          no board needed: the recorded fingerprints, and where they differ
    python tools/factory.py doctor  [device]               no board needed: every device seen - known, to the doctor (in
                                                           what it differs, and what next) or foreign. device: the
                                                           last 4 or more digits of its MAC
    python tools/factory.py release <device> [--for-all]   let a device from the doctor go: first for itself, and when
                                                           the Smoketest runs well there, --for-all: as a file in
                                                           governance/variants. Asks for a name and your reason
    python tools/factory.py flash   [--port P] [--zone Z] [id]  without id: analyze first, then the Smoketest app for the board
                                                           found; with id: flash firmware/smoketest_<id>_<version>.bin
                                                           --app <name or folder>: another app than the Smoketest, built
                                                           with build.sh --app
                                                           - refused without a backup of exactly this board (MAC);
                                                           afterwards the app's board check is read from the log
                                                           and the clock is set
    python tools/factory.py fits    <app>                  no board needed: which boards an app fits, its layout and verdict on each
    python tools/factory.py onboard                        a new board? opens a page that gets to know it: connect, then say what you see
                                                           on its screen; an app only after a complete backup (tools/onboard.py)
    python tools/factory.py studio  [<app>] [...]          no board needed: the files of an app beside the app itself, running on every
                                                           board: change, save, see (tools/studio.py; no name: all apps); live <app>: one file of it
    python tools/factory.py preview <app> [...]            no board needed: the app's screen on every board as pictures (Linux:
                                                           needs gcc; switches: python tools/preview.py)
    python tools/factory.py recal   [--port P]             erase the board's NVS (where the Smoketest keeps its touch
                                                           calibration, and the time zone) and restart: the board calibrates again. Only
                                                           for a board whose file says its touch is calibrated (the
                                                           running app names the board, else the last analyze/flash);
                                                           asks; with a backup only. On the board itself: a finger
                                                           on the screen at start calibrates again as well

A board's clock holds UTC; its local time comes from the zone's rule (catalog/timezones.json), so daylight
saving time follows by itself.

Writing keeps the NVS: a data partition (NVS, PHY data) that the board's partition table already has at the
same place, of the same kind and size, is left as it is; the rest of the image is written. So a calibration
stays over an update and over the board analyzer. Where the board has no such table (the factory firmware,
another app, an empty chip), the image is written whole and the NVS starts empty.

How much it says: -q / --quiet only errors (on stderr) and the exit code - questions are still asked;
nothing: one line per step and the result; -v / --verbose also everything esptool says, with its progress
bars. TGXS_VERBOSITY=quiet|normal|verbose sets it for a whole chain; -q / -v on the command line win.
The answer of a command that asks something (ports, list, log) is printed at every level.

Without --port the tool takes the one board it finds (a USB serial adapter as used on ESP32 boards); with
none or several it lists the ports and stops. A port is opened only while a command runs.

A backup is three files: <chip>_<mac>_<UTC>.bin, .json (chip, MAC, flash size, features, SHA-256, time,
tool versions) and .sha256. Reading uses esptool; it writes nothing to the board, and nothing here reads
or burns eFuses. The board is reset at the end, so it runs its own firmware again.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
VERSION = "P1V1R20"
MAGIC = "TGXS-P1V1R20-20270102"
# how much is said: 0 quiet (errors only, on stderr), 1 normal (one line per step), 2 verbose (esptool too)
VERB = {"quiet": 0, "normal": 1, "verbose": 2}.get(os.environ.get("TGXS_VERBOSITY", "normal").lower(), 1)


def say(*a, **k):
    if VERB >= 1:
        print(*a, **k)


def err(*a, **k):
    print(*a, file=sys.stderr, **k)


# TGXS_BACKUPS: another folder for the backups (the tests use a temporary one)
BACKUPS = os.environ.get("TGXS_BACKUPS") or os.path.join(ROOT, "backups")
FAST = 921600


def _esptool():
    try:
        import esptool
        import esptool.cmds as cmds
        from esptool.logger import log
        log.set_verbosity("auto" if VERB >= 2 else "silent")
        return esptool, cmds
    except ImportError:
        sys.exit("factory: esptool is missing - start this through factory.cmd / factory.sh, which install it")


def _mac(esp):
    return ":".join("%02X" % b for b in esp.read_mac())


# USB vendor IDs of the serial adapters on ESP32 boards: Espressif (built-in USB), WCH (CH340/CH343),
# Silicon Labs (CP210x), FTDI
BOARD_VIDS = {0x303A: "Espressif USB", 0x1A86: "WCH CH34x", 0x10C4: "Silicon Labs CP210x", 0x0403: "FTDI"}


def _ports():
    try:
        from serial.tools import list_ports
    except ImportError:
        sys.exit("factory: pyserial is missing - start this through factory.cmd / factory.sh, which install it")
    return sorted(list_ports.comports(), key=lambda p: p.device)


DRIVER_HINT = {0x1A86: "WCH CH341SER (on Windows ARM64 version 3.9 or newer): https://www.wch-ic.com/downloads/CH341SER_EXE.html",
               0x10C4: "Silicon Labs CP210x VCP driver: https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers",
               0x0403: "FTDI VCP driver: https://ftdichip.com/drivers/vcp-drivers/"}


def _usb_adapters():
    """USB vendor/product ids of connected USB devices, read from the system without installing anything:
    Windows 'pnputil /enum-devices /connected' (built in), Linux /sys/bus/usb/devices. Others: empty."""
    import re
    found = set()
    try:
        if os.name == "nt":
            import subprocess
            r = subprocess.run(["pnputil", "/enum-devices", "/connected"], capture_output=True, timeout=20)
            text = r.stdout.decode("utf-8", "replace") + r.stdout.decode("cp850", "replace")
            for vid, pid in re.findall(r"USB\\VID_([0-9A-Fa-f]{4})&PID_([0-9A-Fa-f]{4})", text):
                found.add((int(vid, 16), int(pid, 16)))
        elif os.path.isdir("/sys/bus/usb/devices"):
            for d in glob.glob("/sys/bus/usb/devices/*/idVendor"):
                try:
                    vid = int(open(d).read().strip(), 16)
                    pid = int(open(os.path.join(os.path.dirname(d), "idProduct")).read().strip(), 16)
                    found.add((vid, pid))
                except (OSError, ValueError):
                    continue
    except Exception:
        pass
    return found


def list_ports_cmd():
    ps = _ports()
    for p in ps:
        kind = BOARD_VIDS.get(p.vid, "")
        print("%-14s %-22s %s" % (p.device, ("board? " + kind) if kind else "", p.description or ""))
    # adapters that are plugged in but have no serial port: usually the driver is missing
    with_port = {p.vid for p in ps if p.vid}
    lost = sorted({vid for vid, _ in _usb_adapters() if vid in BOARD_VIDS and vid not in with_port})
    for vid in lost:
        err("factory: a %s adapter is plugged in, but the system made no serial port for it - driver missing?" % BOARD_VIDS[vid])
        if vid in DRIVER_HINT:
            err("         driver: " + DRIVER_HINT[vid])
    if not ps and not lost:
        err("factory: no serial ports - is the board plugged in (a data cable, not a charging-only cable)?")
        return 1
    return 0


def _pick_port(port, optional=False):
    if port:
        return port
    if optional:
        cands = [p for p in _ports() if p.vid in BOARD_VIDS]
        if len(cands) == 1:
            say("factory: using %s (%s)" % (cands[0].device, BOARD_VIDS[cands[0].vid]))
            return cands[0].device
        return None
    cands = [p for p in _ports() if p.vid in BOARD_VIDS]
    if len(cands) == 1:
        say("factory: using %s (%s)" % (cands[0].device, BOARD_VIDS[cands[0].vid]))
        return cands[0].device
    err("factory: %s - say which with --port:" % ("no board found" if not cands else "%d boards found" % len(cands)))
    list_ports_cmd()
    sys.exit(1)


def _native_usb(port):
    try:
        return any(p.device == port and p.vid == 0x303A for p in _ports())
    except SystemExit:
        return False


def _connect(port, baud):
    esptool, cmds = _esptool()
    try:
        esp = cmds.detect_chip(port, baud=115200)
    except Exception as e:
        msg = str(e)
        if "PermissionError" in msg or "Access is denied" in msg or "busy" in msg.lower():
            sys.exit("factory: %s is in use by another program (serial monitor, Arduino IDE, browser tab?) - close it and try again" % port)
        sys.exit("factory: no ESP32 answered on %s (%s). Hold BOOT, press RESET, release BOOT, then try again." % (port, msg.splitlines()[-1] if msg else e))
    esp = cmds.run_stub(esp)
    if _native_usb(port):
        pass                                        # USB Serial/JTAG of the chip itself: the baud rate does not apply
    elif baud and baud != 115200:
        try:
            esp.change_baud(baud)
        except Exception as e:                      # some USB-serial bridges refuse: stay slow, still correct
            say("factory: staying at 115200 baud (%s)" % e)
    # A larger receive buffer on Windows (pyserial's default is 4096 bytes). It did not cure the damaged reads
    # (measured on a Windows ARM64 notebook): those come from the line rate, see READ_BAUDS. It stays, it costs nothing.
    if hasattr(esp._port, "set_buffer_size"):
        try:
            esp._port.set_buffer_size(rx_size=1 << 20, tx_size=1 << 16)
        except Exception as e:
            say("factory: receive buffer left at its default (%s)" % e)
    cmds.attach_flash(esp)
    return esptool, cmds, esp


def _info(esptool, cmds, esp, port):
    size_name = cmds.detect_flash_size(esp) or "?"
    try:
        features = list(esp.get_chip_features())
    except Exception:
        features = []
    try:
        desc = esp.get_chip_description()
    except Exception:
        desc = esp.CHIP_NAME
    return {"chip": esp.CHIP_NAME, "description": desc, "features": features, "mac": _mac(esp),
            "flash_size": size_name, "flash_bytes": cmds.flash_size_bytes(size_name) if size_name != "?" else 0,
            "port": port, "esptool": esptool.__version__, "tool": "Target-XS factory.py " + VERSION,
            "magic": MAGIC}


def _backups():
    """the backups, by their names: <chip>_<mac>_<UTC>.json; other files in the folder (boards.json) are none"""
    import re
    out = []
    for j in sorted(glob.glob(os.path.join(BACKUPS, "*.json"))):
        if not re.match(r"[a-z0-9]+_[0-9A-Fa-f]{12}_\d{8}T\d{6}Z\.json$", os.path.basename(j)):
            continue
        try:
            with open(j, encoding="utf-8") as f:
                meta = json.load(f)
            meta["_json"] = j
            meta["_bin"] = j[:-5] + ".bin"
            out.append(meta)
        except (OSError, ValueError):
            continue
    return out


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


CHUNK = 256 * 1024
TRIES = 5


def _read_gentle(esptool, esp, offset, length, inflight):
    """The stub's READ_FLASH with fewer packets in flight than esptool's 64 (protocol: offset, length,
    packet size, packets in flight; each packet is acknowledged with the byte count so far; an MD5 of all
    bytes ends the transfer)."""
    import struct
    sector = esp.FLASH_SECTOR_SIZE
    esp.check_command("read flash", esp.ESP_CMDS["READ_FLASH"], struct.pack("<IIII", offset, length, sector, inflight))
    buf = bytearray()
    while len(buf) < length:
        esp._port.timeout = 3
        frame = esp.read()
        buf += frame
        if len(buf) < length and len(frame) != sector:
            raise esptool.FatalError("packet of %d bytes instead of %d" % (len(frame), sector))
        esp.write(struct.pack("<I", len(buf)))
    digest = esp.read()
    if len(buf) != length or len(digest) != 16 or hashlib.md5(buf).digest() != bytes(digest):
        raise esptool.FatalError("MD5 of the piece does not match the chip's")
    return bytes(buf)


def _erased(esp, off, n):
    """whether a piece holds only 0xFF (erased flash), by the MD5 the chip computes itself: only 16 bytes
    travel. False if the chip cannot say."""
    try:
        return esp.flash_md5sum(off, n) == hashlib.md5(b"\xff" * n).hexdigest()
    except Exception:
        return False


# Reading: the chip sends 4 KB packets back to back and nothing throttles it; a USB-serial bridge whose USB
# side is not collected in time loses bytes ("Corrupt data, expected 0x1000 bytes but received 0xf44").
# Measured on our Windows ARM64 notebook with a CH340: plain esptool fails at 921600 and 460800 and reads
# cleanly at 115200, while writing at 921600 works (the PC sends, the chip acknowledges each block).
# So the read starts at 460800 and steps down after a damaged piece, and stays down for the rest.
READ_BAUDS = (460800, 230400, 115200)


def _read_all(esptool, cmds, esp, port, baud, total, path):
    """Read the flash in pieces of 256 KB. A piece the chip reports as erased (its MD5 is that of all 0xFF)
    is not transferred but written as 0xFF. A piece that arrives damaged is read again after a fresh
    connection, up to 5 times, with fewer packets in flight each time. Each transferred piece is checked
    against the MD5 the chip computes, so what lands in the file is what is in the flash."""
    done = skipped = 0
    t0 = datetime.datetime.now()
    native = _native_usb(port)
    bauds = [b for b in READ_BAUDS if b <= (baud or 115200)] or [115200]
    step = 0
    if not native and esp.IS_STUB:
        try:
            esp.change_baud(bauds[0])
        except Exception:
            pass
    with open(path, "wb") as out:
        while done < total:
            n = min(CHUNK, total - done)
            if _erased(esp, done, n):
                out.write(b"\xff" * n)
                done += n
                skipped += n
                say("\rfactory: read %5.1f %% (%d of %d KB, %d KB erased, not transferred)%s"
                      % (100.0 * done / total, done >> 10, total >> 10, skipped >> 10, " " * 20), end="", flush=True)
                continue
            for attempt in range(1, TRIES + 1):
                try:
                    # over a bridge esptool's own way at the current rate; on the chip's own USB, where the rate
                    # does not apply, fewer packets in flight after a damaged piece (8, then 1)
                    data = esp.read_flash(done, n) if (attempt == 1 or not native or not esp.IS_STUB) else \
                        _read_gentle(esptool, esp, done, n, 8 if attempt == 2 else 1)
                    if len(data) != n:
                        raise esptool.FatalError("short read: %d of %d bytes" % (len(data), n))
                    break
                except Exception as e:
                    if attempt == TRIES:
                        raise SystemExit("factory: reading at 0x%06X failed %d times (%s) - backup incomplete, %s kept "
                                         "with %d bytes; try another USB port or cable, or a lower --baud"
                                         % (done, TRIES, str(e).splitlines()[0], os.path.basename(path), done))
                    if not native and step + 1 < len(bauds):
                        step += 1
                    say("\nfactory: piece at 0x%06X damaged (%s) - connecting again%s, try %d of %d"
                          % (done, str(e).splitlines()[0], "" if native else " at %d baud" % bauds[step], attempt + 1, TRIES))
                    try:
                        esp._port.close()
                    except Exception:
                        pass
                    _, _, esp = _connect(port, 115200 if native else bauds[step])
            out.write(data)
            done += n
            secs = max((datetime.datetime.now() - t0).total_seconds(), 0.001)
            say("\rfactory: read %5.1f %% (%d of %d KB, %d KB erased, %.0f KB/s transferred%s)  "
                  % (100.0 * done / total, done >> 10, total >> 10, skipped >> 10, ((done - skipped) >> 10) / secs,
                     "" if native else ", %d baud" % bauds[step]),
                  end="", flush=True)
    say()
    if skipped:
        say("factory: %d KB were erased flash (checked piece by piece by the chip's MD5) and were not transferred" % (skipped >> 10))
    return esp


def backup(port, baud):
    esptool, cmds, esp = _connect(port, baud)
    info = _info(esptool, cmds, esp, port)
    if not info["flash_bytes"]:
        cmds.reset_chip(esp)
        sys.exit("factory: flash size not detected - nothing read")
    os.makedirs(BACKUPS, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = os.path.join(BACKUPS, "%s_%s_%s" % (info["chip"].replace("-", "").lower(), info["mac"].replace(":", ""), stamp))
    say("factory: %s, MAC %s, flash %s - reading all of it (read only) into %s.bin"
          % (info["description"], info["mac"], info["flash_size"], os.path.basename(base)))
    esp = _read_all(esptool, cmds, esp, port, baud, info["flash_bytes"], base + ".bin")
    cmds.reset_chip(esp)                            # the board runs its own firmware again
    size = os.path.getsize(base + ".bin")
    if size != info["flash_bytes"]:
        sys.exit("factory: read %d bytes, expected %d - backup incomplete, kept as %s.bin" % (size, info["flash_bytes"], base))
    info["sha256"] = _sha256(base + ".bin")
    info["bytes"] = size
    info["read_utc"] = stamp
    blank = True
    with open(base + ".bin", "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            if block.strip(b"\xff"):
                blank = False
                break
    info["blank"] = blank
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)
    with open(base + ".sha256", "w", encoding="utf-8") as f:
        f.write("%s  %s\n" % (info["sha256"], os.path.basename(base) + ".bin"))
    say("factory: backup complete - %d bytes, SHA-256 %s%s" % (size, info["sha256"], " (the flash was empty)" if blank else ""))
    return base


def _inside(b):
    """which app starts in a backup, in a few words"""
    if b.get("blank"):
        return "empty flash"
    sys.path.insert(0, HERE)
    import imagecheck
    try:
        with open(b["_bin"], "rb") as f:
            rep = imagecheck.check(f.read(), b.get("chip", ""))
    except OSError:
        return "file missing"
    d = next(((e["image"]["desc"] or {}) for e in rep["partitions"] if e["type"] == 0 and e.get("boots") and e["image"]["ok"]), None)
    if d is None:
        return "no app that starts"
    name = "%s %s" % (d.get("project") or "an app without a name", d.get("version") or "")
    return name.strip() + (", built %s" % d["date"] if d.get("date") else "")


def _complete(b):
    return os.path.isfile(b["_bin"]) and _sha256(b["_bin"]) == b.get("sha256")


def list_backups():
    bs = _backups()
    if not bs:
        print("factory: no backups yet in %s" % BACKUPS)
    for b in bs:
        ok = _complete(b)
        print("%-20s %-17s %-5s %s  %s  [%s]" % (b.get("read_utc", "?"), b.get("mac", "?"), b.get("flash_size", "?"),
                                                "ok " if ok else "BAD", os.path.basename(b["_bin"]), _inside(b) if ok else "damaged"))
    return 0


def _choose(mine, mac):
    """one of several backups of a board: the person says which; no answer, no restore"""
    print("factory: %d backups of %s:" % (len(mine), mac))
    for i, b in enumerate(mine, 1):
        print("  %d  %s  %s%s" % (i, b.get("read_utc", "?"), _inside(b), "  (the oldest)" if i == 1 else "  (the newest)" if i == len(mine) else ""))
    try:
        n = input("Which one? Type its number: ").strip()
    except EOFError:
        n = ""
    if not n.isdigit() or not 1 <= int(n) <= len(mine):
        sys.exit("factory: not restored")
    return mine[int(n) - 1]


def _confirm(text, expect):
    try:
        answer = input(text)
    except EOFError:
        answer = ""
    return answer.strip().upper() == expect.upper()


def _find_backup(path):
    """a name as typed: as given, else in backups/"""
    if path and not os.path.isfile(path) and os.path.isfile(os.path.join(BACKUPS, os.path.basename(path))):
        return os.path.join(BACKUPS, os.path.basename(path))
    return path


def restore(port, baud, path):
    if path is None:
        # a complete backup of the board that is attached
        esptool, cmds, esp = _connect(port, baud)
        mac = _mac(esp)
        cmds.reset_chip(esp)
        esp._port.close()
        mine = sorted((b for b in _backups() if b.get("mac") == mac and _complete(b)), key=lambda b: b.get("read_utc", ""))
        if not mine:
            sys.exit("factory: no complete backup of board %s in %s - nothing to restore" % (mac, BACKUPS))
        b = mine[0] if len(mine) == 1 else _choose(mine, mac)
        path = b["_bin"]
        say("factory: backup of %s: %s [%s]" % (mac, os.path.basename(path), _inside(b)))
    path = _find_backup(path)
    meta_path = path[:-4] + ".json" if path.endswith(".bin") else path + ".json"
    try:
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        sys.exit("factory: %s has no readable .json beside it - not restored" % path)
    if _sha256(path) != meta.get("sha256"):
        sys.exit("factory: %s does not match its SHA-256 - not restored" % path)
    esptool, cmds, esp = _connect(port, baud)
    mac = _mac(esp)
    if mac != meta.get("mac"):
        cmds.reset_chip(esp)
        sys.exit("factory: this board is %s, the backup belongs to %s - not restored" % (mac, meta.get("mac")))
    tail = mac.replace(":", "")[-4:]
    if not _confirm("Write %s back to board %s? This replaces everything on it. Type %s to go on: "
                    % (os.path.basename(path), mac, tail), tail):
        cmds.reset_chip(esp)
        sys.exit("factory: not restored")
    cmds.write_flash(esp, [(0, path)])
    cmds.reset_chip(esp)
    say("factory: restored %s to %s" % (os.path.basename(path), mac))
    return 0


BOARDS = os.path.join(BACKUPS, "boards.json")


def _boards():
    try:
        with open(BOARDS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _remember_board(mac, dev_id):
    b = _boards()
    b[mac] = dev_id
    os.makedirs(BACKUPS, exist_ok=True)
    with open(BOARDS, "w", encoding="utf-8") as f:
        json.dump(b, f, indent=2, sort_keys=True)


def _open_quiet(port, wait):
    """Open the port without touching DTR/RTS (no reset). After a reset the chip's own USB disappears and
    comes back, so the port is tried again for up to <wait> seconds."""
    import time
    import serial
    t_end = time.time() + wait
    while True:
        try:
            ser = serial.serial_for_url(port, do_not_open=True, baudrate=115200, timeout=0.2)
            ser.dtr = False
            ser.rts = False
            ser.open()
            return ser
        except Exception:
            if time.time() > t_end:
                return None
            time.sleep(0.3)


def _watch(port, seconds, until=None, show=True, reset=False, clock=None):
    """Print the board's log lines for up to <seconds>; stop early at a line containing one of <until>.
    With reset, the board is restarted once the port is open (EN pulled low through RTS, IO0 left high:
    a normal start), so the log begins at the boot. clock: a _Clock that sets the board's time on the way.
    Returns all lines read. The port is closed at the end."""
    import time
    ser = _open_quiet(port, 6)
    if ser is None:
        err("factory: %s did not come back - no log" % port)
        return []
    if reset:
        ser.dtr = False
        ser.rts = True
        time.sleep(0.1)
        ser.rts = False
    lines, buf, t_end = [], b"", time.time() + seconds
    if clock and not reset:
        clock.ask(ser)
    try:
        while time.time() < t_end:
            buf += ser.read(512)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").rstrip("\r")
                line = __import__("re").sub(r"\x1b\[[0-9;]*m", "", line)
                lines.append(line)
                if show:
                    print("  | " + line)
                if clock:
                    clock.feed(ser, line)
                if until and any(u in line for u in until):
                    return lines
    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
    return lines


def log_cmd(port, seconds, reset=False):
    say("factory: the log of the board on %s%s (Ctrl+C ends; %s)"
          % (port, (" for %d s" % seconds) if seconds else "",
             "the board restarts now, the log begins at its boot" if reset else "the board is not reset"))
    if reset and _native_usb(port):
        say("factory: on the chip's own USB the port goes away during a restart; the first lines may be missing")
    import clocklink
    z = clocklink.pc_zone()             # an app with a clock gets the time on the way; its lines are in the log
    _watch(port, seconds or 10 ** 9, reset=reset, clock=_Clock((z, "pc")) if z else None)
    return 0


def _zone_choice(zone, must=False):
    """--zone as (zone name, mode): None: the PC's zone, unless the board keeps one; "auto": the board follows the PC's zone
    again; a name: the board keeps that zone, even if another PC sets the clock"""
    import clocklink
    if zone and zone.lower() != "auto":
        z, like = clocklink.find_zone(zone)
        if not z:
            sys.exit("factory: no time zone %r in the database (IANA %s)%s" % (
                zone, clocklink.db()["iana"], " - did you mean: %s" % ", ".join(like) if like else "; names are like Europe/Berlin"))
        return z, "fix"
    z = clocklink.pc_zone()
    if not z and not must:
        err("factory: this PC's time zone could not be read as an IANA name - the board shows UTC (--zone names it)")
        return "UTC", "pc"
    if not z:
        sys.exit("factory: this PC's time zone could not be read as an IANA name - name it: factory settime --zone Europe/Berlin")
    return z, "auto" if zone else "pc"


class _Clock:
    """The clock talk on an open port: feed() gets each line of the board, sends the time as soon as the board's
    clock line has been seen, and collects the answers. ask() makes a running app print that line."""

    def __init__(self, choice):
        self.zone, self.mode = choice
        self.found = self.done = self.refused = None
        self.at = 0
        self.tries = 0
        self.opened = False

    def ask(self, ser):
        ser.write(b"\nclock?\n")           # the empty line ends whatever was left on the line

    def _send(self, ser):
        import time
        import clocklink
        # at the start of a second, so that the board's seconds begin with the PC's
        t = int(time.time()) + 1
        text = clocklink.line(t, self.zone, self.mode).encode("ascii")
        time.sleep(max(0.0, t - time.time()))
        ser.write(text)
        ser.flush()
        self.tries += 1

    def feed(self, ser, line):
        import time
        import clocklink
        if "TGXS clock: " in line and self.done is None:
            c = clocklink.fields(line.split("TGXS clock: ", 1)[1])
            if "rtc" not in c or "battery" not in c:
                return                          # another task's line fell into it
            if self.found is None:
                self.found, self.at = c, time.time()
            if self.tries < 3:
                self._send(ser)
        elif "TGXS settime: ok " in line:
            self.done = clocklink.fields(line.split("TGXS settime: ok ", 1)[1])
        elif "TGXS settime: refused: " in line:
            self.refused = line.split("TGXS settime: refused: ", 1)[1]
            if self.tries < 3 and "damaged" in self.refused:
                self._send(ser)

    def report(self):
        """what was found and what was done; True when the board has the time now"""
        import clocklink
        if self.found is None:
            return False
        say("factory: clock of %s (%s):" % (self.found.get("board", "?"), self.found.get("app", "?")))
        for x in clocklink.findings(self.found, self.at):
            say("  - " + x)
        if self.done is None:
            err("factory: the clock was not set (%s)" % (self.refused or "no answer to the time"))
            return False
        d = self.done
        say("factory: clock set: %s, zone %s" % (d.get("local", "?").replace("T", " "), d.get("zone", "?")))
        if d.get("fixed") == "1":
            say("factory: the board keeps this zone, even if another PC sets the clock.")
            say("         To follow the PC's zone again: factory settime --zone auto")
        if d.get("rtc") == "no_answer":
            err("factory: the board has the time, but its RTC could not be written - it is lost at the next start")
            return False
        if d.get("kept") == "0":
            err("factory: the zone could not be kept on the board (its NVS) - it is lost at the next start")
        return True


def _clock_talk(port, choice, max_s=6):
    """ask a running app for its clock and set it; returns the finished talk"""
    import time
    talk = _Clock(choice)
    ser = _open_quiet(port, 6)
    if ser is None:
        return talk
    talk.opened = True
    buf, t_end, t_ask = b"", time.time() + max_s, 0
    try:
        while time.time() < t_end and talk.done is None:
            if talk.found is None and time.time() - t_ask > 1.5:
                t_ask = time.time()
                talk.ask(ser)
            buf += ser.read(512)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").strip()
                if VERB >= 2:
                    print("  | " + line)
                talk.feed(ser, line)
    finally:
        ser.close()
    return talk


def settime(port, zone=None):
    """set the clock of the board as it is: nothing is flashed, no backup is needed, the board is not restarted"""
    choice = _zone_choice(zone, must=True)
    say("factory: setting the clock of the board on %s from this PC (zone %s)" % (port, choice[0]))
    talk = _clock_talk(port, choice, 12)
    if not talk.opened:
        err("factory: %s could not be opened - is the board plugged in, or does another program (serial monitor, browser" % port)
        err("         tab) hold the port? 'factory ports' lists what is there.")
        return 1
    if talk.found is None and talk.refused is None:
        err("factory: no clock answered on %s. The firmware on the board has to be Target-XS P1V1R7 or newer:" % port)
        err("         run 'factory flash' once, after that 'factory settime' is enough.")
        return 1
    return 0 if talk.report() else 1


OPT_STATES = {"found": "found", "no_answer": "no answer", "other": "something else answers", "no_address": "not possible: its addresses are taken on this board",
              "no_port": "not possible: no I2C a user can reach on this board", "port_unknown": "not looked for: whether the board has an I2C port is not known yet"}


def _options_board(dev_id):
    """which board answered and what its I2C is, in words: (lines, does our data name an I2C port?)"""
    try:
        import tgxs
        d = tgxs.resolve(dev_id, tgxs.raw_all())
    except (ImportError, OSError, KeyError, ValueError):
        return ["factory: the board is a %s" % dev_id], None
    p, i = d.get("i2c_port") or {"reach": "unknown"}, d.get("i2c")
    if p["reach"] == "yes":
        plugs = [c["name"] for c in d.get("connectors", []) if {"SDA", "SCL"} <= set(c.get("pins", []))]
        t = "I2C for added parts: yes, SDA GPIO%d, SCL GPIO%d%s" % (i["sda"], i["scl"], ", at: " + ", ".join(plugs) if plugs else "")
    else:
        t = "I2C for added parts: " + {"no": "none on this board", "unknown": "not known yet"}[p["reach"]]
    return ["factory: the board is a %s (%s)" % (d["name"], dev_id), "  " + t], p["reach"] == "yes"


def _options_report(line):
    """say what 'TGXS options: board=<id> <part>=<state>[@<address>] ...' means; the catalog names the parts.
    Returns True if the firmware on the board knows less of its I2C than this release"""
    lines, port = _options_board(line.split()[0].partition("=")[2])
    for l in lines:
        say(l)
    old = False
    known = {}
    try:
        import yaml
        for p in glob.glob(os.path.join(ROOT, "catalog", "options", "*.yaml")):
            with open(p, encoding="utf-8") as f:
                o = yaml.safe_load(f)
            known[o["id"]] = o
    except (ImportError, OSError, ValueError, KeyError):
        pass
    for w in line.split()[1:]:
        k, _, v = w.partition("=")
        state, _, addr = v.partition("@")
        o = known.get(k, {})
        t = OPT_STATES.get(state, state)
        if port and state in ("no_port", "port_unknown"):
            old, t = True, "not looked for: the firmware on the board does not know its I2C port yet"
        if addr:
            via = [a.get("via") for a in o.get("addrs", []) if a["addr"] == int(addr, 16)]
            t += " at %s%s" % (addr, " behind an address translator" if state == "found" and via and via[0] else "")
        if state == "no_answer" and o.get("powered_by") == "battery":
            t += " - not there, or without a battery (it is supplied by it)"
        if state == "found" and o.get("status") == "untested":
            t += " (first of its kind here: compare its values with a multimeter)"
        say("  added part: %s: %s" % (o.get("name", k), t))
    if old:
        say("factory: this release knows the port: 'factory flash' once, then 'factory options' again")
    return old


def options(port, max_s=12):
    """ask the running firmware to look for added parts again; nothing is flashed"""
    import time
    say("factory: asking the board on %s to look for added parts" % port)
    ser = _open_quiet(port, 6)
    if ser is None:
        err("factory: %s could not be opened - is the board plugged in, or does another program hold the port?" % port)
        return 1
    buf, t_end, t_ask = b"", time.time() + max_s, 0
    try:
        while time.time() < t_end:
            if time.time() - t_ask > 2.5:
                t_ask = time.time()
                ser.write(b"\noptions?\n")
            buf += ser.read(512)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").strip()
                if VERB >= 2:
                    print("  | " + line)
                if line.startswith("TGXS options: ") and "=" in line:
                    if not _options_report(line[len("TGXS options: "):]):
                        say("factory: kept on the board; apps use it from now on")
                    return 0
    finally:
        ser.close()
    err("factory: no answer. The firmware on the board has to be Target-XS P1V1R8 or newer: run 'factory flash' once.")
    return 1


def _analyzer_session(port, choice, max_s=40):
    """Read the analyzer's report after its start and set the board's clock, if exactly one board was found.
    Returns (result id or None, board lines, panel lines, the clock talk, stack line, options line, fingerprint marks)."""
    import time
    talk = _Clock(choice)
    ser = _open_quiet(port, 8)
    if ser is None:
        return None, {}, {}, talk, None, None, {}
    boards, panels, result, stack, opts, closing = {}, {}, None, None, None, False
    marks, part, whole = {}, {}, False
    buf, t_end, t_ask = b"", time.time() + max_s, 0
    try:
        while time.time() < t_end and (talk.done is None or opts is None or not whole):
            if talk.done is not None and not closing:
                closing, t_end = True, min(t_end, time.time() + 3)      # the added parts are said every 2 s
            buf += ser.read(512)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").strip()
                if line.startswith("TGXS board "):
                    k, _, v = line[len("TGXS board "):].partition(": ")
                    boards[k] = v
                elif line.startswith("TGXS panel "):
                    k, _, v = line[len("TGXS panel "):].partition(": ")
                    panels[k] = v
                elif line.startswith("TGXS result: "):
                    if result is None:
                        t_end = min(t_end, time.time() + 12)
                    result = line[len("TGXS result: "):]
                elif line.startswith("TGXS mark "):
                    k, _, v = line[len("TGXS mark "):].partition(" ")
                    part[k] = v
                elif line.startswith("TGXS marks "):        # the number of lines: only a whole set counts
                    if line.split()[-1] == str(len(part)):
                        marks, whole = part, True
                    part = {}
                elif line.startswith("TGXS options: "):
                    opts = line[len("TGXS options: "):]
                elif line.startswith("TGXS stack: ") and stack is None:
                    stack = line[len("TGXS stack: "):]
                talk.feed(ser, line)
            if result is not None:
                if result == "none" or result.startswith("ambiguous"):
                    if stack and whole:
                        break                   # not known which board: no clock service there
                elif talk.found is None and time.time() - t_ask > 1.5:
                    t_ask = time.time()
                    talk.ask(ser)
    finally:
        ser.close()
    return result, boards, panels, talk, stack, opts, marks


PT_OFF, PT_LEN = 0x8000, 0xC00


def _ptable(raw):
    """the entries of an ESP-IDF partition table: (type, subtype, offset, size, label)"""
    out = []
    for i in range(0, len(raw) - 31, 32):
        e = raw[i:i + 32]
        if e[:2] != b"\xaa\x50":
            break
        out.append((e[2], e[3], int.from_bytes(e[4:8], "little"), int.from_bytes(e[8:12], "little"),
                    e[12:28].split(b"\0")[0].decode("ascii", "replace")))
    return out


def _write_image(cmds, esp, img, addr):
    """write a merged image at addr; keep each data partition (NVS, PHY data) that the board's partition table
    has at the same place, of the same kind and size. Returns a line saying what was kept."""
    data = open(img, "rb").read()
    table = _ptable(data[PT_OFF - addr:PT_OFF - addr + PT_LEN])
    try:
        theirs = set((t, st, o, n) for (t, st, o, n, _) in _ptable(esp.read_flash(PT_OFF, PT_LEN)))
    except Exception:
        theirs = set()
    keep = [(o, n, lb) for (t, st, o, n, lb) in table
            if t == 1 and (t, st, o, n) in theirs and addr <= o and o + n <= addr + len(data)]
    if not keep:
        cmds.write_flash(esp, [(addr, img)])
        return ("the board has no partition table with these data partitions (factory firmware, another app or "
                "an empty chip): written whole, the NVS starts empty")
    parts, at = [], addr
    for o, n, _ in sorted(keep):
        if o > at:
            parts.append((at, data[at - addr:o - addr]))
        at = max(at, o + n)
    if at < addr + len(data):
        parts.append((at, data[at - addr:]))
    cmds.write_flash(esp, parts)
    return "kept as they were: %s" % ", ".join("%s (0x%X, %d KB)" % (lb, o, n // 1024) for o, n, lb in sorted(keep))


def _board_file(dev_id):
    """the board's file, resolved (tools/tgxs.py), or None"""
    try:
        sys.path.insert(0, HERE)
        import tgxs
        return tgxs.resolve(dev_id, tgxs.raw_all())
    except BaseException:
        return None


def recal(port, baud):
    """erase the NVS of the attached board so its app calibrates the touch panel again - only for a board
    whose file says its touch is calibrated, with a backup only, after asking"""
    import re
    # which board: the app running on it says so in its first line; else what flash/analyze recorded
    lines = _watch(port, 6, until=("Target-XS Smoketest", "TGXS app:"), show=VERB >= 2, reset=True)
    app = next((m.group(1) for m in (re.search(r"(?:TGXS app: |Target-XS Smoketest ).*, board (\S+)", l) for l in lines) if m), None)
    esptool, cmds, esp = _connect(port, baud)
    mac = _mac(esp)
    known = _boards().get(mac)
    if app and known and app != known:
        cmds.reset_chip(esp)
        sys.exit("factory: the app on board %s says it is a %s, recorded is %s - which is right? Nothing erased; "
                 "'factory analyze' tells." % (mac, app, known))
    dev = app or known
    if not dev:
        cmds.reset_chip(esp)
        sys.exit("factory: which board %s is, is not known (no Target-XS app answered, no earlier analyze or flash) - "
                 "run 'factory analyze' first. Nothing erased." % mac)
    d = _board_file(dev)
    touch = (d or {}).get("touch") or {}
    if not touch.get("calibrate"):
        cmds.reset_chip(esp)
        how = "%s touch (%s)" % ((touch.get("sense") or {}).get("kind", "its"), touch.get("controller", "?")) if touch else "no touch"
        sys.exit("factory: %s has %s, it needs no calibration - nothing erased" % (dev, how))
    mine = [b for b in _backups() if b.get("mac") == mac and os.path.isfile(b["_bin"]) and _sha256(b["_bin"]) == b.get("sha256")]
    if not mine:
        cmds.reset_chip(esp)
        sys.exit("factory: no complete backup of board %s yet - run 'factory backup' first. Nothing erased." % mac)
    nvs = [(o, n, lb) for (t, st, o, n, lb) in _ptable(esp.read_flash(PT_OFF, PT_LEN)) if t == 1 and st == 2]
    if len(nvs) != 1:
        cmds.reset_chip(esp)
        sys.exit("factory: the board's partition table has %s - nothing erased" % ("no NVS" if not nvs else "%d NVS partitions" % len(nvs)))
    o, n, lb = nvs[0]
    print("factory: board %s is a %s (%s touch, %s; %s), NVS partition '%s' at 0x%X, %d KB" % (
        mac, dev, (touch.get("sense") or {}).get("kind", "?"), touch.get("controller", "?"),
        "said by its app" if app else "recorded at its last analyze or flash", lb, o, n // 1024))
    print("         Erasing it removes everything the app keeps there; the touch calibration,\n         the time zone and the app's own settings (factory settime brings the zone back).")
    if not _confirm("Type RECAL to erase it: ", "RECAL"):
        cmds.reset_chip(esp)
        sys.exit("factory: not erased")
    cmds.erase_region(esp, o, n)
    cmds.reset_chip(esp)
    say("factory: NVS erased, the board restarts and shows its calibration marks")
    return 0


MARKS = os.path.join(BACKUPS, "fingerprints")


def _recordings():
    """the recorded fingerprints, oldest first; the MAC comes from the file's name, it is not in the file"""
    import re
    out = []
    for j in sorted(glob.glob(os.path.join(MARKS, "*.json"))):
        m = re.match(r"([a-z0-9]+)_([0-9A-F]{12})_(\d{8}T\d{6}Z)\.json$", os.path.basename(j))
        try:
            with open(j, encoding="utf-8") as f:
                r = json.load(f)
        except (OSError, ValueError):
            continue
        if m and isinstance(r.get("marks"), dict):
            r.update(_file=os.path.basename(j), _device=m.group(2), _utc=m.group(3))
            out.append(r)
    return sorted(out, key=lambda r: r["_utc"])


def _apart(a, b):
    """where two fingerprints differ: [(mark, in a, in b)]; of the pins only those that differ. Of the same board only what can
    be judged there (tools/variants.py): a touch controller's address after a power cycle is no difference"""
    d = _board_file(a["board"]) if a.get("board") and a.get("board") == b.get("board") else None
    if d:
        V, _ = _variants()
        x, y = V.marks(a, d), V.marks(b, d)
        gone = {k: "not there" for k in set(x) - set(y)}
        return [(k, x.get(k, "not there"), now) for k, _, now, _ in V.differences(x, dict(y, **gone))] + \
               [(k, "not there", y[k]) for k in sorted(set(y) - set(x))]
    out = []
    for k in sorted(set(a["marks"]) | set(b["marks"])):
        x, y = a["marks"].get(k, "not there"), b["marks"].get(k, "not there")
        if x == y:
            continue
        if k == "pins":
            p, q = (dict(t.split(":") for t in z.split() if ":" in t) for z in (x, y))
            out += [("pin %s" % n, p.get(n, "?"), q.get(n, "?")) for n in sorted(set(p) | set(q), key=int) if p.get(n) != q.get(n)]
        else:
            out.append((k, x, y))
    return out


def _words(d):
    return "; ".join("%s: %s -> %s" % x for x in d[:6]) + ("; and %d more" % (len(d) - 6) if len(d) > 6 else "")


# ---- the probe: the board looked at by a program in its RAM; nothing on the board is written ----------------------
ASK_NOTHING, ASK_BUSES, ASK_BOARD, BY_UART = 0, 1, 0x100, 0x10000     # boards/esp32/probe/main/main.c


def _probe_image(chip, ask):
    """(image with the wish written into it, the ids of its boards) for a chip"""
    path = os.path.join(ROOT, "firmware", "probe_%s_%s.bin" % (chip, VERSION))
    try:
        with open(path, "rb") as f:
            img = bytearray(f.read())
        with open(path + ".json", encoding="utf-8") as f:
            meta = json.load(f)
        with open(path + ".sha256", encoding="utf-8") as f:
            want = f.read().split()[0]
    except (OSError, ValueError, IndexError):
        sys.exit("factory: no probe for the %s in firmware/" % chip)
    if hashlib.sha256(img).hexdigest() != want:
        sys.exit("factory: %s does not match its SHA-256 - not loaded" % os.path.basename(path))
    mark = b"TGXS-PROBE-1"
    if img.count(mark) != 1:
        sys.exit("factory: %s has no place for what it may ask - not loaded" % os.path.basename(path))
    at = img.index(mark) + len(mark)
    img[at:at + 4] = ask.to_bytes(4, "little")
    return bytes(img), meta["boards"]


def _probe_connect(port, baud):
    """the boot loader in the chip's ROM only: no helper program, so all of the RAM is free for the probe"""
    esptool, cmds = _esptool()
    try:
        esp = cmds.detect_chip(port, baud=115200)
    except Exception as e:
        msg = str(e)
        if "PermissionError" in msg or "Access is denied" in msg or "busy" in msg.lower():
            sys.exit("factory: %s is in use by another program (serial monitor, Arduino IDE, browser tab?) - close it and try again" % port)
        sys.exit("factory: no ESP32 answered on %s (%s). Hold BOOT, press RESET, release BOOT, then try again." % (port, msg.splitlines()[-1] if msg else e))
    if not _native_usb(port) and baud and baud != 115200:
        try:
            esp.change_baud(baud)
        except Exception as e:
            say("factory: staying at 115200 baud (%s)" % e)
    return esptool, cmds, esp


def _probe_pc_marks(cmds, esp, features):
    """flash and PSRAM as the analyzer writes them down; here the PC asks the boot loader and the chip's eFuses (read only)"""
    import re
    out = {"psram": "not looked for"}
    try:
        cmds.attach_flash(esp)
        i = esp.flash_id()                                  # maker, type, size as 2^n bytes, lowest byte first
        m, t, c = i & 0xFF, i >> 8 & 0xFF, i >> 16 & 0xFF
        if 0 < m < 0xFF and 16 <= c <= 27:
            out["flash"] = "id %06X, %d KB" % (m << 16 | t << 8 | c, (1 << c) >> 10)
    except Exception as e:
        err("factory: the flash did not say its id (%s)" % str(e).splitlines()[0])
    x = re.search(r"Embedded PSRAM (\d+)MB", ", ".join(features))
    if x:
        mb = int(x.group(1))
        out["psram"] = "%s %d KB" % ("octal" if mb >= 8 else "quad", mb * 1024)
    return out


def _probe_run(cmds, esp, img, secs=12):
    """load the program into the RAM, start it and read one whole report from the same open port: opening it anew could
    reset the board. Returns (result, boards, panels, marks, stack)"""
    import time
    from esptool.cmds import load_ram
    load_ram(esp, img)
    ser = esp._port
    ser.baudrate = 115200
    ser.timeout = 0.2
    boards, panels, part, result, stack, buf, t_end = {}, {}, {}, None, None, b"", time.time() + secs
    while time.time() < t_end:
        buf += ser.read(512)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if line.startswith("TGXS probe: "):             # a report begins
                boards, panels, part, result, stack = {}, {}, {}, None, None
            elif line.startswith("TGXS board "):
                k, _, v = line[len("TGXS board "):].partition(": ")
                boards[k] = v
            elif line.startswith("TGXS panel "):
                k, _, v = line[len("TGXS panel "):].partition(": ")
                panels[k] = v
            elif line.startswith("TGXS result: "):
                result = line[len("TGXS result: "):]
            elif line.startswith("TGXS stack: "):
                stack = line[len("TGXS stack: "):]
            elif line.startswith("TGXS mark "):
                k, _, v = line[len("TGXS mark "):].partition(" ")
                part[k] = v
            elif line.startswith("TGXS marks ") and result is not None and line.split()[-1] == str(len(part)):
                return result, boards, panels, part, stack
    return None, {}, {}, {}, None


def _pins_fit(marks, ids, device):
    """[(number of marks that differ, board, words)] by what can be seen without asking anything, the best first"""
    V, vs = _variants()
    out = []
    for i in ids:
        d = _board_file(i)
        now = V.marks({"marks": marks, "tool": ""}, d)
        best = None
        for v in vs:
            if v["board"] != i or v.get("device") not in (None, device):
                continue
            seen = {k: x for k, x in V.unpack(v["marks"]).items() if k in now and V.kind(k) == "board"}
            f = V.differences(seen, now)
            if len([k for k in seen if k.startswith("pin ")]) >= 10 and (best is None or len(f) < len(best)):
                best = f
        if best is not None:
            out.append((len(best), i, [V.words(f, d) for f in best]))
    return sorted(out)


def probe(port, baud, board=None, ask=False):
    """what is on this board? By a program in its RAM: writes nothing, needs no backup; a reset ends it. Two steps: first it
    only looks at the pins; the parts are asked when the pins fit a board we know - or when the person says so"""
    esptool, cmds, esp = _probe_connect(port, baud)
    mac, chip = _mac(esp), esp.CHIP_NAME.replace("-", "").lower()
    info = {"chip": esp.CHIP_NAME, "description": esp.get_chip_description(), "features": list(esp.get_chip_features())}
    if chip not in ("esp32", "esp32s3"):
        cmds.reset_chip(esp)
        sys.exit("factory: there is no probe for the %s yet" % esp.CHIP_NAME)
    wish, (_, ids) = ASK_NOTHING, _probe_image(chip, ASK_NOTHING)
    if board:
        if board not in ids:
            cmds.reset_chip(esp)
            sys.exit("factory: %s is no board with an %s (there are: %s)" % (board, esp.CHIP_NAME, ", ".join(ids)))
        wish = ASK_BOARD + ids.index(board)
    elif ask:
        wish = ASK_BUSES
    # an ESP32-S3 reports over its own USB, unless a serial bridge is between it and the PC
    by = BY_UART if chip != "esp32" and not esp.uses_usb_jtag_serial() else 0
    pc = _probe_pc_marks(cmds, esp, info["features"])
    say("factory: %s, MAC %s - loading the probe into its RAM; nothing on the board is written" % (info["description"], mac))
    result, boards, panels, marks, stack = _probe_run(cmds, esp, _probe_image(chip, wish | by)[0])
    fits = _pins_fit(dict(marks, **pc), ids, mac.replace(":", "")) if marks else []
    if marks and wish == ASK_NOTHING and fits and fits[0][0] == 0 and [f[0] for f in fits].count(0) == 1:
        say("factory: the pins fit %s - asking its parts" % fits[0][1])
        esp._port.close()
        esptool, cmds, esp = _probe_connect(port, baud)
        wish = ASK_BOARD + ids.index(fits[0][1])
        result, boards, panels, marks, stack = _probe_run(cmds, esp, _probe_image(chip, wish | by)[0])
    cmds.reset_chip(esp)                                    # the board runs its own firmware again
    try:
        esp._port.close()
    except Exception:
        pass
    if not marks:
        err("factory: the probe was loaded, but did not report. The board is reset; nothing on it was changed.")
        return 1
    for k in sorted(boards):
        say("  %-10s %s" % (k, boards[k]))
    if stack:
        say("factory: probe stack: %s" % stack)
    mine = [b for b in _backups() if b.get("mac") == mac and os.path.isfile(b["_bin"])]
    rec = _keep_marks(mac, info, port, result, boards, panels, None, dict(marks, **pc), mine[0] if mine else None, how="probe")
    say("factory: the board is reset and runs its own firmware again")
    d, j = _verdict(rec)
    if j is None:
        if wish == ASK_NOTHING:
            err("factory: the pins fit none of our boards%s" % (", nearest is %s: %s" % (fits[0][1], "; ".join(fits[0][2][:4]) + (
                "; and %d more" % (len(fits[0][2]) - 4) if len(fits[0][2]) > 4 else "")) if fits and fits[0][0] <= 12 else ""))
            err("         Nothing on it was asked, only looked at. To go on, with nothing connected that could switch:")
            if fits and fits[0][0] <= 12:
                err("         factory probe --board %-9s runs the board check of %s" % (fits[0][1], fits[0][1]))
            err("         factory probe --ask             asks around on the I2C buses it can see")
        else:
            err("factory: none of our boards. 'factory doctor' says what next")
        return 1
    if j["verdict"] != "known":
        err("factory: board check passed as %s, but it is not one we know - TO THE DOCTOR:" % result)
        for l in _why(d, j, 8):
            err("         " + l)
        return 1
    _remember_board(mac, result)
    say("factory: the board is a %s, %s" % (result, _name(j["variant"])))
    return 0


def _firmware_marks(b):
    """what the oldest backup tells about the board's origin: its partition table and the apps in it"""
    sys.path.insert(0, HERE)
    import imagecheck
    with open(b["_bin"], "rb") as f:
        rep = imagecheck.check(f.read(), b.get("chip", ""))
    return {"read_utc": b.get("read_utc"), "starts": _inside(b),
            "partitions": ["%s %s 0x%X 0x%X" % (e["label"], e["kind"], e["offset"], e["size"]) for e in rep["partitions"]]}


def _keep_marks(mac, info, port, result, boards, panels, opts, marks, oldest, how="analyzer"):
    if not marks:
        err("factory: the board's fingerprint did not arrive - 'factory analyze' tries again")
        return
    marks = dict(marks, **{"panel.%s.raw" % k: v for k, v in panels.items() if not boards.get(k, "").startswith("passed")})
    marks["esptool"] = "%s; %s" % (info["description"], ", ".join(info["features"]))
    marks["mac_maker"] = mac[:8]
    try:
        u = next((p for p in _ports() if p.device == port), None)
    except SystemExit:
        u = None
    if u is not None and u.vid:
        marks["usb"] = "%04X:%04X %s" % (u.vid, u.pid or 0, u.product or "")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rec = {"tool": "Target-XS %s" % VERSION, "how": how, "recorded_utc": stamp, "board": result if result in boards else None, "result": result,
           "added_parts": opts, "marks": marks, "firmware": _firmware_marks(oldest) if oldest else None}
    before = _recordings()
    name = "%s_%s_%s.json" % (info["chip"].replace("-", "").lower(), mac.replace(":", ""), stamp)
    os.makedirs(MARKS, exist_ok=True)
    with open(os.path.join(MARKS, name), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2)
    say("factory: fingerprint recorded, %d marks: fingerprints/%s" % (len(marks), name))
    rec.update(_file=name, _device=mac.replace(":", ""), _utc=stamp)
    same = [r for r in before if r["_device"] == mac.replace(":", "")]
    if same:
        d = _apart(same[-1], rec)
        say("         %s" % ("the same as at the last time" if not d else "differs from the last time in %d: %s" % (len(d), _words(d))))
    else:
        like = [r for r in before if rec["board"] and r.get("board") == rec["board"]]
        if like:
            d = _apart(like[-1], rec)
            say("         against another %s: %s" % (rec["board"], "no difference" if not d else "%d differences: %s" % (len(d), _words(d))))
    return rec


# ---- known, to the doctor, or foreign (tools/variants.py; rules: governance/policies/board-variants.md) -----
RELEASED = os.path.join(BACKUPS, "released")        # released for one device: names it by its MAC, so it stays on this PC


def _variants():
    sys.path.insert(0, HERE)
    import variants
    return variants, variants.released() + [variants.load(p) for p in sorted(glob.glob(os.path.join(RELEASED, "*.yaml")))]


def _verdict(rec):
    """(board file, variants.judge()) of a recording whose board check named one board; (None, None) for a foreign one"""
    d = _board_file(rec["board"]) if rec.get("board") else None
    if d is None:
        return None, None
    V, vs = _variants()
    return d, V.judge(rec, d, [v for v in vs if v.get("device") in (None, rec["_device"])])


def _name(v):
    return "variant %s (%s%s)" % (v["variant"], v["evidence"], ", released for this device only" if v.get("device") else "")


def _why(d, j, most=99):
    """the findings in lines, first what speaks for a board of its own"""
    V, _ = _variants()
    if j["variant"] is None:
        return ["no variant of %s is released yet: every device of it is new" % d["id"]]
    if j["verdict"] == "documented":
        return ["no difference to %s, but that one is known from papers only: this is the first device seen" % _name(j["variant"])]
    out = []
    for k, head in (("board", "speaks for a board of its own"), ("variant", "speaks for a variant")):
        out += ["%s: %s" % (head, V.words(f, d)) for f in j["findings"] if f[3] == k]
    return out[:most] + (["and %d more" % (len(out) - most)] if len(out) > most else [])


def _latest(device):
    return next((r for r in reversed(_recordings()) if r["_device"] == device), None)


def _stop_unknown(mac, dev_id):
    """None, or why nothing is flashed: the last fingerprint of this device is foreign or waits for the doctor"""
    rec = _latest(mac.replace(":", ""))
    if rec is None:
        return None                         # never looked at: the image's own board check decides, as before
    d, j = _verdict(rec)
    if j is None:
        return "it is none of our boards, as far as its last fingerprint says (%s)" % rec["_utc"] if rec.get("result") else None
    return None if j["verdict"] == "known" else "it differs from every released %s - 'factory doctor' says in what" % d["id"]


def doctor(device=None):
    """no board needed: the last fingerprint of each device, judged; with what to do where it is not known"""
    last = {}
    for r in _recordings():
        last[r["_device"]] = r
    if device:
        last = {k: r for k, r in last.items() if k.endswith(device.replace(":", "").upper())}
    if not last:
        print("factory: no fingerprint%s in %s - 'factory analyze' records one" % (" of a device ...%s" % device if device else "", MARKS))
        return 1 if device else 0
    waits = 0
    for r in sorted(last.values(), key=lambda z: z["_utc"]):
        d, j = _verdict(r)
        head = "%s  %-9s %s  " % (r["_device"], r.get("board") or "-", r["_utc"])
        if j is None:
            waits += 1
            print(head + "FOREIGN: none of our boards" + (" by its pins; its parts were not asked" if r.get("result") == "not asked" else
                                                          " (%s)" % r["result"] if (r.get("result") or "none") != "none" else ""))
            if r["marks"].get("resembles"):
                print("    resembles the planned board %s" % r["marks"]["resembles"])
            print("    Nothing of ours is flashed to it. It needs a board file: boards/esp32/devices, or first a note in planned/.")
        elif j["verdict"] == "known":
            print(head + "known: " + _name(j["variant"]))
        else:
            waits += 1
            print(head + "TO THE DOCTOR" + (", nearest is %s" % _name(j["variant"]) if j["variant"] else ""))
            for l in _why(d, j):
                print("    " + l)
            own = any(f[3] == "board" for f in j["findings"])
            tail = r["_device"][-6:]
            print("    What next: unplug what is not the board's (cards, cables, added parts), run 'factory analyze' again: is it still there?")
            print("    Look at the board: name, revision, print beside the plugs. %s" % (
                "Other wiring, panel or memory is by the rule a board of its own: it gets a board file." if own else
                "Only parts differ: that is by the rule a variant."))
            print("    If it is one: factory release %s   for this device; when the Smoketest runs well there: factory release %s --for-all" % (tail, tail))
    return 1 if waits else 0


def _ask(text):
    try:
        return input(text).strip()
    except EOFError:
        return ""


def release(device, for_all=False):
    """a person lets a device from the doctor go: first for itself, then for all of its kind. Nothing is asked of the board"""
    import getpass
    V, vs = _variants()
    import tgxs
    ends = device.replace(":", "").upper()
    devs = sorted({r["_device"] for r in _recordings() if r["_device"].endswith(ends)})
    if len(devs) != 1 or len(ends) < 4:
        sys.exit("factory: %s - name one device by the last 4 or more digits of its MAC ('factory doctor' lists them)" % (
            "%d devices end in %s" % (len(devs), ends) if len(ends) >= 4 else "%r is too short" % device))
    rec = _latest(devs[0])
    d, j = _verdict(rec)
    if j is None:
        sys.exit("factory: %s is none of our boards: it needs a board file, not a release" % devs[0])
    if for_all:
        v = j["variant"]
        if j["verdict"] != "known" or not v.get("device"):
            sys.exit("factory: %s" % ("%s is released for all already (%s)" % (devs[0], _name(v)) if j["verdict"] == "known" else
                                      "first for the one device: factory release %s - then try the Smoketest there" % ends))
        new = {k: x for k, x in v.items() if k not in ("device", "_file")}
        to = os.path.join(V.folders()[-1], "%s-%s.yaml" % (v["board"], v["variant"]))
        text = "Variant %s of %s for every device of this kind, as %s. Did the Smoketest run well on it, picture and touch? Type ALL to go on: " % (
            v["variant"], v["board"], os.path.relpath(to, ROOT))
        word = "ALL"
    else:
        if j["verdict"] == "known":
            sys.exit("factory: %s is known already: %s" % (devs[0], _name(j["variant"])))
        print("factory: %s, board check passed as %s:" % (devs[0], d["id"]))
        for l in _why(d, j):
            print("  " + l)
        own = any(f[3] == "board" for f in j["findings"])
        if own:
            print("  By the rule this is a board of its own, not a variant. You decide; your reason goes into the file.")
        paper = j["verdict"] == "documented"            # known from papers: this device is the proof, the name stays
        name = j["variant"]["variant"] if paper else _ask("Name of the variant (small letters, digits, -): ")
        if not __import__("re").fullmatch(r"[a-z0-9][a-z0-9-]{0,23}", name) or not paper and any(v["board"] == d["id"] and v["variant"] == name for v in vs):
            sys.exit("factory: not released - %s" % ("there is a variant %s already" % name if name else "it needs a name"))
        why = _ask("Your reason, one line: ")
        if not why:
            sys.exit("factory: not released - it needs a reason")
        n = len([r for r in _recordings() if r["_device"] == devs[0]])
        new = {"board": d["id"], "variant": name, "evidence": "tested", "seen": "1 device, %d recordings" % n, "by": getpass.getuser(),
               "date": datetime.date.today().isoformat(), "reason": why, "marks": V.pack(j["marks"]), "device": devs[0]}
        to = os.path.join(RELEASED, "%s-%s_%s.yaml" % (d["id"], name, devs[0]))
        text, word = "Release it for this one device? Type RELEASE to go on: ", "RELEASE"
    raws = tgxs.raw_all()
    others = [v for v in vs if not v.get("device") and not (
        v["evidence"] == "documented" and (v["board"], v["variant"]) == (new["board"], new["variant"]))]
    bad = V.confusions([tgxs.resolve(i, raws) for i in sorted(raws)], others + [new])
    if bad:
        for b in bad:
            err("factory: " + b)
        sys.exit("factory: not released - it could be taken for something else")
    if not _confirm(text, word):
        sys.exit("factory: not released")
    os.makedirs(os.path.dirname(to), exist_ok=True)
    with open(to, "w", encoding="utf-8") as f:
        f.write(V.dump(new))
    if for_all:
        os.remove(v["_file"])
        say("factory: variant %s of %s is released for all: %s (tgxs.py check looks at it with every check)" % (new["variant"], new["board"], to))
    else:
        say("factory: released for %s only: %s. Now flash the Smoketest there and look at picture and touch" % (devs[0], os.path.basename(to)))
    return 0


def marks_cmd():
    """the recorded fingerprints: each device against its own first one, then the devices of one board against each other"""
    rs = _recordings()
    if not rs:
        print("factory: no fingerprints yet in %s - 'factory analyze' records one" % MARKS)
        return 0
    first = {}
    for r in rs:
        f = first.setdefault(r["_device"], r)
        d = _apart(f, r)
        print("%s  %s  %-10s %3d marks  %s" % (r["_utc"], r["_device"], r.get("board") or "unknown", len(r["marks"]),
                                             "first of this device" if f is r else "as the first" if not d else "differs from the first: " + _words(d)))
    print("(states that depend on what ran before - the address of a touch controller, an analog pin - are left out; the files hold everything)")
    seen = {}
    for r in first.values():
        o = seen.setdefault(r.get("board"), r)
        if o is not r and r.get("board"):
            d = _apart(o, r)
            print("%s: %s against %s: %s" % (r["board"], o["_device"], r["_device"], "no difference" if not d else "%d differences: %s" % (len(d), _words(d))))
    return 0


def analyze(port, baud, zone=None):
    """Flash the board analyzer for the chip found (only with a backup of exactly this board), let it tell
    which board of the database this is, and set the board's clock and time zone (zone: see settime).
    Returns the board id, or None."""
    choice = _zone_choice(zone)
    esptool, cmds, esp = _connect(port, baud)
    mac = _mac(esp)
    info = _info(esptool, cmds, esp, port)
    chip = esp.CHIP_NAME.replace("-", "").lower()
    img = os.path.join(ROOT, "firmware", "analyzer_%s_%s.bin" % (chip, VERSION))
    try:
        with open(img + ".json", encoding="utf-8") as f:
            meta = json.load(f)
        with open(img + ".sha256", encoding="utf-8") as f:
            want = f.read().split()[0]
    except (OSError, ValueError, IndexError):
        cmds.reset_chip(esp)
        sys.exit("factory: no board analyzer for the %s in firmware/" % esp.CHIP_NAME)
    if _sha256(img) != want:
        cmds.reset_chip(esp)
        sys.exit("factory: %s does not match its SHA-256 - not flashed" % os.path.basename(img))
    mine = [b for b in _backups() if b.get("mac") == mac and os.path.isfile(b["_bin"]) and _sha256(b["_bin"]) == b.get("sha256")]
    if not mine:
        cmds.reset_chip(esp)
        sys.exit("factory: no complete backup of board %s yet - run 'factory backup' first. Nothing written." % mac)
    say("factory: backup of %s found (%s)" % (mac, os.path.basename(mine[-1]["_bin"])))
    say("factory: writing the board analyzer %s - %s" % (VERSION, _write_image(cmds, esp, img, int(meta["address"], 0))))
    cmds.reset_chip(esp)
    try:
        esp._port.close()
    except Exception:
        pass
    say("factory: board analyzer %s started - which board is this?" % VERSION)
    result, boards, panels, talk, stack, opts, marks = _analyzer_session(port, choice)
    for k in sorted(boards):
        say("  %-10s %s" % (k, boards[k]))
        if k in panels and not boards[k].startswith("passed"):
            say("  %-10s panel answers: %s" % ("", panels[k]))
    if result is None:
        err("factory: the analyzer did not report within 40 s - see 'factory log --reset'")
        return None
    if talk.found is not None:
        talk.report()
    elif result != "none" and not result.startswith("ambiguous"):
        err("factory: the board's clock did not answer")
    if stack:
        say("factory: analyzer stack: %s" % stack)
    rec = _keep_marks(mac, info, port, result, boards, panels, opts, marks, mine[0])
    if result == "none":
        err("factory: none of the boards in the database fits. The analyzer drives nothing; bring the factory")
        err("         firmware back with 'factory restore', or describe the board in devices/.")
        return None
    if result.startswith("ambiguous"):
        err("factory: more than one board fits (%s) - their guards need telling apart in devices/." % result[10:])
        return None
    if opts:
        _options_report(opts)
    if rec is None:
        err("factory: board check passed as %s, but without a fingerprint nobody can say whether it is one we know - run it again" % result)
        return None
    d, j = _verdict(rec)
    if j["verdict"] != "known":
        err("factory: board check passed as %s, but it is not one we know - TO THE DOCTOR:" % result)
        for l in _why(d, j, 8):
            err("         " + l)
        err("         No app is flashed until you have looked: 'factory doctor' says what next, 'factory release' lets it go.")
        return None
    _remember_board(mac, result)
    say("factory: the board is a %s, %s" % (result, _name(j["variant"])))
    return result


def _app(app):
    """(name, version, folder of its images) of an app: from apps/ of this folder, or a folder of its own"""
    if app == "smoketest":
        return app, VERSION, os.path.join(ROOT, "firmware")
    import tgxs
    i = tgxs.app_info(app)
    return i["app"], i["version"], os.path.join(i["home"], "firmware")


def _verdict_lines(port):
    """the log up to the word of the board check. The reason stands in the same line; what the panel answered comes just
    before it, or again within five seconds."""
    lines = _watch(port, 15, until=("board check passed", "board check failed", "display did not start"), show=False)
    if any("reads" in l and "board check failed" in l for l in lines) and not any("panel answers" in l for l in lines):
        lines += _watch(port, 6, until=("panel answers",), show=False)
    return lines


def _not_built(name, version, dev_id, app, fw):
    """no image to flash: what to type to get it, ready to be copied"""
    path = app if app in os.listdir(os.path.join(ROOT, "apps")) else os.path.abspath(app)
    here = ROOT
    if os.name == "nt":                                     # build.sh runs in WSL: the same folders as WSL calls them
        def wsl(x):
            return "/mnt/%s%s" % (x[0].lower(), x[2:].replace("\\", "/")) if x[1:2] == ":" else x
        path, here = path if path == app else wsl(path), wsl(here)
    sys.exit("factory: %s %s is not built for %s yet, so there is no image of it in %s\n"
             "         The studio builds for the screen of your PC only. The image for the board is made by build.sh, in %s:\n\n"
             "             cd '%s'\n             ./build.sh --app '%s' %s\n\n         Then this command once more. Nothing flashed."
             % (name, version, dev_id, fw, "Ubuntu (type: wsl)" if os.name == "nt" else "a terminal", here, path, dev_id))


def flash_app(port, baud, dev_id, zone=None, app="smoketest"):
    _zone_choice(zone)          # a wrong --zone stops here, before anything is written
    name, version, fw = _app(app)
    img = os.path.join(fw, "%s_%s_%s.bin" % (name, dev_id, version))
    try:
        with open(img + ".json", encoding="utf-8") as f:
            meta = json.load(f)
        with open(img + ".sha256", encoding="utf-8") as f:
            want = f.read().split()[0]
    except (OSError, ValueError, IndexError):
        # not built for this board on purpose? The release list says why (a requirement the board lacks).
        try:
            with open(os.path.join(fw, "release_%s_%s.json" % (name, version)), encoding="utf-8") as f:
                rel = {b["board"]: b for b in json.load(f)["boards"]}
        except (OSError, ValueError, KeyError):
            rel = {}
        if dev_id in rel and not rel[dev_id].get("built"):
            sys.exit("factory: %s is not built for %s: %s - nothing flashed" % (name, dev_id, rel[dev_id].get("reason", "?")))
        import tgxs
        if not os.path.isfile(img) and dev_id in tgxs.raw_all():
            _not_built(name, version, dev_id, app, fw)
        head, tail = name + "_", "_%s.bin" % version
        known = sorted(os.path.basename(x)[len(head):-len(tail)] for x in glob.glob(os.path.join(fw, head + "*" + tail)))
        sys.exit("factory: no image of %s %s for %r in %s (there are: %s)" % (name, version, dev_id, fw, ", ".join(known) or "none"))
    if _sha256(img) != want:
        sys.exit("factory: %s does not match its SHA-256 - not flashed" % os.path.basename(img))
    esptool, cmds, esp = _connect(port, baud)
    mac = _mac(esp)
    chip = esp.CHIP_NAME.replace("-", "").lower()
    if chip != meta["target"]:
        cmds.reset_chip(esp)
        sys.exit("factory: this board is an %s, the %s image for %s needs an %s - not flashed"
                 % (esp.CHIP_NAME, name, dev_id, meta["target"]))
    mine = [b for b in _backups() if b.get("mac") == mac and os.path.isfile(b["_bin"]) and _sha256(b["_bin"]) == b.get("sha256")]
    if not mine:
        cmds.reset_chip(esp)
        sys.exit("factory: no complete backup of board %s yet - run 'factory backup --port %s' first. Not flashed." % (mac, port))
    say("factory: backup of %s found (%s)" % (mac, os.path.basename(mine[-1]["_bin"])))
    stop = _stop_unknown(mac, dev_id)
    if stop:
        cmds.reset_chip(esp)
        sys.exit("factory: %s is not released: %s. Not flashed." % (mac, stop))
    known = _boards().get(mac)
    if known and known != dev_id:
        if not _confirm("Board %s passed the board check as %s before. Flash the image for %s anyway? Type %s to go on: "
                        % (mac, known, dev_id, dev_id), dev_id):
            cmds.reset_chip(esp)
            sys.exit("factory: not flashed")
    say("factory: writing %s %s - %s" % (name, version, _write_image(cmds, esp, img, int(meta["address"], 0))))
    cmds.reset_chip(esp)
    try:
        esp._port.close()
    except Exception:
        pass
    say("factory: %s %s for %s flashed to %s; the board restarts - its board check:" % (name, version, dev_id, mac))
    # The image itself decides whether the board is the one it is for (its board check, before anything is
    # driven); its verdict comes on the serial log within a few seconds.
    lines = _verdict_lines(port)
    verdict = [l for l in lines if "board check" in l or "display did not start" in l or "panel answers" in l]
    for l in verdict[-3:]:
        say("  | " + l)
    if any("board check passed" in l for l in lines):
        _remember_board(mac, dev_id)
        say("factory: the board is a %s - %s runs" % (dev_id, name))
        if not _clock_talk(port, _zone_choice(zone), 12).report():
            err("factory: the clock was not set - try 'factory settime'")
        return 0
    failed = [l for l in lines if "board check failed" in l]
    if failed:
        reason = failed[-1].split("board check failed:", 1)[-1].replace("- nothing is driven", "").strip()
        err("factory: this board is NOT a %s (%s). The app drives nothing on it." % (dev_id, reason))
        err("         Flash the image for this board, or bring the factory firmware back: factory.cmd restore")
        return 1
    if any("display did not start" in l for l in lines):
        err("factory: board check passed, but the display did not start - see 'factory.cmd log'")
        return 1
    for l in lines[-8:]:
        err("  | " + l)
    err("factory: no verdict from the board within 15 s (%d log lines, the last shown). Watch it with: factory.cmd log" % len(lines))
    return 1


def _md5(data, off, size):
    return hashlib.md5(data[off:off + size]).hexdigest()


def verify(port, baud, path, board=True):
    sys.path.insert(0, HERE)
    import imagecheck
    bs = _backups()
    if path is None and board:
        # the newest backup of the board that is attached, if one is
        bport = _pick_port(port, optional=True)
        if bport:
            esptool, cmds, esp = _connect(bport, baud)
            mac = _mac(esp)
            cmds.reset_chip(esp)
            esp._port.close()
            mine = [b for b in bs if b.get("mac") == mac]
            if not mine:
                sys.exit("factory: no backup of the attached board %s yet - run 'factory backup' first" % mac)
            path = mine[-1]["_bin"]
            port = bport
    if path is None:
        if not bs:
            sys.exit("factory: no backups yet in %s" % BACKUPS)
        path = bs[-1]["_bin"]
    path = _find_backup(path)
    meta_path = path[:-4] + ".json" if path.endswith(".bin") else path + ".json"
    try:
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        sys.exit("factory: %s has no readable .json beside it" % path)
    fails, notes = [], []
    say("factory: verifying %s (%s, MAC %s, %s)" % (os.path.basename(path), meta.get("description", meta.get("chip")),
                                                    meta.get("mac"), meta.get("flash_size")))
    with open(path, "rb") as f:
        data = f.read()
    # 1. the file itself
    sha = hashlib.sha256(data).hexdigest()
    if sha != meta.get("sha256"):
        fails.append("the file's SHA-256 differs from the one written at backup time - the file was changed")
    if len(data) != meta.get("flash_bytes"):
        fails.append("the file holds %d bytes, the flash has %s" % (len(data), meta.get("flash_bytes")))
    say("  file          %s  SHA-256 %s" % ("ok  " if not fails else "FAIL", "as at backup time" if sha == meta.get("sha256") else "CHANGED"))
    # 2. what is inside
    rep = imagecheck.check(data, meta.get("chip", ""))
    if not rep.get("empty"):
        bl = rep["bootloader"]
        say("  bootloader    %s  at 0x%X%s%s" % ("ok  " if bl["ok"] else "FAIL", bl["offset"],
              (", built for " + bl["chip"]) if bl.get("chip") else "",
              ", checksum and SHA-256 match" if bl.get("sha_ok") else ", checksum matches, SHA-256 matches the header as built" if bl.get("built") else (", checksum matches" if bl.get("checksum_ok") else "")))
        say("  partitions    %s  %d entries%s" % ("ok  " if rep["partitions"] else "FAIL", len(rep["partitions"]),
              {"ok": ", MD5 of the table matches", "bad": ", MD5 of the table DOES NOT match", "absent": ""}[rep["pt_md5"]]))
        for e in rep["partitions"]:
            if e["type"] == 0:
                img = e["image"]
                if img["ok"]:
                    d = img["desc"] or {}
                    what = "app image, checksum%s match" % (" and SHA-256" if img["sha_ok"] else "")
                    if d:
                        what += ": %s %s, ESP-IDF %s%s" % (d["project"], d["version"], d["idf"], (", built " + d["date"]) if d["date"] else "")
                    state = "ok  "
                    if e.get("boots"):
                        what += "  <- starts"
                elif e.get("empty"):
                    state, what = "    ", "empty"
                elif e.get("leftover"):
                    state, what = "    ", "no valid image (does not start; leftover data)"
                else:
                    state, what = "FAIL", "; ".join(img["problems"])
            else:
                state, what = "    ", ("%d bytes in use" % e["used"]) if e["used"] else "empty"
            say("    %-16s %-9s 0x%06X %8d  %s %s" % (e["label"], e["kind"], e["offset"], e["size"], state, what))
    fails += rep["problems"]
    notes += rep["notes"]
    # 3. against the chip: the chip computes the MD5 of each region of its flash; no flash data travels
    if board:
        port = _pick_port(port, optional=True)
        if not port:
            notes.append("no single board found - compared without the board (add --port to compare with it)")
        else:
            esptool, cmds, esp = _connect(port, baud)
            mac = _mac(esp)
            if mac != meta.get("mac"):
                cmds.reset_chip(esp)
                notes.append("the board on %s is %s, the backup is of %s - not compared with the board" % (port, mac, meta.get("mac")))
            else:
                regs = imagecheck.regions(rep, len(data)) if rep["partitions"] else [("whole flash", 0, len(data), "code")]
                say("  board %s, MAC %s: the chip's MD5 of each region against the file" % (port, mac))
                changed_data = []
                for name, off, size, kind in regs:
                    if size <= 0:
                        continue
                    same = esp.flash_md5sum(off, size) == _md5(data, off, size)
                    if same and name == "bootloader area" and rep["bootloader"].get("own_sha") in fails:
                        fails.remove(rep["bootloader"]["own_sha"])
                        notes.append(rep["bootloader"]["own_sha"] + ". It is the same on the board, so the backup is a true copy of it")
                    if same:
                        say("    %-28s 0x%06X %8d  same" % (name, off, size))
                        continue
                    if kind == "data":
                        changed_data.append(name)
                        say("    %-28s 0x%06X %8d  changed (data the firmware may write)" % (name, off, size))
                        continue
                    blocks = []
                    for b in range(off, off + size, 0x10000):
                        n = min(0x10000, off + size - b)
                        if esp.flash_md5sum(b, n) != _md5(data, b, n):
                            blocks.append(b)
                    say("    %-28s 0x%06X %8d  DIFFERENT in %d blocks of 64 KB, from 0x%06X" % (name, off, size, len(blocks), blocks[0] if blocks else off))
                    fails.append("%s differs between the board and the backup" % name)
                cmds.reset_chip(esp)
                if changed_data:
                    notes.append("changed since the backup: %s - the firmware ran in between (reset after the backup) and may "
                                 "write there; the code regions are what matters for a restore" % ", ".join(changed_data))
    for n in notes:
        say("  note: " + n)
    if fails:
        for x in fails:
            err("  FAIL: " + x)
        if fails == [rep["bootloader"].get("own_sha")]:
            err("        That may be how the board came. With the board attached, verify compares the two and can tell.")
        err("factory: verify FAILED - do not rely on this backup")
        return 1
    say("factory: verify passed - the backup is complete and intact%s" % (
        ", and matches the board" if board and not any(n.startswith(("no single", "the board on")) for n in notes) else ""))
    return 0


def main(argv=None):
    global VERB
    argv = list(sys.argv[1:] if argv is None else argv)
    for f, v in (("-q", 0), ("--quiet", 0), ("-v", 2), ("--verbose", 2)):
        while f in argv:
            argv.remove(f)
            VERB = v
    if argv[:1] in (["fits"], ["preview"], ["live"], ["studio"], ["onboard"]):         # the tools for apps, with this environment
        sys.path.insert(0, HERE)
        if argv[0] != "fits":
            return __import__(argv[0]).main(argv)
        import resolve
        if len(argv) < 2:
            sys.exit("factory: fits which app? factory fits ../my-app")
        import cleaner
        cleaner.say(argv[1], "fits")
        return resolve.main(argv)
    ap = argparse.ArgumentParser(description="factory backup, restore and flashing of apps (Target-XS %s)" % VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("backup", "restore", "flash", "analyze", "recal", "probe"):
        p = sub.add_parser(name)
        p.add_argument("--port", help="serial port, e.g. COM5 or /dev/ttyUSB0; without it the one board found is used")
        p.add_argument("--baud", type=int, default=FAST)
        if name in ("flash", "analyze"):
            p.add_argument("--zone", help="the board keeps this time zone (Europe/Berlin), even if another PC sets the clock; auto: it follows the PC's zone again")
        if name == "probe":
            g = p.add_mutually_exclusive_group()
            g.add_argument("--board", help="run the board check of this board, whatever the pins say")
            g.add_argument("--ask", action="store_true", help="ask around on the I2C buses that can be seen")
        if name == "restore":
            p.add_argument("file", nargs="?", help="a backup (name or path); default: that of the attached board, asked for where there are several")
        if name == "flash":
            p.add_argument("--app", default="smoketest", help="another app: its name in apps/, or its folder (built with build.sh --app)")
            p.add_argument("device", nargs="?", help="board id; default: the one the board analyzer finds")
    sub.add_parser("list")
    sub.add_parser("marks", help="the recorded fingerprints, and where they differ")
    pd = sub.add_parser("doctor", help="every device seen: known, to the doctor, or foreign")
    pd.add_argument("device", nargs="?", help="the last 4 or more digits of a MAC")
    pr = sub.add_parser("release", help="let a device from the doctor go")
    pr.add_argument("device", help="the last 4 or more digits of its MAC")
    pr.add_argument("--for-all", action="store_true", help="for every device of this kind, once it is released for the one")
    sub.add_parser("ports")
    pt = sub.add_parser("settime", help="set the board's clock from this PC")
    pt.add_argument("--port")
    pt.add_argument("--zone", help="the board keeps this zone (Europe/Berlin), even if another PC sets the clock; auto: it follows the PC's zone again; "
                                   "without --zone: the PC's zone, unless the board keeps one")
    po = sub.add_parser("options", help="look for parts added to the board and keep the result there")
    po.add_argument("--port")
    pl = sub.add_parser("log")
    pl.add_argument("--port")
    pl.add_argument("--seconds", type=int, default=0, help="stop after this many seconds (default: Ctrl+C)")
    pl.add_argument("--reset", action="store_true", help="restart the board first, so the log begins at its boot")
    pv = sub.add_parser("verify")
    pv.add_argument("file", nargs="?")
    pv.add_argument("--port", help="serial port; without it the one board found is used, none: file checks only")
    pv.add_argument("--baud", type=int, default=FAST)
    pv.add_argument("--no-board", action="store_true", help="check the file only")
    a = ap.parse_args(argv)
    if a.cmd == "ports":
        return list_ports_cmd()
    if a.cmd == "settime":
        return settime(_pick_port(a.port), a.zone)
    if a.cmd == "options":
        return options(_pick_port(a.port))
    if a.cmd == "log":
        return log_cmd(_pick_port(a.port), a.seconds, a.reset)
    if a.cmd == "verify":
        return verify(a.port, a.baud, a.file, board=not a.no_board)
    if a.cmd == "flash":
        _app(a.app)             # a wrong --app stops here, before the port is opened
    if a.cmd in ("backup", "restore", "flash", "analyze", "recal", "probe"):
        a.port = _pick_port(a.port)
    if a.cmd == "probe":
        return probe(a.port, a.baud, a.board, a.ask)
    if a.cmd == "recal":
        return recal(a.port, a.baud)
    if a.cmd == "backup":
        backup(a.port, a.baud)
        return 0
    if a.cmd == "list":
        return list_backups()
    if a.cmd == "marks":
        return marks_cmd()
    if a.cmd == "doctor":
        return doctor(a.device)
    if a.cmd == "release":
        return release(a.device, a.for_all)
    if a.cmd == "restore":
        return restore(a.port, a.baud, a.file)
    if a.cmd == "analyze":
        return 0 if analyze(a.port, a.baud, a.zone) else 1
    if a.cmd == "flash":
        dev = a.device
        if not dev:
            dev = analyze(a.port, a.baud, a.zone)
            if not dev:
                return 1
            say("factory: now %s for %s" % (_app(a.app)[0], dev))
        return flash_app(a.port, a.baud, dev, a.zone, a.app)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("\nfactory: stopped")
    except Exception as e:                          # esptool errors: one line, not a traceback
        if type(e).__name__ not in ("FatalError", "SerialException", "NotImplementedInROMError", "UnsupportedCommandError"):
            raise
        sys.exit("factory: %s" % str(e).splitlines()[0])
