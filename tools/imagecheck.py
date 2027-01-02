#!/usr/bin/env python3
# Target-XS - checks what is inside a flash backup, without a board
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
Reads a full flash image (a backup) and checks it against the structures ESP-IDF writes:

  - the bootloader: an ESP image (first byte 0xE9) with its segments, its XOR checksum and, where the
    image carries one, its SHA-256 - both written by the build that made it;
  - the partition table at 0x8000: 32-byte entries (0xAA 0x50 ...) and the MD5 entry (0xEB 0xEB) over them;
  - every app partition: an ESP image with checksum and SHA-256 as above, and its app description
    (project name, version, date, ESP-IDF version);
  - whether the file merely repeats its first part (a flash smaller than reported).

Nothing here talks to a board. factory.py uses it for 'verify', together with the MD5s the chip computes.
"""
import hashlib
import struct
import zlib

PT_OFFSET = 0x8000
CHIP_IDS = {0: "ESP32", 2: "ESP32-S2", 5: "ESP32-C3", 9: "ESP32-S3", 12: "ESP32-C2", 13: "ESP32-C6",
            16: "ESP32-H2", 18: "ESP32-P4"}
APP_SUB = {0x00: "factory", 0x20: "test"}
DATA_SUB = {0x00: "ota", 0x01: "phy", 0x02: "nvs", 0x03: "coredump", 0x04: "nvs_keys", 0x05: "efuse",
            0x06: "undefined", 0x80: "esphttpd", 0x81: "fat", 0x82: "spiffs", 0x83: "littlefs"}


def bootloader_offset(chip_name):
    """the plain ESP32 starts its bootloader at 0x1000, the later chips at 0x0"""
    return 0x1000 if chip_name.replace("-", "").upper() == "ESP32" else 0x0


MODES = {0: "QIO", 1: "QOUT", 2: "DIO", 3: "DOUT"}
SPEEDS = {0: "40 MHz", 1: "26 MHz", 2: "20 MHz", 0xF: "80 MHz"}


def header_as_built(data, base, length):
    """A flashing tool may write flash mode, speed and size into the bootloader's header and leave the SHA-256 behind it
    as the build made it (bytes 2 and 3; the chip's ROM looks at the checksum only, which does not cover them). Tries every
    value of the two: (byte 2, byte 3) with which the stored SHA-256 is right, or None - then something else differs."""
    img, want = bytes(data[base:base + length - 32]), bytes(data[base + length - 32:base + length])
    rest = img[4:]
    for mode in range(16):
        for sf in range(256):
            h = hashlib.sha256(img[:2] + bytes((mode, sf)))
            h.update(rest)
            if h.digest() == want:
                return mode, sf
    return None


def header_text(mode, sf):
    size = "%d MB" % (1 << (sf >> 4)) if sf >> 4 <= 7 else "size code %d" % (sf >> 4)
    return "%s, %s, %s" % (MODES.get(mode, "mode %d" % mode), SPEEDS.get(sf & 15, "speed code %d" % (sf & 15)), size)


def esp_image(data, base, limit=None):
    """Walk an ESP image at data[base:]. Returns a dict: ok, problems, length, chip, checksum_ok, sha_ok, desc."""
    r = {"ok": False, "problems": [], "length": 0, "chip": None, "checksum_ok": None, "sha_ok": None, "desc": None}
    end = len(data) if limit is None else min(len(data), base + limit)
    if base + 24 > end:
        r["problems"].append("too short for an image header")
        return r
    if data[base] != 0xE9:
        r["problems"].append("first byte 0x%02X, an ESP image starts with 0xE9" % data[base])
        return r
    nseg = data[base + 1]
    chip_id = struct.unpack_from("<H", data, base + 12)[0]
    hash_appended = data[base + 23]
    r["chip"] = CHIP_IDS.get(chip_id, "chip id %d" % chip_id)
    if not 1 <= nseg <= 16:
        r["problems"].append("%d segments - not a plausible image" % nseg)
        return r
    pos = base + 24
    csum = 0xEF
    segs = []
    for i in range(nseg):
        if pos + 8 > end:
            r["problems"].append("segment %d header beyond the end" % i)
            return r
        load, ln = struct.unpack_from("<II", data, pos)
        pos += 8
        if ln > 16 * 1024 * 1024 or pos + ln > end:
            r["problems"].append("segment %d of %d bytes runs beyond the end" % (i, ln))
            return r
        seg = data[pos:pos + ln]
        # XOR of all bytes: fold the segment into 8-byte words first, then the remaining bytes
        x = 0
        n8 = ln - ln % 8
        if n8:
            for w in struct.unpack_from("<%dQ" % (n8 // 8), seg, 0):
                x ^= w
        for k in range(8):
            csum ^= (x >> (8 * k)) & 0xFF
        for b in seg[n8:]:
            csum ^= b
        segs.append((load, pos, ln))
        pos += ln
    pos += 15 - (pos - base) % 16              # padding so that the checksum byte ends a 16-byte block
    if pos >= end:
        r["problems"].append("checksum byte beyond the end")
        return r
    r["checksum_ok"] = data[pos] == csum
    if not r["checksum_ok"]:
        r["problems"].append("checksum 0x%02X stored, 0x%02X computed" % (data[pos], csum))
    pos += 1
    if hash_appended == 1:
        if pos + 32 > end:
            r["problems"].append("SHA-256 beyond the end")
        else:
            r["sha_ok"] = hashlib.sha256(data[base:pos]).digest() == bytes(data[pos:pos + 32])
            if not r["sha_ok"]:
                r["problems"].append("SHA-256 of the image does not match the one stored with it")
            pos += 32
    r["length"] = pos - base
    # app description: in an app's first segment, magic 0xABCD5432
    if segs:
        _, p0, ln0 = segs[0]
        if ln0 >= 256 and struct.unpack_from("<I", data, p0)[0] == 0xABCD5432:
            def s(off, n):
                return bytes(data[p0 + off:p0 + off + n]).split(b"\0")[0].decode("ascii", "replace")
            r["desc"] = {"version": s(16, 32), "project": s(48, 32), "time": s(80, 16), "date": s(96, 16), "idf": s(112, 32)}
    r["ok"] = not r["problems"]
    return r


def partitions(data):
    """The partition table at 0x8000. Returns (entries, md5_state, problems); md5_state: ok, bad, absent."""
    out, probs, md5_state = [], [], "absent"
    pos = PT_OFFSET
    while pos + 32 <= PT_OFFSET + 0xC00 and pos + 32 <= len(data):
        e = bytes(data[pos:pos + 32])
        if e[:2] == b"\xAA\x50":
            typ, sub, off, size = e[2], e[3], *struct.unpack_from("<II", e, 4)
            label = e[12:28].split(b"\0")[0].decode("ascii", "replace")
            if typ == 0:
                kind = APP_SUB.get(sub, "ota_%d" % (sub - 0x10) if 0x10 <= sub <= 0x1F else "app 0x%02X" % sub)
            elif typ == 1:
                kind = DATA_SUB.get(sub, "data 0x%02X" % sub)
            else:
                kind = "type 0x%02X/0x%02X" % (typ, sub)
            out.append({"label": label, "type": typ, "subtype": sub, "kind": kind, "offset": off, "size": size})
        elif e[:2] == b"\xEB\xEB":
            want = e[16:32]
            got = hashlib.md5(bytes(data[PT_OFFSET:pos])).digest()
            md5_state = "ok" if want == got else "bad"
            if md5_state == "bad":
                probs.append("the MD5 stored in the partition table does not match its entries")
        elif e == b"\xFF" * 32:
            break
        else:
            probs.append("unreadable entry at 0x%X" % pos)
            break
        pos += 32
    if not out:
        probs.append("no partition table at 0x8000")
    for e in out:
        if e["offset"] + e["size"] > len(data):
            probs.append("partition %s reaches beyond the end of the flash" % e["label"])
    return out, md5_state, probs


def repeats(data):
    """the size in bytes of a first part that the whole file merely repeats, or 0"""
    n = len(data)
    k = 1 << 20
    while k < n:
        if n % k == 0 and data[:k] * (n // k) == data:
            return k
        k <<= 1
    return 0


def used_bytes(data, off, size):
    """how many bytes of a region differ from 0xFF (erased flash)"""
    chunk = bytes(data[off:off + size])
    return len(chunk) - chunk.count(0xFF)


def ota_boot_slot(data, parts):
    """The OTA slot the bootloader will start, read from otadata (two 4 KB sectors, each beginning with
    ota_seq u32, seq_label[20], ota_state u32, crc u32 = CRC-32 of ota_seq). The valid entry with the higher
    sequence wins; slot = (seq - 1) mod number of OTA partitions. Returns the slot number, or None when
    otadata is empty or unreadable (then a factory app boots, or ota_0 if there is none)."""
    od = [e for e in parts if e["type"] == 1 and e["subtype"] == 0x00]
    n_ota = len([e for e in parts if e["type"] == 0 and 0x10 <= e["subtype"] <= 0x1F])
    if not od or not n_ota:
        return None
    best = None
    for k in range(2):
        off = od[0]["offset"] + k * 0x1000
        if off + 32 > len(data):
            continue
        seq, = struct.unpack_from("<I", data, off)
        crc, = struct.unpack_from("<I", data, off + 28)
        if seq in (0, 0xFFFFFFFF):
            continue
        raw = data[off:off + 4]
        if crc not in (zlib.crc32(raw, 0xFFFFFFFF) & 0xFFFFFFFF, zlib.crc32(raw) & 0xFFFFFFFF):
            continue
        if best is None or seq > best:
            best = seq
    return None if best is None else (best - 1) % n_ota


def check(data, chip_name):
    """Everything in one report: a dict with 'problems' (fatal), 'notes' and the parts found."""
    rep = {"problems": [], "notes": [], "partitions": [], "pt_md5": "absent"}
    if used_bytes(data, 0, len(data)) == 0:
        rep["notes"].append("the flash is empty (all bytes 0xFF): nothing to check inside, nothing to lose")
        rep["empty"] = True
        rep["repeats"] = 0
        rep["bootloader"] = {"ok": False, "offset": bootloader_offset(chip_name)}
        return rep
    rep["repeats"] = repeats(data)
    if rep["repeats"]:
        rep["problems"].append("the file repeats its first %d MB - the flash may be smaller than reported" % (rep["repeats"] >> 20))
    bo = bootloader_offset(chip_name)
    bl = esp_image(data, bo, PT_OFFSET - bo)
    rep["bootloader"] = bl = dict(bl, offset=bo)
    if bl["checksum_ok"] and bl["sha_ok"] is False and len(bl["problems"]) == 1:
        built = header_as_built(data, bo, bl["length"])
        if built:
            bl["ok"], bl["problems"], bl["built"] = True, [], built
            rep["notes"].append("the tool that flashed the bootloader changed its header (built for %s; now %s) and left the old SHA-256 "
                                "behind it. Everything else is as built, and the board starts like that"
                                % (header_text(*built), header_text(data[bo + 2], data[bo + 3])))
        else:
            bl["own_sha"] = "bootloader at 0x%X: %s" % (bo, bl["problems"][0])      # the board itself decides whether that is the backup's fault
    if not bl["ok"]:
        rep["problems"].append("bootloader at 0x%X: %s" % (bo, "; ".join(bl["problems"])))
    elif bl["chip"] and bl["chip"].replace("-", "").upper() != chip_name.replace("-", "").upper():
        rep["problems"].append("bootloader built for %s, the backup is from an %s" % (bl["chip"], chip_name))
    parts, md5_state, probs = partitions(data)
    rep["partitions"], rep["pt_md5"] = parts, md5_state
    rep["problems"] += probs
    if md5_state == "absent" and parts:
        rep["notes"].append("the partition table carries no MD5 entry (older tool or switched off) - its entries were read as they are")
    # which app starts: the OTA slot named in otadata, else the factory app, else ota_0
    slot = ota_boot_slot(data, parts)
    rep["boot_slot"] = slot
    factory = [e for e in parts if e["type"] == 0 and e["subtype"] == 0x00]
    def boots(e):
        if slot is not None:
            return e["type"] == 0 and e["subtype"] == 0x10 + slot
        if factory:
            return e is factory[0]
        return e["type"] == 0 and e["subtype"] == 0x10
    apps = 0
    for e in parts:
        if e["type"] == 0:
            img = esp_image(data, e["offset"], e["size"])
            e["image"] = img
            e["boots"] = boots(e)
            if img["ok"]:
                apps += 1
            elif used_bytes(data, e["offset"], min(e["size"], 4096)) == 0:
                e["empty"] = True
            elif e["boots"]:
                rep["problems"].append("app partition %s, the one that starts: %s" % (e["label"], "; ".join(img["problems"])))
            else:
                # an OTA slot that does not start may hold anything: an older or half-written update, leftovers
                e["leftover"] = True
                rep["notes"].append("app partition %s holds no valid image, but it is not the one that starts (leftover data of "
                                    "an earlier update, say); the backup keeps it as it is" % e["label"])
        else:
            e["used"] = used_bytes(data, e["offset"], e["size"])
    if parts and not apps:
        rep["problems"].append("no valid app image in any app partition")
    return rep


def regions(rep, total):
    """Flash split into named regions for comparing with the chip: bootloader area, partition table, each
    partition, and whatever lies between or after. kind: code (must match), data (may change while the
    firmware runs), free (outside every partition)."""
    out = [("bootloader area", 0, PT_OFFSET, "code"), ("partition table", PT_OFFSET, 0x1000, "code")]
    pos = PT_OFFSET + 0x1000
    for e in sorted(rep["partitions"], key=lambda e: e["offset"]):
        if e["offset"] > pos:
            out.append(("outside partitions", pos, e["offset"] - pos, "free"))
        out.append(("%s (%s)" % (e["label"], e["kind"]), e["offset"], e["size"], "code" if e["type"] == 0 else "data"))
        pos = max(pos, e["offset"] + e["size"])
    if pos < total:
        out.append(("outside partitions", pos, total - pos, "free"))
    return out
