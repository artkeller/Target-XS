#!/usr/bin/env python3
# Target-XS - keep the factory firmware before anything of ours is flashed; flash only after that
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/factory.py ports                          the serial ports, boards marked
    python tools/factory.py backup  [--port P]             read the whole flash into backups/ (read only)
    python tools/factory.py list                           the backups, one line each
    python tools/factory.py verify  [--port P] [file.bin]  check a backup (default: the newest): its SHA-256, what is
                                                           inside (bootloader, partition table, apps), and - with the
                                                           board attached - region by region against the MD5s the
                                                           chip computes over its flash (reads no flash data: seconds)
    python tools/factory.py restore [--port P] [file.bin]  write a backup back (asks, the same board only); without
                                                           a file the newest backup of the attached board
    python tools/factory.py log     [--port P] [--reset]   the board's serial log (Ctrl+C ends); with --reset the
                                                           board restarts first and the log begins at its boot
    python tools/factory.py analyze [--port P] [--utc]     flash the board analyzer, report which board this is, set
                                                           its RTC to the PC's local time (with --utc: to UTC); the
                                                           RTC keeps which of the two it holds - with a backup only
    python tools/factory.py flash   [--port P] [--utc] [id]  without id: analyze first, then the Smoketest app for the board
                                                           found; with id: flash firmware/smoketest_<id>_<version>.bin
                                                           - refused without a backup of exactly this board (MAC);
                                                           afterwards the app's board check is read from the log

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
VERSION = "P1V1R1"
MAGIC = "TGXS-P1V1R1-20261225"
# TGXS_BACKUPS: another folder for the backups (the tests use a temporary one)
BACKUPS = os.environ.get("TGXS_BACKUPS") or os.path.join(ROOT, "backups")
FAST = 921600


def _esptool():
    try:
        import esptool
        import esptool.cmds as cmds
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
        print("factory: a %s adapter is plugged in, but the system made no serial port for it - driver missing?" % BOARD_VIDS[vid])
        if vid in DRIVER_HINT:
            print("         driver: " + DRIVER_HINT[vid])
    if not ps and not lost:
        print("factory: no serial ports - is the board plugged in (a data cable, not a charging-only cable)?")
        return 1
    return 0


def _pick_port(port, optional=False):
    if port:
        return port
    if optional:
        cands = [p for p in _ports() if p.vid in BOARD_VIDS]
        if len(cands) == 1:
            print("factory: using %s (%s)" % (cands[0].device, BOARD_VIDS[cands[0].vid]))
            return cands[0].device
        return None
    cands = [p for p in _ports() if p.vid in BOARD_VIDS]
    if len(cands) == 1:
        print("factory: using %s (%s)" % (cands[0].device, BOARD_VIDS[cands[0].vid]))
        return cands[0].device
    print("factory: %s - say which with --port:" % ("no board found" if not cands else "%d boards found" % len(cands)))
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
            print("factory: staying at 115200 baud (%s)" % e)
    # A larger receive buffer on Windows (pyserial's default is 4096 bytes). It did not cure the damaged reads
    # (measured on the ProArt): those come from the line rate, see READ_BAUDS. It stays, it costs nothing.
    if hasattr(esp._port, "set_buffer_size"):
        try:
            esp._port.set_buffer_size(rx_size=1 << 20, tx_size=1 << 16)
        except Exception as e:
            print("factory: receive buffer left at its default (%s)" % e)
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
    out = []
    for j in sorted(glob.glob(os.path.join(BACKUPS, "*.json"))):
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
                print("\rfactory: read %5.1f %% (%d of %d KB, %d KB erased, not transferred)  "
                      % (100.0 * done / total, done >> 10, total >> 10, skipped >> 10), end="", flush=True)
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
                    print("\nfactory: piece at 0x%06X damaged (%s) - connecting again%s, try %d of %d"
                          % (done, str(e).splitlines()[0], "" if native else " at %d baud" % bauds[step], attempt + 1, TRIES))
                    try:
                        esp._port.close()
                    except Exception:
                        pass
                    _, _, esp = _connect(port, 115200 if native else bauds[step])
            out.write(data)
            done += n
            secs = max((datetime.datetime.now() - t0).total_seconds(), 0.001)
            print("\rfactory: read %5.1f %% (%d of %d KB, %d KB erased, %.0f KB/s transferred%s)  "
                  % (100.0 * done / total, done >> 10, total >> 10, skipped >> 10, ((done - skipped) >> 10) / secs,
                     "" if native else ", %d baud" % bauds[step]),
                  end="", flush=True)
    print()
    if skipped:
        print("factory: %d KB were erased flash (checked piece by piece by the chip's MD5) and were not transferred" % (skipped >> 10))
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
    print("factory: %s, MAC %s, flash %s - reading all of it (read only) into %s.bin"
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
    print("factory: backup complete - %d bytes, SHA-256 %s%s" % (size, info["sha256"], " (the flash was empty)" if blank else ""))
    return base


def list_backups():
    bs = _backups()
    if not bs:
        print("factory: no backups yet in %s" % BACKUPS)
    for b in bs:
        ok = os.path.isfile(b["_bin"]) and _sha256(b["_bin"]) == b.get("sha256")
        print("%-20s %-17s %-5s %s  %s" % (b.get("read_utc", "?"), b.get("mac", "?"), b.get("flash_size", "?"),
                                          "ok " if ok else "BAD", os.path.basename(b["_bin"])))
    return 0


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
        # the newest complete backup of the board that is attached
        esptool, cmds, esp = _connect(port, baud)
        mac = _mac(esp)
        cmds.reset_chip(esp)
        esp._port.close()
        mine = [b for b in _backups() if b.get("mac") == mac]
        if not mine:
            sys.exit("factory: no backup of board %s in %s - nothing to restore" % (mac, BACKUPS))
        path = mine[-1]["_bin"]
        print("factory: newest backup of %s: %s" % (mac, os.path.basename(path)))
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
    print("factory: restored %s to %s" % (os.path.basename(path), mac))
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


def _watch(port, seconds, until=None, show=True, reset=False):
    """Print the board's log lines for up to <seconds>; stop early at a line containing one of <until>.
    With reset, the board is restarted once the port is open (EN pulled low through RTS, IO0 left high:
    a normal start), so the log begins at the boot. Returns all lines read. The port is closed at the end."""
    import time
    ser = _open_quiet(port, 6)
    if ser is None:
        print("factory: %s did not come back - no log" % port)
        return []
    if reset:
        ser.dtr = False
        ser.rts = True
        time.sleep(0.1)
        ser.rts = False
    lines, buf, t_end = [], b"", time.time() + seconds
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
                if until and any(u in line for u in until):
                    return lines
    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
    return lines


def log_cmd(port, seconds, reset=False):
    print("factory: the log of the board on %s%s (Ctrl+C ends; %s)"
          % (port, (" for %d s" % seconds) if seconds else "",
             "the board restarts now, the log begins at its boot" if reset else "the board is not reset"))
    if reset and _native_usb(port):
        print("factory: on the chip's own USB the port goes away during a restart; the first lines may be missing")
    _watch(port, seconds or 10 ** 9, reset=reset)
    return 0


def _local_offset_min(t=None):
    """the PC's offset from UTC now, in minutes (with daylight saving time as it is in force now)"""
    import time
    lt = time.localtime(t)
    return int(lt.tm_gmtoff // 60) if lt.tm_gmtoff is not None else -int((time.altzone if lt.tm_isdst > 0 else time.timezone) // 60)


def _time_cmd(utc, t):
    return "time %d utc\n" % int(t) if utc else "time %d %d\n" % (int(t), _local_offset_min(t))


def _analyzer_session(port, max_s=40, utc=False):
    """Read the analyzer's report after its start, send it the time (local with the offset, or UTC), read what it did with the RTC.
    Returns (result id or None, board lines, panel lines, rtc line, stack line)."""
    import time
    ser = _open_quiet(port, 8)
    if ser is None:
        return None, [], [], "port did not come back", None
    boards, panels, result, rtc, stack = {}, {}, None, None, None
    buf, t_end, sent = b"", time.time() + max_s, False
    try:
        while time.time() < t_end and rtc is None:
            buf += ser.read(512)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").strip()
                # TGXS lines, or DEVDB from an analyzer of ESP32-DeviceDB (the predecessor) still on a board
                if line.startswith("DEVDB "):
                    line = "TGXS " + line[len("DEVDB "):]
                if line.startswith("TGXS board "):
                    k, _, v = line[len("TGXS board "):].partition(": ")
                    boards[k] = v
                elif line.startswith("TGXS panel "):
                    k, _, v = line[len("TGXS panel "):].partition(": ")
                    panels[k] = v
                elif line.startswith("TGXS result: "):
                    result = line[len("TGXS result: "):]
                elif line.startswith("TGXS rtc: "):
                    rtc = line[len("TGXS rtc: "):]
                elif line.startswith("TGXS stack: ") and stack is None:
                    stack = line[len("TGXS stack: "):]
            if result is not None and not sent:
                ser.write(_time_cmd(utc, time.time()).encode())
                sent = True
    finally:
        ser.close()
    return result, boards, panels, rtc, stack


def analyze(port, baud, utc=False):
    """Flash the board analyzer for the chip found (only with a backup of exactly this board), let it tell
    which board of the database this is, and set the board's RTC to the PC's local time (utc: to UTC) if it
    has one; the RTC keeps which of the two it holds.
    Returns the board id, or None."""
    esptool, cmds, esp = _connect(port, baud)
    mac = _mac(esp)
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
    print("factory: backup of %s found (%s)" % (mac, os.path.basename(mine[-1]["_bin"])))
    cmds.write_flash(esp, [(int(meta["address"], 0), img)])
    cmds.reset_chip(esp)
    try:
        esp._port.close()
    except Exception:
        pass
    print("factory: board analyzer %s started - which board is this?" % VERSION)
    result, boards, panels, rtc, stack = _analyzer_session(port, utc=utc)
    for k in sorted(boards):
        print("  %-10s %s" % (k, boards[k]))
        if k in panels and not boards[k].startswith("passed"):
            print("  %-10s panel answers: %s" % ("", panels[k]))
    if result is None:
        print("factory: the analyzer did not report within 40 s - see 'factory log --reset'")
        return None
    print("factory: RTC: %s" % (rtc or "no answer"))
    if rtc and rtc.startswith("set") and not utc:
        print("factory: the RTC holds local time with the offset in force now; it does not follow daylight saving")
        print("         time (use --utc for UTC)")
    if stack:
        print("factory: analyzer stack: %s" % stack)
    if result == "none":
        print("factory: none of the boards in the database fits. The analyzer drives nothing; bring the factory")
        print("         firmware back with 'factory restore', or describe the board in devices/.")
        return None
    if result.startswith("ambiguous"):
        print("factory: more than one board fits (%s) - their guards need telling apart in devices/." % result[10:])
        return None
    _remember_board(mac, result)
    print("factory: the board is a %s" % result)
    return result


def flash_smoketest(port, baud, dev_id):
    img = os.path.join(ROOT, "firmware", "smoketest_%s_%s.bin" % (dev_id, VERSION))
    try:
        with open(img + ".json", encoding="utf-8") as f:
            meta = json.load(f)
        with open(img + ".sha256", encoding="utf-8") as f:
            want = f.read().split()[0]
    except (OSError, ValueError, IndexError):
        # not built for this board on purpose? The release list says why (a requirement the board lacks).
        try:
            with open(os.path.join(ROOT, "firmware", "release_smoketest_%s.json" % VERSION), encoding="utf-8") as f:
                rel = {b["board"]: b for b in json.load(f)["boards"]}
        except (OSError, ValueError, KeyError):
            rel = {}
        if dev_id in rel and not rel[dev_id].get("built"):
            sys.exit("factory: the Smoketest app is not built for %s: %s - nothing flashed" % (dev_id, rel[dev_id].get("reason", "?")))
        known = sorted(os.path.basename(x)[7:-len("_%s.bin" % VERSION)] for x in glob.glob(os.path.join(ROOT, "firmware", "smoketest_*_%s.bin" % VERSION)))
        sys.exit("factory: no Smoketest image for %r in firmware/ (there are: %s)" % (dev_id, ", ".join(known) or "none"))
    if _sha256(img) != want:
        sys.exit("factory: %s does not match its SHA-256 - not flashed" % os.path.basename(img))
    esptool, cmds, esp = _connect(port, baud)
    mac = _mac(esp)
    chip = esp.CHIP_NAME.replace("-", "").lower()
    if chip != meta["target"]:
        cmds.reset_chip(esp)
        sys.exit("factory: this board is an %s, the Smoketest image for %s needs an %s - not flashed"
                 % (esp.CHIP_NAME, dev_id, meta["target"]))
    mine = [b for b in _backups() if b.get("mac") == mac and os.path.isfile(b["_bin"]) and _sha256(b["_bin"]) == b.get("sha256")]
    if not mine:
        cmds.reset_chip(esp)
        sys.exit("factory: no complete backup of board %s yet - run 'factory backup --port %s' first. Not flashed." % (mac, port))
    print("factory: backup of %s found (%s)" % (mac, os.path.basename(mine[-1]["_bin"])))
    known = _boards().get(mac)
    if known and known != dev_id:
        if not _confirm("Board %s passed the board check as %s before. Flash the image for %s anyway? Type %s to go on: "
                        % (mac, known, dev_id, dev_id), dev_id):
            cmds.reset_chip(esp)
            sys.exit("factory: not flashed")
    cmds.write_flash(esp, [(int(meta["address"], 0), img)])
    cmds.reset_chip(esp)
    try:
        esp._port.close()
    except Exception:
        pass
    print("factory: Smoketest %s for %s flashed to %s; the board restarts - its board check:" % (meta.get("version", "?"), dev_id, mac))
    # The image itself decides whether the board is the one it is for (its board check, before anything is
    # driven); its verdict comes on the serial log within a few seconds.
    lines = _watch(port, 15, until=("board check passed", "panel answers", "display did not start"), show=False)
    if any("board check failed" in l for l in lines) and not any("panel answers" in l for l in lines):
        lines += _watch(port, 6, until=("panel answers",), show=False)
    verdict = [l for l in lines if "board check" in l or "display did not start" in l or "panel answers" in l]
    for l in verdict[-3:]:
        print("  | " + l)
    if any("board check passed" in l for l in lines):
        _remember_board(mac, dev_id)
        print("factory: the board is a %s - the Smoketest app runs" % dev_id)
        return 0
    failed = [l for l in lines if "board check failed" in l]
    if failed:
        reason = failed[-1].split("board check failed:", 1)[-1].replace("- nothing is driven", "").strip()
        print("factory: this board is NOT a %s (%s). The app drives nothing on it." % (dev_id, reason))
        print("         Flash the image for this board, or bring the factory firmware back: factory.cmd restore")
        return 1
    if any("display did not start" in l for l in lines):
        print("factory: board check passed, but the display did not start - see 'factory.cmd log'")
        return 1
    for l in lines[-8:]:
        print("  | " + l)
    print("factory: no verdict from the board within 15 s (%d log lines, the last shown). Watch it with: factory.cmd log" % len(lines))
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
    print("factory: verifying %s (%s, MAC %s, %s)" % (os.path.basename(path), meta.get("description", meta.get("chip")),
                                                    meta.get("mac"), meta.get("flash_size")))
    with open(path, "rb") as f:
        data = f.read()
    # 1. the file itself
    sha = hashlib.sha256(data).hexdigest()
    if sha != meta.get("sha256"):
        fails.append("the file's SHA-256 differs from the one written at backup time - the file was changed")
    if len(data) != meta.get("flash_bytes"):
        fails.append("the file holds %d bytes, the flash has %s" % (len(data), meta.get("flash_bytes")))
    print("  file          %s  SHA-256 %s" % ("ok  " if not fails else "FAIL", "as at backup time" if sha == meta.get("sha256") else "CHANGED"))
    # 2. what is inside
    rep = imagecheck.check(data, meta.get("chip", ""))
    if not rep.get("empty"):
        bl = rep["bootloader"]
        print("  bootloader    %s  at 0x%X%s%s" % ("ok  " if bl["ok"] else "FAIL", bl["offset"],
              (", built for " + bl["chip"]) if bl.get("chip") else "",
              ", checksum and SHA-256 match" if bl.get("sha_ok") else (", checksum matches" if bl.get("checksum_ok") else "")))
        print("  partitions    %s  %d entries%s" % ("ok  " if rep["partitions"] else "FAIL", len(rep["partitions"]),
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
            print("    %-16s %-9s 0x%06X %8d  %s %s" % (e["label"], e["kind"], e["offset"], e["size"], state, what))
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
                print("  board %s, MAC %s: the chip's MD5 of each region against the file" % (port, mac))
                changed_data = []
                for name, off, size, kind in regs:
                    if size <= 0:
                        continue
                    same = esp.flash_md5sum(off, size) == _md5(data, off, size)
                    if same:
                        print("    %-28s 0x%06X %8d  same" % (name, off, size))
                        continue
                    if kind == "data":
                        changed_data.append(name)
                        print("    %-28s 0x%06X %8d  changed (data the firmware may write)" % (name, off, size))
                        continue
                    blocks = []
                    for b in range(off, off + size, 0x10000):
                        n = min(0x10000, off + size - b)
                        if esp.flash_md5sum(b, n) != _md5(data, b, n):
                            blocks.append(b)
                    print("    %-28s 0x%06X %8d  DIFFERENT in %d blocks of 64 KB, from 0x%06X" % (name, off, size, len(blocks), blocks[0] if blocks else off))
                    fails.append("%s differs between the board and the backup" % name)
                cmds.reset_chip(esp)
                if changed_data:
                    notes.append("changed since the backup: %s - the firmware ran in between (reset after the backup) and may "
                                 "write there; the code regions are what matters for a restore" % ", ".join(changed_data))
    for n in notes:
        print("  note: " + n)
    if fails:
        for x in fails:
            print("  FAIL: " + x)
        print("factory: verify FAILED - do not rely on this backup")
        return 1
    print("factory: verify passed - the backup is complete and intact%s" % (
        ", and matches the board" if board and not any(n.startswith(("no single", "the board on")) for n in notes) else ""))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="factory backup, restore and Smoketest flashing (Target-XS %s)" % VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("backup", "restore", "flash", "analyze"):
        p = sub.add_parser(name)
        p.add_argument("--port", help="serial port, e.g. COM5 or /dev/ttyUSB0; without it the one board found is used")
        p.add_argument("--baud", type=int, default=FAST)
        if name in ("flash", "analyze"):
            p.add_argument("--utc", action="store_true", help="set the RTC to UTC (default: the PC's local time)")
        if name == "restore":
            p.add_argument("file", nargs="?", help="a backup (name or path); default: the newest of the attached board")
        if name == "flash":
            p.add_argument("device", nargs="?", help="board id; default: the one the board analyzer finds")
    sub.add_parser("list")
    sub.add_parser("ports")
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
    if a.cmd == "log":
        return log_cmd(_pick_port(a.port), a.seconds, a.reset)
    if a.cmd == "verify":
        return verify(a.port, a.baud, a.file, board=not a.no_board)
    if a.cmd in ("backup", "restore", "flash", "analyze"):
        a.port = _pick_port(a.port)
    if a.cmd == "backup":
        backup(a.port, a.baud)
        return 0
    if a.cmd == "list":
        return list_backups()
    if a.cmd == "restore":
        return restore(a.port, a.baud, a.file)
    if a.cmd == "analyze":
        return 0 if analyze(a.port, a.baud, a.utc) else 1
    if a.cmd == "flash":
        dev = a.device
        if not dev:
            dev = analyze(a.port, a.baud, a.utc)
            if not dev:
                return 1
            print("factory: now the Smoketest app for %s" % dev)
        return flash_smoketest(a.port, a.baud, dev)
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
