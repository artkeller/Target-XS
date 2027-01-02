#!/usr/bin/env python3
# Target-XS - the catalog, the app manifests and the ESP32 board layer: check, decide, generate
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Target-XS in three layers:
  catalog/capabilities.yaml     the capabilities apps and boards share (platform-neutral)
  apps/<app>/requires.yaml      what an app requires and can use besides (or a manifest in the app's own repo)
  catalog/options/*.yaml        parts a user can add to a board; catalog/connectors.yaml: the plugs
  boards/esp32/devices/*.yaml   one file per ESP32 board: what it has and how it is wired - chip, display,
                                touch, backlight, sound, LED, sensors, the board check, defaults. A board may
                                extend another one (extends: <id>) and only name what differs. Register tables
                                live in boards/esp32/devices/init/.

    python tools/tgxs.py check                 validate every file and cross-check pins
    python tools/tgxs.py list [--ids]                  one line per board
    python tools/tgxs.py show <id>             the resolved board as JSON
    python tools/tgxs.py gen <id> <dir>        devcfg.h, devguard_board.h, sdkconfig.tgxs and devcfg.json for a build
    python tools/tgxs.py boards <target> <dir> devboards.h: the guards of every board for one target (analyzer)
    python tools/tgxs.py caps <id>             what the board has, by the capability catalog, with grades
    python tools/tgxs.py match <app> <id>      does the app fit the board? exit 0 yes, 3 no (and why)
    python tools/tgxs.py app <app>             folder, home, name, version and ui of an app, one per line (for build.sh)
    python tools/tgxs.py release <app>         the boards the app is built for, one per line (skipped ones and
                                                why go to stderr)
    python tools/tgxs.py options [<id>]        which added parts fit which board, and why not
    python tools/tgxs.py docs                  docs/BOARDS.md (boards, capabilities, apps) and docs/HARDWARE.md
                                               (the directory: plugs, what fits where, added parts, planned boards)

    gen <id> <dir> --app <app>   additionally devapp.h: the features the app is built with on this board
    gen <id> <dir> --manifest <file.yaml>   the same with a manifest kept in another project (e.g. MCS4-Twin);
                                 match and release take such a file, or its folder, in place of <app> as well

The capability catalog (catalog/capabilities.yaml, schema/app.schema.json) is platform-neutral: an app's manifest names
capabilities, not chips or pins. Board files, the board check and the drivers are this database's ESP32
side; a database for another platform keeps the same catalog, so one manifest serves every platform.

Nothing here talks to hardware."""
import copy
import difflib
import glob
import io
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PLATFORM = "esp32"          # the board layer this tool reads: boards/<PLATFORM>/devices


def _devices(root):
    return os.path.join(root, "boards", PLATFORM, "devices")
VERSION = "P1V1R20"
MAGIC = "TGXS-P1V1R20-20270102"
WITHOUT_GUARANTEE = "Determined to the best of our knowledge and belief, without guarantee. Nach bestem Wissen und Gewissen ermittelt, ohne Gewähr."
HEADER = ("Version: %s | Magic: %s | ID: P=TGXS O=SECON-TC U=<login at runtime>\n"
          "(C) 2026 Thomas Walloschke, secon trust consult") % (VERSION, MAGIC)


# ---- loading -------------------------------------------------------------------------------------
def _files(root=ROOT):
    return sorted(glob.glob(os.path.join(_devices(root), "*.yaml")))


_READ = {}


def raw_all(root=ROOT):
    out = {}
    for f in _files(root):
        s = os.stat(f)
        if _READ.get(f, (0,))[0] != (s.st_mtime_ns, s.st_size):             # reading YAML is slow, and with many boards that adds up
            with open(f, encoding="utf-8") as fh:
                _READ[f] = ((s.st_mtime_ns, s.st_size), yaml.safe_load(fh))
        d = copy.deepcopy(_READ[f][1])
        if not isinstance(d, dict) or "id" not in d:
            raise ValueError("%s: no id" % os.path.basename(f))
        if d["id"] in out:
            raise ValueError("%s: id %s twice" % (os.path.basename(f), d["id"]))
        d["_file"] = os.path.relpath(f, root)
        out[d["id"]] = d
    return out


def _merge(base, over):
    """dictionaries merge key by key; anything else (lists, values) is replaced"""
    r = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(r.get(k), dict):
            r[k] = _merge(r[k], v)
        else:
            r[k] = copy.deepcopy(v)
    return r


def resolve(dev_id, raws=None, root=ROOT, _seen=()):
    raws = raws or raw_all(root)
    if dev_id not in raws:
        raise KeyError("no board %s (known: %s)" % (dev_id, ", ".join(sorted(raws))))
    d = raws[dev_id]
    if dev_id in _seen:
        raise ValueError("extends loop at %s" % dev_id)
    if "extends" in d:
        base = resolve(d["extends"], raws, root, _seen + (dev_id,))
        base.pop("_file", None)
        own = {k: v for k, v in d.items() if k not in ("extends", "replace")}
        merged = _merge(base, own)
        for k in d.get("replace", []):              # sections the board states whole, not merged with its base
            merged[k] = copy.deepcopy(d[k])
        merged["extends"] = d["extends"]
        # the sources of the base stay valid for what was not overridden
        merged["sources"] = d.get("sources", []) + [s for s in base.get("sources", []) if s not in d.get("sources", [])]
        return merged if _seen else _held(merged)
    return copy.deepcopy(d) if _seen else _held(copy.deepcopy(d))


def _held(d):
    """the display as it is used: where defaults.orientation is not the panel's own, width and height change places. What the panel
    itself is stays in _panel (width, height), and how far the picture is turned on it in _turn (degrees, clockwise)"""
    x, f = d.get("display"), d.get("defaults", {})
    if not isinstance(x, dict) or "width" not in x or "height" not in x:
        return d                                         # an incomplete file: the check says so
    d["_panel"], d["_turn"] = (x["width"], x["height"]), 0
    if f.get("orientation", x.get("natural")) != x.get("natural"):
        x["width"], x["height"] = x["height"], x["width"]
        d["_turn"] = f.get("turn", 90)
    return d


def init_table(name, root=ROOT):
    with open(os.path.join(_devices(root), "init", name + ".yaml"), encoding="utf-8") as fh:
        t = yaml.safe_load(fh)
    seq = []
    for row in t["seq"]:
        reg, data, wait = row
        seq.append((int(reg), [int(x) for x in data], int(wait)))
    return seq


# ---- checking ------------------------------------------------------------------------------------
def _schema(root=ROOT):
    with open(os.path.join(root, "schema", "board.schema.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _pins(d):
    """every GPIO the board file assigns, with what it is for"""
    used = []

    def add(p, what):
        if isinstance(p, int) and p >= 0:
            used.append((p, what))
    if "i2c" in d:
        add(d["i2c"]["sda"], "i2c sda")
        add(d["i2c"]["scl"], "i2c scl")
    disp = d["display"]
    if "spi" in disp:
        for k in ("mosi", "miso", "sclk", "cs", "dc", "rst"):
            add(disp["spi"][k], "display " + k)
    if "rgb" in disp:
        for k in ("hsync_gpio", "vsync_gpio", "de_gpio", "pclk_gpio"):
            add(disp["rgb"][k], "display " + k)
        for i, p in enumerate(disp["rgb"]["data"]):
            add(p, "display data %d" % i)
    if "setup" in disp:
        add(disp["setup"]["sda"], "display setup sda")
        add(disp["setup"]["scl"], "display setup scl")
    bl = d["backlight"]
    if bl["kind"] == "gpio_pwm":
        add(bl["pin"], "backlight")
    t = d["touch"]
    for k in ("int", "clk", "din", "dout", "cs"):
        if isinstance(t.get(k), int):
            add(t[k], "touch " + k)
    s = d["sound"]
    if s["kind"] == "dac":
        add(s["dac_gpio"], "sound dac")
        if "amp_enable" in s:
            add(s["amp_enable"]["pin"], "sound amp enable")
    led = d["led"]
    if led["kind"] == "rgb_gpio":
        for k in ("r", "g", "b"):
            add(led[k], "led " + k)
    add(d["battery"].get("pin"), "battery voltage")
    return used


def check_one(d, raws, root=ROOT):
    import jsonschema
    errs = []
    clean = {k: v for k, v in d.items() if not k.startswith("_")}
    v = jsonschema.Draft202012Validator(_schema(root))
    for e in sorted(v.iter_errors(clean), key=lambda e: list(e.path)):
        errs.append("%s: %s" % ("/".join(str(p) for p in e.path) or "(top)", e.message))
    if errs:
        return errs
    if d["touch"]["controller"] != "none" and "sense" not in d["touch"]:
        errs.append("touch: a board with a touch controller states touch.sense (kind, points)")
    # pins: none twice, unless the board shares a bus on purpose (touch on the display's SPI bus)
    seen = {}
    shared_ok = {("display mosi", "touch din"), ("display miso", "touch dout"), ("display sclk", "touch clk")}
    for p, what in _pins(d):
        if p in seen and (seen[p], what) not in shared_ok:
            errs.append("GPIO %d used twice: %s and %s" % (p, seen[p], what))
        seen.setdefault(p, what)
    for p in d.get("safety", {}).get("never_drive", []):
        if p in seen:
            errs.append("GPIO %d is on the never-drive list but assigned to %s" % (p, seen[p]))
    if ("turn" in d["defaults"]) != (d["defaults"]["orientation"] != d["display"]["natural"]):
        errs.append("defaults.turn goes with an orientation that is not the panel's own (display.natural), and only with it")
    if d.get("_turn") and d["display"]["bus"] != "spi":
        errs.append("defaults.orientation: only a display on SPI turns the picture by itself")
    # targets: what the chip can do
    chip = d["chip"]
    if chip["target"] == "esp32":
        if d["display"]["bus"] == "rgb":
            errs.append("an RGB panel needs the ESP32-S3 LCD peripheral")
        if chip["psram"] == "octal":
            errs.append("the ESP32 has no octal PSRAM")
        if any(p > 39 for p, _ in seen.items()):
            errs.append("the ESP32 has no GPIO above 39")
    if d["display"]["bus"] == "rgb" and "rgb" not in d["display"]:
        errs.append("display bus rgb without rgb timing")
    if d["display"]["bus"] == "spi" and "spi" not in d["display"]:
        errs.append("display bus spi without spi pins")
    if d["guard"]["chip"] != chip["target"]:
        errs.append("guard chip %s differs from the target %s" % (d["guard"]["chip"], chip["target"]))
    port = d.get("i2c_port") or {}
    if port.get("reach") == "yes":
        if "i2c" not in d:
            errs.append("i2c_port: reachable, but the board names no i2c pins")
        own = {"touch": d["touch"].get("addrs", []) if d["touch"].get("bus") == "i2c" else [],
               "expander": [d["expander"]["addr"]] if d.get("expander", {}).get("addr") else []}
        for x in d.get("sensors", []):
            own[x["kind"]] = x.get("addrs", [x.get("addr")])
        for what, addrs in own.items():
            for a in addrs:
                if a not in taken(d):
                    errs.append("i2c_port.taken: 0x%02X (%s) is missing" % (a, what))
    fam = {x["id"] for x in connectors(root)["families"]}
    for x in d.get("connectors", []):
        if x["family"] not in fam:
            errs.append("connector family %r is not in catalog/connectors.yaml" % x["family"])
    if d["battery"]["kind"] == "adc" and not ("pin" in d["battery"] and "factor" in d["battery"]):
        errs.append("battery: adc needs pin and factor")
    exp_names = set(d.get("expander", {}).get("outputs", {}))
    refs = [d["backlight"].get("bit")] if d["backlight"]["kind"] == "expander_bit" else []
    if d["sound"]["kind"] == "buzzer_expander":
        refs.append(d["sound"].get("bit"))
    for k in ("cs", "rst"):
        r = d["display"].get("setup", {}).get(k)
        if isinstance(r, dict):
            refs.append(r["expander"])
    if isinstance(d["touch"].get("rst"), dict):
        refs.append(d["touch"]["rst"]["expander"])
    if isinstance(d["display"].get("rst"), dict):
        refs.append(d["display"]["rst"]["expander"])
    if isinstance(d["storage"].get("cs"), dict):
        refs.append(d["storage"]["cs"]["expander"])
    for x in d.get("io", []):
        if isinstance(x.get("pin"), dict):
            refs.append(x["pin"]["expander"])
    pid = d["guard"].get("panel_id")
    if pid and any(len(a) != len(pid["expect"]) for a in pid.get("also", [])):
        errs.append("guard.panel_id.also: every identity must have as many bytes as expect")
    for r in refs:
        if r not in exp_names:
            errs.append("expander output %r is not defined" % r)
    if "setup" in d["display"]:
        try:
            init_table(d["display"]["setup"]["init"], root)
        except (OSError, KeyError, ValueError) as e:
            errs.append("init table %s: %s" % (d["display"]["setup"]["init"], e))
    if d["touch"]["controller"] == "xpt2046" and d["touch"]["bus"] == "spi_shared" and d["display"]["bus"] != "spi":
        errs.append("touch on the display's SPI bus, but the display is not on SPI")
    return errs


# ---- added parts, plugs, planned boards ---------------------------------------------------------------
def _yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def options(root=ROOT):
    """the parts a user can add: catalog/options/*.yaml, checked against schema/option.schema.json"""
    import jsonschema
    with open(os.path.join(root, "schema", "option.schema.json"), encoding="utf-8") as f:
        v = jsonschema.Draft202012Validator(json.load(f))
    out = []
    for p in sorted(glob.glob(os.path.join(root, "catalog", "options", "*.yaml"))):
        o = _yaml(p)
        errs = ["%s: %s" % ("/".join(str(x) for x in e.path) or "(top)", e.message) for e in v.iter_errors(o)]
        fam = {x["id"] for x in connectors(root)["families"]}
        errs += [] if errs else ["connector family %r is not in catalog/connectors.yaml" % c["family"] for c in o["connectors"] if c["family"] not in fam]
        errs += [] if errs or o["provides"] in CAP_NAMES else ["provides %r is not in the capability catalog" % o["provides"]]
        if errs:
            raise SystemExit("tgxs: %s: %s" % (os.path.basename(p), "; ".join(errs)))
        out.append(o)
    return out


def connectors(root=ROOT):
    return _yaml(os.path.join(root, "catalog", "connectors.yaml"))


def planned(root=ROOT):
    """boards looked at, not measured: notes with sources, never built from"""
    out = [_yaml(p) for p in sorted(glob.glob(os.path.join(root, "boards", PLATFORM, "planned", "*.yaml")))]
    fam = {x["id"] for x in connectors(root)["families"]}
    for b in out:
        miss = [k for k in ("id", "name", "state", "chip", "display", "touch", "battery", "connectors", "recognition", "sources") if not b.get(k)]
        miss += [x["family"] for x in b.get("connectors", []) if x["family"] not in fam]
        if miss:
            raise SystemExit("tgxs: planned board %s: missing or unknown: %s" % (b.get("id"), ", ".join(miss)))
    return out


def taken(d):
    """the I2C addresses in use where a user can connect a part"""
    out = set()
    for x in (d.get("i2c_port") or {}).get("taken", []):
        out |= set(range(x[0], x[1] + 1)) if isinstance(x, list) else {x}
    return out


def option_on(o, d):
    """an added part on a board: {"reach", "free": the address entries that can be used, "direct": the first one is}"""
    port = d.get("i2c_port") or {"reach": "unknown"}
    free = [a for a in o["addrs"] if a["addr"] not in taken(d)] if port["reach"] == "yes" else []
    return {"reach": port["reach"], "free": free, "direct": bool(free) and "via" not in free[0]}


def option_words(o, d):
    r = option_on(o, d)
    if r["reach"] == "no":
        return "no: no I2C a user can reach"
    if r["reach"] == "unknown":
        return "not known yet: is there an I2C port?"
    if not r["free"]:
        return "no: every address it can have is taken"
    if not r["direct"]:
        return "only with an I2C address translator (%s) at %s: 0x%02X is taken on this board" % (
            r["free"][0]["via"].upper(), " or ".join("0x%02X" % a["addr"] for a in r["free"]), o["addrs"][0]["addr"])
    return "yes, at 0x%02X" % r["free"][0]["addr"]


def options_c(ds, single, root=ROOT):
    """C: the parts, and for each board the addresses where each may be looked for"""
    os_ = options(root)
    L = ["#include \"options.h\"", "static const opt_part_t OPT_PARTS[] = {"]
    L += ["    {%s, 0x%02X, 0x%04X, 0x%04X}," % (_c_str(o["id"]), o["identity"]["reg"], o["identity"]["mask"], o["identity"]["value"]) for o in os_]
    L += ["};", "#define OPT_PARTS_N %d" % len(os_)]
    inits = []
    for d in ds:
        tries = ["{%d, 0x%02X}" % (k, a["addr"]) for k, o in enumerate(os_) for a in option_on(o, d)["free"]]
        sym = "OPT_TRY_" + re.sub(r"[^A-Za-z0-9]", "_", d["id"]).upper()
        reach = "OPT_REACH_" + (d.get("i2c_port") or {"reach": "unknown"})["reach"].upper()
        L.append("static const opt_try_t %s[] = {%s};" % (sym, ", ".join(tries) or "{0, 0}"))
        inits.append("{%s, %s, %d}" % (reach, sym, len(tries)))
    L += ["static const opt_board_t DEV_OPTIONS = %s;" % inits[0]] if single else \
         ["static const opt_board_t DG_OPTIONS[] = {     // in the order of DG_BOARDS"] + ["    %s," % x for x in inits] + ["};"]
    return L


def check(root=ROOT):
    raws = raw_all(root)
    report = {}
    for i in sorted(raws):
        try:
            d = resolve(i, raws, root)
            report[i] = check_one(d, raws, root)
        except (KeyError, ValueError) as e:
            report[i] = [str(e)]
    return report


# ---- the README of each folder, for whoever changes something there --------------------------------------
READMES = ("apps/clock", "apps/smoketest", "boards/esp32", "boards/esp32/analyzer", "boards/esp32/app", "boards/esp32/battery", "boards/esp32/board",
           "boards/esp32/devguard", "boards/esp32/devices", "boards/esp32/lvgl_port", "boards/esp32/options", "boards/esp32/planned", "boards/esp32/probe",
           "boards/esp32/timekeep", "boms", "catalog", "governance", "prompt", "schema", "tests", "tools", "ui/fonts", "web")
README_PARTS = ("What is here", "How it works", "How it connects", "If you change something", "What not to touch")
README_MARK = "> **For developers.** This explains the folder you are in, not the project."


def readmes(root=ROOT):
    """what is wrong with the READMEs of the folders: one missing, a part missing, a file named that is gone, a file not named"""
    errs = []
    skip = {"README.md", "out", "firmware", "preview", "__pycache__", "sdkconfig", "sdkconfig.old", "dependencies.lock", "managed_components"}
    for p in READMES:
        top = os.path.join(root, *p.split("/"))
        path = os.path.join(top, "README.md")
        if not os.path.isfile(path):
            errs.append("%s has no README.md" % p)
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if README_MARK not in text:
            errs.append("%s/README.md: does not say that it is for developers and explains the folder" % p)
        errs += ["%s/README.md: no part \"%s\"" % (p, h) for h in README_PARTS if "\n## %s\n" % h not in text]
        table = text.split("## What is here", 1)[-1].split("\n## ", 1)[0]
        named = re.findall(r"^\| `([^`]+)` \|", table, re.M)
        for n in named:
            if not glob.glob(os.path.join(top, n)):
                errs.append("%s/README.md: names %s, which is not there" % (p, n))
        there = {x for x in os.listdir(top) if (x not in skip or p == "tools" and x == "preview") and not x.startswith(".")}
        covered = {os.path.relpath(x, top).split(os.sep)[0] for n in named for x in glob.glob(os.path.join(top, n))}
        errs += ["%s/README.md: does not name %s" % (p, x) for x in sorted(there - covered)]
        for link in re.findall(r"\]\(([^)#:]+)\)", text):
            if not os.path.exists(os.path.join(top, link)):
                errs.append("%s/README.md: the link to %s leads nowhere" % (p, link))
        # every file named from the top of the repository must be there as well
        for n in re.findall(r"`((?:apps|boards|boms|catalog|docs|governance|prompt|schema|tests|tools|ui)/[\w./-]+)`", text):
            if not os.path.exists(os.path.join(root, n)):
                errs.append("%s/README.md: names %s, which is not there" % (p, n))
    return errs


# ---- generating ----------------------------------------------------------------------------------
def _c_str(s):
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + re.sub("[\x01-\x09]", lambda x: "\\%03o" % ord(x.group(0)), s) + '"'


def gen_header(d, root=ROOT):
    L = ["// Target-XS - generated configuration for %s (from %s)" % (d["name"], d.get("_file", d["id"])),
         "// " + HEADER.replace("\n", "\n// "),
         "// Generated by tools/tgxs.py - do not edit; change the device file instead.",
         "#pragma once", "#include <stdint.h>", ""]

    def D(name, value):
        L.append("#define %-28s %s" % (name, value))
    D("DEV_ID", _c_str(d["id"]))
    D("DEV_NAME", _c_str(d["name"]))
    D("DEV_STATUS", _c_str(d["status"]))
    D("TGXS_VERSION", _c_str(VERSION))
    D("TGXS_MAGIC", _c_str(MAGIC))
    c = d["chip"]
    D("DEV_TARGET_" + c["target"].upper(), 1)
    D("DEV_FLASH_MB", c["flash_mb"])
    D("DEV_PSRAM_MB", c["psram_mb"])
    D("DEV_APP_MB", c["app_mb"])
    boot = {"esp32": 0, "esp32s3": 0}[c["target"]]           # the BOOT key; shared: the pin works for the board once it runs
    D("DEV_BOOT_GPIO", boot)
    D("DEV_BOOT_SHARED", 1 if boot in [p for p, _ in _pins(d)] else 0)
    if "i2c" in d:
        D("DEV_I2C", 1)
        D("DEV_I2C_SDA", d["i2c"]["sda"])
        D("DEV_I2C_SCL", d["i2c"]["scl"])
        D("DEV_I2C_HZ", d["i2c"]["hz"])
    else:
        D("DEV_I2C", 0)
    e = d.get("expander")
    if e:
        D("DEV_EXP_" + e["chip"].upper(), 1)
        D("DEV_EXP_ADDR", "0x%02X" % e.get("addr", 0))
        mask = 0
        for name, bit in sorted(e["outputs"].items(), key=lambda kv: kv[1]):
            D("DEV_EXP_BIT_" + name.upper(), bit)
            mask |= 1 << bit
        D("DEV_EXP_OUT_MASK", "0x%02X" % mask)
        idle = 0
        for name in e.get("idle_high", []):
            idle |= 1 << e["outputs"][name]
        D("DEV_EXP_IDLE", "0x%02X" % idle)
    else:
        D("DEV_EXP_NONE", 1)
    if d["battery"]["kind"] == "adc":
        D("DEV_BAT_ADC_GPIO", d["battery"]["pin"])
        D("DEV_BAT_FACTOR_X1000", int(round(d["battery"]["factor"] * 1000)))
    disp = d["display"]
    D("DEV_DISP_" + disp["bus"].upper(), 1)
    D("DEV_DISP_DRV_" + disp["driver"].upper(), 1)
    D("DEV_DISP_W", disp["width"])
    D("DEV_DISP_H", disp["height"])
    D("DEV_DISP_BGR", 1 if disp["color_order"] == "bgr" else 0)
    D("DEV_DISP_INVERT", 1 if disp["invert"] else 0)
    # how the panel's memory is mapped onto the glass: mirrored columns (MADCTL MX) or rows (MY)
    D("DEV_DISP_MIRROR_X", 1 if disp.get("mirror_x") else 0)
    D("DEV_DISP_MIRROR_Y", 1 if disp.get("mirror_y") else 0)
    D("DEV_DISP_LANDSCAPE", 1 if disp["width"] > disp["height"] else 0)
    D("DEV_DISP_TURN", d.get("_turn", 0))       # the picture on the panel, degrees clockwise: done by the display itself
    # the panel's own reset line where it is not part of the SPI pins or the set-up bus
    if isinstance(disp.get("rst"), dict):
        D("DEV_DISP_RST_EXP_BIT", e["outputs"][disp["rst"]["expander"]])
    elif isinstance(disp.get("rst"), int) and disp["rst"] >= 0:
        D("DEV_DISP_RST_GPIO", disp["rst"])
    if "spi" in disp:
        s = disp["spi"]
        D("DEV_SPI_HOST", {"hspi": "SPI2_HOST", "spi2": "SPI2_HOST", "vspi": "SPI3_HOST", "spi3": "SPI3_HOST"}[s["host"]])
        for k in ("mosi", "miso", "sclk", "cs", "dc", "rst", "hz"):
            D("DEV_SPI_" + k.upper(), s[k])
    if "rgb" in disp:
        r = disp["rgb"]
        D("DEV_RGB_PCLK_HZ", r["pclk_hz"])
        for k in ("pulse", "back", "front"):
            D("DEV_RGB_HSYNC_" + k.upper(), r["hsync"][k])
            D("DEV_RGB_VSYNC_" + k.upper(), r["vsync"][k])
        D("DEV_RGB_PCLK_NEG", 1 if r["pclk_active_neg"] else 0)
        for k in ("hsync_gpio", "vsync_gpio", "de_gpio", "pclk_gpio"):
            D("DEV_RGB_" + k.upper(), r[k])
        D("DEV_RGB_DATA", "{" + ", ".join(str(p) for p in r["data"]) + "}")
    if "setup" in disp:
        st = disp["setup"]
        D("DEV_SETUP_SPI9", 1)
        D("DEV_SETUP_SDA", st["sda"])
        D("DEV_SETUP_SCL", st["scl"])
        for k in ("cs", "rst"):
            if isinstance(st[k], dict):
                D("DEV_SETUP_%s_EXP_BIT" % k.upper(), e["outputs"][st[k]["expander"]])
            else:
                D("DEV_SETUP_%s_GPIO" % k.upper(), st[k])
        seq = init_table(st["init"], root)
        flat = []
        for reg, data, wait in seq:
            flat += [reg, len(data), wait & 0xFF, wait >> 8] + data
        L.append("// register table %s: per entry register, count, wait (lo, hi), data" % st["init"])
        D("DEV_SETUP_INIT_LEN", len(flat))
        D("DEV_SETUP_INIT", "{" + ", ".join("0x%02X" % b for b in flat) + "}")
    bl = d["backlight"]
    D("DEV_BL_" + bl["kind"].upper(), 1)
    if bl["kind"] == "gpio_pwm":
        D("DEV_BL_PIN", bl["pin"])
    else:
        D("DEV_BL_EXP_BIT", e["outputs"][bl["bit"]])
    D("DEV_BL_ACTIVE_HIGH", 1 if bl["active_high"] else 0)
    t = d["touch"]
    D("DEV_TOUCH_" + t["controller"].upper(), 1)
    D("DEV_TOUCH_BUS_" + t["bus"].upper(), 1)
    if t.get("addrs"):
        D("DEV_TOUCH_ADDRS", "{" + ", ".join("0x%02X" % a for a in t["addrs"]) + "}")
    for k in ("int", "clk", "din", "dout", "cs", "hz"):
        if k in t:
            D("DEV_TOUCH_" + k.upper(), t[k])
    if isinstance(t.get("rst"), dict):
        D("DEV_TOUCH_RST_EXP_BIT", e["outputs"][t["rst"]["expander"]])
    elif isinstance(t.get("rst"), int):
        D("DEV_TOUCH_RST_GPIO", t["rst"])
    D("DEV_TOUCH_CALIBRATE", 1 if t.get("calibrate") else 0)
    s = d["sound"]
    D("DEV_SOUND_" + s["kind"].upper(), 1)
    if s["kind"] == "dac":
        D("DEV_SOUND_DAC_GPIO", s["dac_gpio"])
        amp = s.get("amp_enable")               # some amplifiers are always on
        D("DEV_SOUND_AMP_PIN", amp["pin"] if amp else -1)
        D("DEV_SOUND_AMP_ACTIVE_LOW", 1 if amp and amp["active_low"] else 0)
    if s["kind"] == "buzzer_expander":
        D("DEV_SOUND_EXP_BIT", e["outputs"][s["bit"]])
    D("DEV_SOUND_MIN_STEP_MS", s.get("min_step_ms", 2))
    D("DEV_SOUND_DEFAULT_ON", 1 if s.get("default_on", s["kind"] != "none") else 0)
    led = d["led"]
    D("DEV_LED_" + led["kind"].upper(), 1)
    if led["kind"] == "rgb_gpio":
        D("DEV_LED_R", led["r"])
        D("DEV_LED_G", led["g"])
        D("DEV_LED_B", led["b"])
        D("DEV_LED_ACTIVE_LOW", 1 if led.get("active_low") else 0)
        D("DEV_LED_MAX_DUTY", led.get("max_duty", 100))
    for sen in d.get("sensors", []):
        D("DEV_HAS_" + sen["kind"].upper(), 1)
        if "addrs" in sen:
            D("DEV_%s_ADDRS" % sen["kind"].upper(), "{" + ", ".join("0x%02X" % a for a in sen["addrs"]) + "}")
        else:
            D("DEV_%s_ADDR" % sen["kind"].upper(), "0x%02X" % sen["addr"])
    g = d["guard"]
    D("DEV_GUARD_MIN_FLASH_MB", g["min_flash_mb"])
    D("DEV_GUARD_MIN_PSRAM_MB", g.get("min_psram_mb", 0))
    D("DEV_GUARD_PULLED_UP", "{" + ", ".join(str(p) for p in g.get("pulled_up", [])) + "}")
    D("DEV_GUARD_PULLED_UP_N", len(g.get("pulled_up", [])))
    D("DEV_GUARD_NOT_PULLED_UP", "{" + ", ".join(str(p) for p in g.get("not_pulled_up", [])) + "}")
    D("DEV_GUARD_NOT_PULLED_UP_N", len(g.get("not_pulled_up", [])))
    ids = []
    for x in g.get("i2c_ids", []):
        for a in x.get("addrs", [x.get("addr")]):
            ids.append("{0x%02X, %d, %d, %s}" % (a, x.get("reg", -1), x.get("value", -1), _c_str(x["what"])))
    L.append("typedef struct { uint8_t addr; int16_t reg; int16_t value; const char* what; } dev_i2c_id_t;")
    L.append("typedef struct { uint8_t addr; int16_t reg; int16_t value; const char* what; uint8_t group; } dev_i2c_id_g_t;")
    groups = []
    for gi, x in enumerate(g.get("i2c_ids", [])):
        for a in x.get("addrs", [x.get("addr")]):
            groups.append("{0x%02X, %d, %d, %s, %d}" % (a, x.get("reg", -1), x.get("value", -1), _c_str(x["what"]), gi))
    D("DEV_GUARD_I2C_IDS", "{" + ", ".join(groups) + "}")
    D("DEV_GUARD_I2C_IDS_N", len(groups))
    D("DEV_GUARD_I2C_GROUPS", len(g.get("i2c_ids", [])))
    if "panel_id" in g:
        D("DEV_GUARD_PANEL_CMD", "0x%02X" % g["panel_id"]["cmd"])
        D("DEV_GUARD_PANEL_EXPECT", "{" + ", ".join("0x%02X" % b for b in g["panel_id"]["expect"]) + "}")
        D("DEV_GUARD_PANEL_N", len(g["panel_id"]["expect"]))
        D("DEV_GUARD_PANEL_WHAT", _c_str(g["panel_id"]["what"]))
        # other identities the same board is known to answer with (another panel batch, the datasheet default)
        alts = [a for a in g["panel_id"].get("also", []) if len(a) == len(g["panel_id"]["expect"])]
        D("DEV_GUARD_PANEL_ALT_N", len(alts))
        if alts:
            D("DEV_GUARD_PANEL_ALT", "{" + ", ".join("{" + ", ".join("0x%02X" % b for b in a) + "}" for a in alts) + "}")
    df = d["defaults"]
    D("DEV_DEF_LANDSCAPE", 1 if df["orientation"] == "landscape" else 0)
    D("DEV_DEF_DIM_AFTER_S", df["dim_after_s"])
    D("DEV_DEF_OFF_AFTER_S", df["off_after_s"])
    nd = d.get("safety", {}).get("never_drive", [])
    D("DEV_NEVER_DRIVE", "{" + ", ".join(str(p) for p in nd) + "}")
    D("DEV_NEVER_DRIVE_N", len(nd))
    return "\n".join(L) + "\n"


def gen_sdkconfig(d):
    c = d["chip"]
    L = ["# Target-XS - sdkconfig defaults for %s" % d["name"], "# " + HEADER.replace("\n", "\n# "),
         'CONFIG_IDF_TARGET="%s"' % c["target"],
         "CONFIG_ESPTOOLPY_FLASHSIZE_%dMB=y" % c["flash_mb"],
         'CONFIG_ESPTOOLPY_FLASHSIZE="%dMB"' % c["flash_mb"],
         "CONFIG_PARTITION_TABLE_CUSTOM=y",
         'CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions_app%d.csv"' % c["app_mb"],
         "CONFIG_FREERTOS_HZ=1000",
         "CONFIG_ESP_TASK_WDT_TIMEOUT_S=10"]
    if c["psram"] == "octal":
        L += ["CONFIG_SPIRAM=y", "CONFIG_SPIRAM_MODE_OCT=y", "CONFIG_SPIRAM_SPEED_80M=y", "CONFIG_SPIRAM_USE_MALLOC=y"]
    elif c["psram"] == "quad":
        L += ["CONFIG_SPIRAM=y", "CONFIG_SPIRAM_USE_MALLOC=y"]
    if c["target"] == "esp32s3" and c["psram"] != "none":
        # code and constants run from the PSRAM: a write to the flash (a setting is kept) then does not stop the picture
        L += ["CONFIG_SPIRAM_XIP_FROM_PSRAM=y"]
    if c["target"] == "esp32s3":
        L += ["CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240=y"]
    else:
        L += ["CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240=y"]
    if c["usb"] == "native":
        L += ["CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y"]
    else:
        L += ["CONFIG_ESP_CONSOLE_UART_DEFAULT=y"]
    return "\n".join(L) + "\n"


# ---- capabilities: what a board has, in one catalog for boards and apps ---------------------------------
# The static side. A board file says what is there (with its grade); an app's manifest
# (apps/<app>/requires.yaml) says what it needs and what it can use besides. tgxs matches the two at build
# time: a missing requirement means no build for that board, named with its reason; an optional capability
# the board lacks is not built in at all. Whether a built-in part answers is the app's business at run time.
def load_catalog(root=ROOT):
    """[(name, what)] from catalog/capabilities.yaml, in its order"""
    with open(os.path.join(root, "catalog", "capabilities.yaml"), encoding="utf-8") as fh:
        c = yaml.safe_load(fh)
    return [(x["name"], x["what"]) for x in c["capabilities"]]


CAPS = load_catalog()
CAP_NAMES = [c for c, _ in CAPS]


def capabilities(d):
    """{capability: {"has": bool, "grade": grade or None, "what": short text}} in catalog order"""
    sens = {x["kind"]: x for x in d.get("sensors", [])}
    bl, t = d["backlight"], d["touch"]
    dim = bl["kind"] == "gpio_pwm" or bl.get("dimmable", False)
    io = d.get("io", [])

    def io_of(kind):
        xs = [x for x in io if x["kind"] == kind]
        return bool(xs), (xs[0]["grade"] if xs else None), ", ".join(x["name"] for x in xs)
    disp = d["display"]
    r = {
        "display": (True, disp["grade"], "%s %s %dx%d" % (disp["driver"].upper(), disp["bus"].upper(), disp["width"], disp["height"])),
        "backlight": (True, bl["grade"], "PWM" if bl["kind"] == "gpio_pwm" else "expander bit"),
        "backlight_dim": (dim, bl["grade"] if dim else None, "dimmable" if dim else ""),
        "touch": (t["controller"] != "none", t.get("grade"), t["controller"].upper() if t["controller"] != "none" else ""),
        "multitouch": (t.get("sense", {}).get("points", 0) >= 2, t.get("sense", {}).get("grade"), "%d points" % t["sense"]["points"] if t.get("sense", {}).get("points", 0) >= 2 else ""),
        "sound": (d["sound"]["kind"] != "none", d["sound"].get("grade"), d["sound"]["kind"].replace("_", " ") if d["sound"]["kind"] != "none" else ""),
        "led": (d["led"]["kind"] != "none", d["led"].get("grade"), "RGB" if d["led"]["kind"] != "none" else ""),
        "imu": ("qmi8658" in sens, sens.get("qmi8658", {}).get("grade"), "QMI8658" if "qmi8658" in sens else ""),
        "rtc": ("pcf85063" in sens, sens.get("pcf85063", {}).get("grade"), "PCF85063" if "pcf85063" in sens else ""),
        "rtc_battery": ("rtc_battery" in d, d.get("rtc_battery", {}).get("grade"), d.get("rtc_battery", {}).get("kind", "")),
        "psram": (d["chip"]["psram_mb"] > 0, d["chip"]["grade"] if d["chip"]["psram_mb"] else None,
                  "%d MB" % d["chip"]["psram_mb"] if d["chip"]["psram_mb"] else ""),
        "storage": (d["storage"]["kind"] == "tf", d["storage"].get("grade"),
                    {"tf": "TF card", "unknown": "not known yet", "none": ""}[d["storage"]["kind"]]),
        "battery": (d["battery"]["kind"] != "none", d["battery"].get("grade"), "ADC" if d["battery"]["kind"] != "none" else ""),
        "di": io_of("di"), "do": io_of("do"), "can": io_of("can"), "rs485": io_of("rs485"),
    }
    return {c: {"has": r[c][0], "grade": r[c][1], "what": r[c][2]} for c in CAP_NAMES}


def _app_schema(root=ROOT):
    with open(os.path.join(root, "schema", "app.schema.json"), encoding="utf-8") as fh:
        return json.load(fh)


def app_names(root=ROOT):
    return sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(root, "apps", "*", "requires.yaml")))


def _is_manifest_path(app):
    return app.endswith((".yaml", ".yml")) or os.sep in app or "/" in app or app in (".", "..")


NAMES = ("board.name", "board.id", "board.status", "version", "app.name", "app.version", "copyright")


# what lives in a text: {time}, {date}, {weekday} - with a form after a colon if wanted. On the board one byte below 32 stands for
# each part (boards/esp32/lvgl_port/shows.c); the longest text it can be is what the resolver looks for a font with
LIVE = {"time": ("HH:MM", {"HH": (1, "00"), "MM": (2, "00"), "SS": (3, "00")}),
        "date": ("YYYY-MM-DD", {"YYYY": (4, "0000"), "MM": (5, "00"), "DD": (6, "00")}),
        "weekday": ("en", {"en": (7, "Wednesday"), "de": (8, "Donnerstag")})}


def _live(name, form, longest):
    std, parts = LIVE[name]
    out, form = "", std if form is None else form
    found = [x for x in re.split("(%s)" % "|".join(parts), form) if x]
    if name == "weekday" and form not in parts or not any(x in parts for x in found):
        raise SystemExit("resolve: {%s:%s} says nothing; its parts are %s, as in {%s:%s}" % (name, form, ", ".join(parts), name, std))
    for x in found:
        if x not in parts and re.search("[A-Za-z]", x):
            raise SystemExit("resolve: {%s:%s}: %s is not known; the parts are %s" % (name, form, x.strip(), ", ".join(parts)))
        out += (parts[x][1] if longest else chr(parts[x][0])) if x in parts else x
    return out


DEMO = " \u00b7 demo"                                    # stands behind every value that is made up: nobody shall take it for a real one


def fill(text, m, d, longest=True):
    """the names in braces in a text of requires.yaml: what they are on this board. {board.name} is a name; {0} or { } is text.
    What lives ({time}) is its longest text, or with longest=False what the board fills in"""
    what = {"board.name": d["name"], "board.id": d["id"], "board.status": d["status"], "version": VERSION, "app.name": m["name"], "app.version": m.get("version", VERSION),
            "copyright": m.get("copyright") or ""}
    made_up = m.get("demo") or {}
    known = list(NAMES) + list(LIVE) + [k for k in made_up if k not in LIVE]

    def one(x):
        name = x.group(1)
        if name in LIVE:
            return _live(name, x.group(2), longest)
        if name in made_up:
            return made_up[name] + DEMO
        if name not in what:
            near = difflib.get_close_matches(name, known, 1, 0.4)
            raise SystemExit("resolve: {%s} is not known; possible are {%s}%s" % (name, "}, {".join(known), "; is it {%s}?" % near[0] if near else
                                                                                  "; a value nothing measures yet goes under demo:"))
        if x.group(2) is not None:
            raise SystemExit("resolve: {%s:%s}: only {%s} have a form after a colon" % (name, x.group(2), "}, {".join(LIVE)))
        return str(what[name])
    return re.sub(r"\{([a-z]+(?:[._][a-z0-9]+)*)(?::([^{}]*))?\}", one, text)


def seconds(v):
    """30, "30 s", "10 min" or "2 h" """
    if isinstance(v, (int, float)):
        return v
    n, unit = re.fullmatch(r"([0-9.]+) ?(s|min|h)", v).groups()
    return float(n) * {"s": 1, "min": 60, "h": 3600}[unit]


WAKE = {"touch": 1, "imu": 2, "boot": 4}


def idle_macros(m):
    """nobody is there (idle:), for boards/esp32/lvgl_port/idle.c"""
    i = m.get("idle")
    if not i:
        return ["#define %-28s 0" % "APP_IDLE"]
    dim, sleep = i.get("dim"), i.get("sleep")
    a, b = seconds(dim["after"]) if dim else 0, seconds(sleep["after"]) if sleep else 0
    if a and b and b <= a:
        raise SystemExit("resolve: idle: sleep comes after %g s, dim after %g s; the board has to dim before it sleeps" % (b, a))
    return ["#define %-28s 1" % "APP_IDLE", "#define %-28s %d" % ("APP_IDLE_DIM_MS", a * 1000), "#define %-28s %d" % ("APP_IDLE_DIM_TO", dim["to"] if dim else 0),
            "#define %-28s %d" % ("APP_IDLE_SLEEP_MS", b * 1000), "#define %-28s %d" % ("APP_IDLE_WAKE", sum(WAKE[x] for x in i.get("wake", ["touch", "boot"])))]


TOUCH_MEANS = "it says where on the screen a finger has to hit, not how the text is aligned"


def _said(m, e):
    """an error of the schema in words: the region by its name, and what would be possible"""
    p, where = list(e.path), []
    if len(p) > 2 and p[0] == "design" and p[1] in ("portrait", "landscape") and isinstance(p[2], int):
        r = m["design"][p[1]][p[2]]
        where, p = ["region %s (%s)" % (r.get("name", "no. %d" % (p[2] + 1)) if isinstance(r, dict) else "no. %d" % (p[2] + 1), p[1])], p[3:]
    where += ["/".join(str(x) for x in p)] if p else []
    if e.validator == "enum":
        what = "%r is not possible here, only: %s%s" % (e.instance, ", ".join(str(x) for x in e.validator_value), "; " + TOUCH_MEANS if p[-1:] == ["touch"] else "")
    elif e.validator == "additionalProperties":
        known = e.schema.get("properties", {})
        extra = [k for k in e.instance if k not in known]
        near = [n for k in extra for n in difflib.get_close_matches(k, known, 1)]
        what = "%s is not known here%s" % (", ".join(map(str, extra)), "; is it %s?" % ", ".join(near) if near else "")
    elif e.validator == "required":
        what = "%s is missing" % ", ".join(k for k in e.validator_value if k not in e.instance)
    else:
        what = e.message
    return "%s: %s" % (", ".join(where) or "(top)", what)


def place_regions(g):
    """the regions of a design with every y and h as a number: without y a region stands below the one before it, "same" beside
    it, and h: rest takes what the others of its page leave; a fixed text (show) is its own longest text"""
    lo, hi = g["min_px"]["short"], g["min_px"]["long"]
    if lo > hi:
        raise SystemExit("resolve: min_px: short (%d) is larger than long (%d); short is the shorter side of the screen, whichever way the board stands" % (lo, hi))
    for side in ("portrait", "landscape"):
        pages = {}
        for r in g.get(side, []):
            pages.setdefault(r.get("page", "main"), []).append(r)
            if "show" in r:
                r.setdefault("text", {}).setdefault("longest", r["show"])
        for rs in pages.values():
            rest = [r for r in rs if r["h"] == "rest"]
            if len(rest) > 1:
                raise SystemExit("resolve: %s: h: rest stands in %s; only one region of a page can take the rest" % (side, " and ".join(r["name"] for r in rest)))
            for r in rs[rs.index(rest[0]) + 1:] if rest else []:
                if isinstance(r.get("y"), (int, float)):
                    raise SystemExit("resolve: %s: region %s has a y of its own below %s, which takes the rest; leave the y out" % (side, r["name"], rest[0]["name"]))

            def stack(h):
                end, before, ys = 0.0, 0.0, []
                for r in rs:
                    y = r.get("y")
                    if y == "same" and not ys:
                        raise SystemExit("resolve: %s: region %s is the first of its page, there is none to stand beside (y: same)" % (side, r["name"]))
                    if isinstance(y, (int, float)) or y == "same":
                        if "gap" in r:
                            raise SystemExit("resolve: %s: region %s has both y and gap; gap is only for a region without y" % (side, r["name"]))
                    y = before if y == "same" else end + r.get("gap", 0) if y is None else y
                    before = round(y, 4)
                    ys.append(before)
                    end = max(end, round(y + (h if r["h"] == "rest" else r["h"]), 4))
                return ys, end
            free = round(100 - stack(0)[1], 4) if rest else 0
            if rest and free <= 0:
                raise SystemExit("resolve: %s: nothing is left for region %s (h: rest); the others of its page take %g %% of the height" % (side, rest[0]["name"], 100 - free))
            for r, y in zip(rs, stack(free)[0]):
                r["y"] = y
                r["h"] = free if r["h"] == "rest" else r["h"]
                r.pop("gap", None)


def load_app(app, root=ROOT):
    """an app's manifest: by name from apps/<app>/requires.yaml, or from a file or folder anywhere (another project's
    repository, e.g. MCS4-Twin) - always checked against this database's schema and capability catalog"""
    import jsonschema
    external = _is_manifest_path(app)
    path = os.path.abspath(app) if external else os.path.join(root, "apps", app, "requires.yaml")
    if os.path.isdir(path):
        path = os.path.join(path, "requires.yaml")
    if not os.path.isfile(path):
        if external:
            raise SystemExit("tgxs: no manifest file %s" % path)
        raise SystemExit("tgxs: no manifest for app %r (apps/%s/requires.yaml; known: %s)" % (app, app, ", ".join(app_names(root)) or "-"))
    with open(path, encoding="utf-8") as fh:
        try:
            m = yaml.safe_load(fh)
        except yaml.MarkedYAMLError as e:
            at = e.problem_mark or e.context_mark
            raise SystemExit("%s:%d: cannot be read from here on (%s); mostly a bracket, a quotation mark or a comma is missing here or in the line above, or the indentation is off" % (
                os.path.basename(path), at.line + 1 if at else 1, e.problem or e.context))
    if not isinstance(m, dict):
        raise SystemExit("%s:1: has no entries like app: name" % os.path.basename(path))
    errs = [_said(m, e) for e in jsonschema.Draft202012Validator(_app_schema(root)).iter_errors(m)]
    if not errs and not external and m["app"] != app:
        errs.append("app is %r, the folder is %r" % (m["app"], app))
    both = set(m.get("requires", [])) & set(m.get("optional", []))
    if both:
        errs.append("both required and optional: %s" % ", ".join(sorted(both)))
    if errs:
        raise SystemExit("tgxs: %s:\n  %s" % (path, "\n  ".join(errs)))
    rows = m.get("design_rows") or (m.get("design") if m.get("design", {}).get("kind") != "regions" else None)
    if rows and "copyright" not in m:               # a design in rows has the line itself
        m["copyright"] = next((b["text"] for b in rows["bottom"] if b["name"] == "copyright" and "text" in b), None)
    if m.get("design", {}).get("kind") == "regions":
        place_regions(m["design"])
    if m.get("idle") and m.get("ui") != "lvgl":
        raise SystemExit("tgxs: %s: idle: works with ui: lvgl only" % path)
    m["_path"] = path
    m["_own_version"] = "version" in m
    m.setdefault("version", VERSION)            # an app of this repository goes with it
    return m


def app_sources(m):
    """(files, folders for headers) of the manifest's "sources": C and C++ outside main/"""
    base, files, dirs = os.path.dirname(m["_path"]), [], []
    for s in m.get("sources", []):
        p = os.path.normpath(os.path.join(base, s))
        fs = [p] if os.path.isfile(p) else sorted(f for e in ("*.c", "*.cpp") for f in glob.glob(os.path.join(p, e)))
        if not fs or not all(f.endswith((".c", ".cpp")) for f in fs):
            raise SystemExit("tgxs: %s: sources: %s has no C or C++ source" % (m["_path"], s))
        files += [f for f in fs if f not in files]
        d = os.path.dirname(fs[0])
        dirs += [d] if d not in dirs else []
    if m.get("fonts"):
        files += [os.path.join(fonts_dir(m), f["name"] + ".c") for f in own_fonts(m)]
    return files, dirs


# what draws one of LVGL's signs: an app that names one, or a widget of LVGL that does so by itself
SIGNS = re.compile("LV_SYMBOL_|lv_(?:keyboard|dropdown|checkbox|msgbox|menu|calendar|file_explorer|ime|textarea|list|win)_"
                   "|\\\\x[eE][fF]|\\\\[uU](?:0000)?[fF][0-8]|[\uf000-\uf8ff]")


def uses_signs(m):
    """whether the app draws signs, from its sources; signs: yes in the manifest says so where they do not show it"""
    if m.get("ui") != "lvgl":
        return False
    if "signs" in m:
        return m["signs"]
    _, dirs = app_sources(m)
    top = [os.path.join(os.path.dirname(m["_path"]), "main")] + dirs
    for f in sorted({f for d in top for e in ("c", "cpp", "h", "hpp") for f in glob.glob(os.path.join(d, "**", "*." + e), recursive=True)}):
        with open(f, encoding="utf-8", errors="replace") as fh:
            if SIGNS.search(fh.read()):
                return True
    return False


def stacks(root=ROOT):
    """boards/<platform>/app/stacks.yaml, each with the size its rule gives and the one in the source; ([task], [error])"""
    t = _yaml(os.path.join(root, "boards", PLATFORM, "app", "stacks.yaml"))
    r, errs = t["rule"], []
    for x in t["tasks"]:
        with open(os.path.join(root, x["where"]["file"]), encoding="utf-8") as f:
            m = re.search(x["where"]["find"], f.read())
        x["source"] = int(m.group(1)) if m else None
        if x["source"] != x["size"]:
            errs.append("stack %s: %s in %s, %d in stacks.yaml" % (x["id"], x["source"], x["where"]["file"], x["size"]))
        x["peak"] = max(x["used"].values()) if x["used"] else None
        if x["peak"]:
            need = max(x["peak"] * (1 + r["reserve"]), x["peak"] + r["least"])
            x["rule"] = int(-(-need // r["step"]) * r["step"])
            if x["size"] < x["rule"]:
                errs.append("stack %s: %d bytes, but %d were used on %s: the rule asks for %d" % (
                    x["id"], x["size"], x["peak"], max(x["used"], key=x["used"].get), x["rule"]))
    return t["tasks"], errs


def gen_needs(m, root=ROOT):
    """the settings an app asks for in its manifest (stack:), after those of every app"""
    L = ["# Target-XS - settings from the manifest of app %s (written by tools/tgxs.py, do not edit)" % m["app"], "# " + HEADER.replace("\n", "\n# ")]
    if m.get("stack"):
        std = next(x["size"] for x in stacks(root)[0] if x["id"] == ("main_lvgl" if m.get("ui") == "lvgl" else "main"))
        if m["stack"] < std:
            raise SystemExit("tgxs: %s: stack: %d is below the %d every app gets" % (m["_path"], m["stack"], std))
        L.append("CONFIG_ESP_MAIN_TASK_STACK_SIZE=%d" % m["stack"])
    return "\n".join(L) + "\n"


def fonts_dir(m):
    return os.path.normpath(os.path.join(os.path.dirname(m["_path"]), m["fonts"]))


def own_fonts(m):
    """the fonts an app brings itself (fonts: <folder>, made by tools/mkuifont.py --own): entries as in ui/fonts/metrics.json"""
    if not m.get("fonts"):
        return []
    d = fonts_dir(m)
    try:
        with open(os.path.join(d, "metrics.json"), encoding="utf-8") as fh:
            fs = json.load(fh)["fonts"]
    except (OSError, ValueError, KeyError):
        raise SystemExit("tgxs: %s: fonts: %s has no readable metrics.json - tools/mkuifont.py --own makes such a folder" % (m["_path"], m["fonts"]))
    for f in fs:
        if not f.get("family") or f["name"].startswith("tgxs_") or not os.path.isfile(os.path.join(d, f["name"] + ".c")):
            raise SystemExit("tgxs: %s: font %s: no %s.c, no family, or a name that belongs to ui/fonts" % (m["_path"], f.get("name"), f.get("name")))
    return fs


def app_info(app, root=ROOT):
    """what build.sh and factory.py need of an app: folder, name, version, how it draws"""
    m = load_app(app, root)
    d = os.path.dirname(m["_path"])
    if not m["_own_version"] and os.path.dirname(d) != os.path.join(root, "apps"):
        raise SystemExit("tgxs: %s: an app of its own states its version (version: P1V1R1)" % m["_path"])
    return {"dir": d, "app": m["app"], "version": m["version"], "ui": m.get("ui", "draw"), "name": m["name"],
            "home": root if os.path.dirname(d) == os.path.join(root, "apps") else d}


def match(m, d):
    """the static decision for one app on one board: fits, what is missing, which features are built in"""
    caps = capabilities(d)
    missing = [c for c in m.get("requires", []) if not caps[c]["has"]]
    built = {c: caps[c] for c in m.get("requires", []) + m.get("optional", []) if caps[c]["has"]}
    return {"app": m["app"], "board": d["id"], "fits": not missing, "missing": missing,
            "version": m.get("version", VERSION), "ui": m.get("ui", "draw"), "copyright": m.get("copyright"), "led_max": m.get("led", {}).get("max", 100), "idle": idle_macros(m), "features": built, "left_out": [c for c in m.get("optional", []) if not caps[c]["has"]]}


def skip_reason(r):
    return "requires %s, board has %s" % (", ".join(r["missing"]), "none" if len(r["missing"]) == 1 else "none of them")


def release(app, root=ROOT):
    """every board in turn: (board, match result); boards that fail their own check stop it"""
    m = load_app(app, root)
    raws = raw_all(root)
    out = []
    for i in sorted(raws):
        d = resolve(i, raws, root)
        errs = check_one(d, raws, root)
        if errs:
            raise SystemExit("tgxs: %s does not pass the check" % i)
        out.append(match(m, d))
    return out


def gen_app(r):
    L = ["// Target-XS - features app %s is built with on board %s (written by tools/tgxs.py, do not edit)" % (r["app"], r["board"]),
         "// " + HEADER.replace("\n", "\n// "),
         "// 1: built in (the board has it and the app asks for it); 0: not built in - no code, no screen line.",
         "#pragma once", ""]
    for c in CAP_NAMES:
        L.append("#define %-28s %d" % ("APP_FEAT_" + c.upper(), 1 if c in r["features"] else 0))
    L.append("#define %-28s %s" % ("APP_NAME", _c_str(r["app"])))
    L.append("#define %-28s %d" % ("APP_UI_LVGL", r["ui"] == "lvgl"))
    L.append("#define %-28s %s" % ("APP_VERSION", _c_str(r["version"])))
    if r["copyright"]:
        L.append("#define %-28s %s" % ("APP_COPYRIGHT", _c_str(r["copyright"])))
    L.append("#define %-28s %d" % ("APP_LED_MAX", r["led_max"]))
    L += r["idle"]
    L.append("// name and grade of each built-in feature, for the start report")
    L.append("#define %-28s %d" % ("APP_FEATS_N", len(r["features"])))
    L.append("#define %-28s {%s}" % ("APP_FEATS", ", ".join("{%s, %s}" % (_c_str(c), _c_str(f["grade"] or "?"))
                                                          for c, f in r["features"].items())))
    L.append("#define %-28s %s" % ("APP_LEFT_OUT", _c_str(", ".join(r["left_out"]) or "-")))
    L += r.get("_layout_macros", [])
    return "\n".join(L) + "\n"


# ---- the board's guard as data, for the devguard component ---------------------------------------------
SPI_HOSTS = {"hspi": "SPI2_HOST", "spi2": "SPI2_HOST", "vspi": "SPI3_HOST", "spi3": "SPI3_HOST"}


def guard_c(d):
    """C for one board: the array of its I2C identities and the dg_board_t initializer."""
    g = d["guard"]
    sym = "DG_IDS_" + re.sub(r"[^A-Za-z0-9]", "_", d["id"]).upper()
    ids = []
    for gi, x in enumerate(g.get("i2c_ids", [])):
        for a in x.get("addrs", [x.get("addr")]):
            ids.append("{0x%02X, %d, %d, %s, %d}" % (a, x.get("reg", -1), x.get("value", -1), _c_str(x["what"]), gi))
    arr = "static const dg_i2c_id_t %s[] = {%s};" % (sym, ", ".join(ids) if ids else "{0}")
    up, down = g.get("pulled_up", []), g.get("not_pulled_up", [])
    i2c = d.get("i2c") or {}
    f = ["/*id*/ %s" % _c_str(d["id"]), "/*name*/ %s" % _c_str(d["name"]), "/*status*/ %s" % _c_str(d["status"]),
         "/*target_s3*/ %s" % ("true" if d["chip"]["target"] == "esp32s3" else "false"),
         "/*min_flash_mb*/ %d" % g["min_flash_mb"], "/*min_psram_mb*/ %d" % g.get("min_psram_mb", 0),
         "/*up*/ {%s}" % ", ".join(str(p) for p in up), "/*n_up*/ %d" % len(up),
         "/*down*/ {%s}" % ", ".join(str(p) for p in down), "/*n_down*/ %d" % len(down),
         "/*i2c_sda*/ %d" % i2c.get("sda", -1), "/*i2c_scl*/ %d" % i2c.get("scl", -1), "/*i2c_hz*/ %d" % i2c.get("hz", 100000),
         "/*ids*/ %s" % sym, "/*n_ids*/ %d" % len(ids), "/*n_groups*/ %d" % len(g.get("i2c_ids", []))]
    pid = g.get("panel_id")
    spi = d["display"].get("spi") or {}
    if pid and spi:
        alts = [a for a in pid.get("also", []) if len(a) == len(pid["expect"])][:2]
        f += ["/*panel*/ true", "/*spi_host*/ %s" % SPI_HOSTS[spi["host"]], "/*mosi*/ %d" % spi["mosi"],
              "/*miso*/ %d" % spi["miso"], "/*sclk*/ %d" % spi["sclk"], "/*cs*/ %d" % spi["cs"], "/*dc*/ %d" % spi["dc"],
              "/*cmd*/ 0x%02X" % pid["cmd"], "/*expect*/ {%s}" % ", ".join("0x%02X" % b for b in pid["expect"]),
              "/*alt*/ {%s}" % ", ".join("{" + ", ".join("0x%02X" % b for b in a) + "}" for a in alts),
              "/*n*/ %d" % len(pid["expect"]), "/*n_alt*/ %d" % len(alts), "/*what*/ %s" % _c_str(pid["what"])]
    else:
        f += ["/*panel*/ false", "0", "0", "0", "0", "0", "0", "0", "{0}", "{{0}}", "0", "0", "\"\""]
    rtc = [x for x in d.get("sensors", []) if x["kind"] == "pcf85063"]
    f.append("/*rtc_pcf85063*/ 0x%02X" % (rtc[0]["addr"] if rtc else 0))
    return arr, "{" + ", ".join(f) + "}"


def _guard_header(title, body):
    return "\n".join(["// Target-XS - %s (written by tools/tgxs.py, do not edit)" % title,
                      "// Version: %s | Magic: %s | ID: P=TGXS O=SECON-TC U=<login at runtime>" % (VERSION, MAGIC),
                      "// (C) 2026 Thomas Walloschke, secon trust consult",
                      "#pragma once", "#include <stdbool.h>", "#include \"devguard.h\"",
                      "#include \"driver/spi_master.h\"", ""] + body + [""])


def gen_guard(d):
    arr, init = guard_c(d)
    return _guard_header("the guard of board %s" % d["id"], [arr, "static const dg_board_t DEV_BOARD = %s;" % init])


def markers_c(ds, target, root=ROOT):
    """C: where the analyzer looks for a fingerprint: the buses of the known boards, then those of planned ones"""
    L, inits, never = ["#include \"fingerprint.h\""], [], 0
    rows = [(d["id"], d["i2c"], d.get("markers") or {}, None) for d in ds if "i2c" in d]
    rows += [(b["id"], b["markers"]["i2c"], b["markers"], b["markers"]["first"]) for b in planned(root) if (b.get("markers") or {}).get("target") == target]
    for i, bus, m, first in rows:
        sym = "FP_READS_" + re.sub(r"[^A-Za-z0-9]", "_", i).upper()
        rs = m.get("reads", [])
        L.append("static const fp_read_t %s[] = {%s};" % (sym, ", ".join("{0x%02X, 0x%04X, %d, %d, %s}" % (
            r["addr"], r["reg"], r.get("reg_bytes", 1), r["bytes"], _c_str(r["what"])) for r in rs) or "{0}"))
        mask = sum(1 << a for a in m.get("never_ask", []))
        inits.append("    {%s, %s, %d, %d, {0x%016XULL, 0x%016XULL}, %s, %d, %s}," % (
            _c_str(i), "true" if first else "false", bus["sda"], bus["scl"], mask & (1 << 64) - 1, mask >> 64, sym, len(rs),
            "{0x%02X, 0x%04X, 1, 1, %s}, 0x%02X" % (first["addr"], first["reg"], _c_str(first["what"]), first["value"]) if first else "{0}, 0"))
    slow = 0
    for d in ds:
        for pin in d.get("safety", {}).get("never_drive", []):
            never |= 1 << pin
        slow |= 1 << d["sound"]["dac_gpio"] if d["sound"]["kind"] == "dac" else 0
    return L + ["static const fp_bus_t FP_BUSES[] = {"] + (inits or ["    {0},"]) + ["};", "#define FP_BUSES_N %d" % len(inits),
                "#define FP_NEVER_PULL 0x%016XULL     // the pins no board of ours may ever drive: not pulled up either" % never,
                "#define FP_SLOW 0x%016XULL           // analog pins: more time to settle" % slow]


def gen_boards(target, out, root=ROOT):
    """devboards.h: the guards of every board for one target, for the analyzer."""
    raws = raw_all(root)
    arrs, inits, ds = [], [], []
    for i in sorted(raws):
        d = resolve(i, raws, root)
        if d["chip"]["target"] != target:
            continue
        if check_one(d, raws, root):
            raise SystemExit("tgxs: %s does not pass the check" % i)
        a, init = guard_c(d)
        ds.append(d)
        arrs.append(a)
        inits.append("    " + init)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "devboards.h")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_guard_header("the guards of all %s boards in the database" % target,
                               arrs + ["static const dg_board_t DG_BOARDS[] = {", ",\n".join(inits), "};",
                                       "#define DG_BOARDS_N %d" % len(inits)] + options_c(ds, False, root) + markers_c(ds, target, root)))
    # the same without the parts a user can add, for the probe, which does not look for them
    with open(os.path.join(out, "probeboards.h"), "w", encoding="utf-8") as fh:
        fh.write(_guard_header("the guards of all %s boards in the database, for the probe" % target,
                               arrs + ["static const dg_board_t DG_BOARDS[] = {", ",\n".join(inits), "};",
                                       "#define DG_BOARDS_N %d" % len(inits)] + markers_c(ds, target, root)))
    return path, len(inits)


class NoFit(SystemExit):
    """the app does not fit the board: not an error of the files, a board to skip"""


def _public(x):
    return {k: _public(v) if isinstance(v, dict) else v for k, v in x.items() if not k.startswith("_")}


class _put:
    """a file that is written only when its content changes, so a build does not start over for nothing"""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.f = io.StringIO()
        return self.f

    def __exit__(self, kind, *_):
        s = self.f.getvalue()
        if kind is None:
            try:
                with open(self.path, encoding="utf-8") as f:
                    if f.read() == s:
                        return
            except OSError:
                pass
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(s)


def _picture(m, name, what):
    """a picture the app brings: its path, in the folder of the app and nowhere else"""
    top = os.path.realpath(os.path.dirname(m["_path"]))
    p = os.path.realpath(os.path.join(top, name))
    if not p.startswith(top + os.sep) or not os.path.isfile(p):
        raise SystemExit("resolve: the %s %s is not in the folder of the app" % (what, name))
    return p


def back_header(m, back, W, H, head):
    """devback.h; to cut, scale and shade a picture takes seconds, so the last ones are kept in _local/pictures"""
    import hashlib
    import png
    p = _picture(m, back["file"], "background")
    with open(p, "rb") as f:
        raw = f.read()
    with open(png.__file__, "rb") as f:
        raw += f.read()
    key = hashlib.sha256(raw + json.dumps([W, H, back["focus"], back["texts"]]).encode()).hexdigest()[:24]
    kept = os.path.join(ROOT, "_local", "pictures", key + ".txt")
    try:
        with open(kept, encoding="utf-8") as f:
            return head + f.read()
    except OSError:
        pass
    try:
        w, h, px = png.read(p, png.LARGEST_BACK)
    except (ValueError, IndexError) as e:
        raise SystemExit("resolve: the background %s %s" % (back["file"], e))
    rgb = png.cover(w, h, px, W, H, back["focus"])
    if back["texts"]:
        png.shade(rgb, W, H, back["texts"])
    s = png.back_header(png.rgb565(rgb, W, H), W, H, "")
    os.makedirs(os.path.dirname(kept), exist_ok=True)
    with open("%s.%d" % (kept, os.getpid()), "w", encoding="utf-8") as f:
        f.write(s)
    os.replace("%s.%d" % (kept, os.getpid()), kept)
    old = sorted(glob.glob(os.path.join(os.path.dirname(kept), "*.txt")), key=os.path.getmtime)[:-40]
    for x in old:
        try:
            os.remove(x)
        except OSError:                                 # another build has just done it
            pass
    return head + s


def logo_header(m, logo, head):
    import png
    p = _picture(m, logo["file"], "logo")
    try:
        return png.header(p, logo["h"], head)
    except (ValueError, IndexError) as e:
        raise SystemExit("resolve: the logo %s %s" % (logo["file"], e))


def gen(dev_id, out, root=ROOT, app=None):
    raws = raw_all(root)
    d = resolve(dev_id, raws, root)
    errs = check_one(d, raws, root)
    if errs:
        raise SystemExit("tgxs: %s does not pass the check:\n  " % dev_id + "\n  ".join(errs))
    r = None
    if app:
        m = load_app(app, root)
        r = match(m, d)
        if not r["fits"]:
            raise NoFit("tgxs: %s skipped for %s: %s" % (r["app"], dev_id, skip_reason(r)))
        if m.get("design"):
            import resolve as _res                       # the resolver: design -> this board's layout
            lr = _res.resolve(m, d, set(r["features"]), root)
            if not lr["fits"]:
                raise NoFit("tgxs: %s skipped for %s: %s" % (r["app"], dev_id, "; ".join(lr["reasons"])))
            r["_layout_macros"] = _res.c_macros(lr)
            import cleaner                               # what the code uses and the design has not: empty, so that it builds
            r["_layout_macros"] += cleaner.heal(m)
            r["_layout"] = lr
    os.makedirs(out, exist_ok=True)
    with _put(os.path.join(out, "devcfg.h")) as f:
        f.write(gen_header(d, root))
    with _put(os.path.join(out, "devguard_board.h")) as f:
        f.write(gen_guard(d))
    with _put(os.path.join(out, "sdkconfig.tgxs")) as f:
        f.write(gen_sdkconfig(d))
    with _put(os.path.join(out, "devoptions.h")) as f:
        f.write("\n".join(["// Target-XS - the parts a user can add to board %s (written by tools/tgxs.py, do not edit)" % d["id"],
                           "// " + HEADER.replace("\n", "\n// "), "#pragma once"] + options_c([d], True, root)) + "\n")
    if app:
        files, dirs = app_sources(m)
        with _put(os.path.join(out, "app.cmake")) as f:
            f.write("# Target-XS - sources of app %s outside its main/ (written by tools/tgxs.py, do not edit)\n" % m["app"])
            for n, xs in (("TGXS_APP_SOURCES", files), ("TGXS_APP_INCLUDES", dirs)):
                f.write("set(%s%s)\n" % (n, "".join(' "%s"' % x.replace("\\", "/") for x in xs)))
            f.write("set(TGXS_APP_SIGNS %d)\n" % uses_signs(m))
        with _put(os.path.join(out, "sdkconfig.needs")) as f:
            f.write(gen_needs(m, root))
        with _put(os.path.join(out, "app_fonts.h")) as f:
            f.write("// Target-XS - the fonts app %s brings itself (written by tools/tgxs.py, do not edit)\n// %s\n#pragma once\n" % (m["app"], HEADER.replace("\n", "\n// ")))
            f.write("".join("LV_FONT_DECLARE(%s)\n" % x["name"] for x in own_fonts(m)))
        logo = r.get("_layout", {}).get("layout", {}).get("logo")
        with _put(os.path.join(out, "devlogo.h")) as f:
            head = "// Target-XS - the logo of app %s, for board %s (written by tools/tgxs.py, do not edit)\n// %s\n#pragma once" % (m["app"], d["id"], HEADER.replace("\n", "\n// "))
            f.write(logo_header(m, logo, head) if logo else head + "\n")
        back = r.get("_layout", {}).get("layout", {}).get("back")
        with _put(os.path.join(out, "devback.h")) as f:
            head = "// Target-XS - the picture behind the page of app %s, for board %s (written by tools/tgxs.py, do not edit)\n// %s\n#pragma once" % (m["app"], d["id"], HEADER.replace("\n", "\n// "))
            f.write(back_header(m, back, d["display"]["width"], d["display"]["height"], head) if back else head + "\n")
    if r:
        with _put(os.path.join(out, "devapp.h")) as f:
            f.write(gen_app(r))
    j = {k: v for k, v in d.items() if not k.startswith("_")}
    j["_capabilities"] = capabilities(d)
    if r:
        j["_app"] = {"name": r["app"], "features": {c: f["grade"] for c, f in r["features"].items()}, "left_out": r["left_out"]}
        if r.get("_layout"):
            j["_app"]["layout"] = _public(r["_layout"])
    with _put(os.path.join(out, "devcfg.json")) as f:
        json.dump(j, f, indent=2)
    return d


# ---- documentation -------------------------------------------------------------------------------
def _yn(x):
    return "yes" if x else "-"


def docs(root=ROOT):
    raws = raw_all(root)
    rows = []
    for i in sorted(raws):
        d = resolve(i, raws, root)
        c, disp, t = d["chip"], d["display"], d["touch"]
        sensors = ", ".join(s["kind"].upper() for s in d.get("sensors", [])) or "-"
        bl = "PWM" if d["backlight"]["kind"] == "gpio_pwm" else "on/off"
        rows.append("| `%s` | %s | %s | %s %d/%d MB | %s %dx%d %s | %s %s | %s | %s | %s | %s | %s |" % (
            d["id"], d["name"], d["status"], c["target"], c["flash_mb"], c["psram_mb"], disp["driver"].upper(),
            disp["width"], disp["height"], disp["bus"].upper(), t["controller"].upper(), t["bus"].replace("_", " "),
            bl, d["sound"]["kind"].replace("_", " "), _yn(d["led"]["kind"] != "none"), sensors,
            d.get("apps", {}).get("mcs4", {}).get("layout", "-")))
    caprows = []
    for i in sorted(raws):
        cp = capabilities(resolve(i, raws, root))
        caprows.append("| `%s` | " % i + " | ".join(
            ("yes (%s)" % cp[c]["grade"] if cp[c]["grade"] else "yes") if cp[c]["has"] else
            ("?" if c == "storage" and cp[c]["what"] == "not known yet" else "-") for c in CAP_NAMES) + " |")
    approws = []
    for a in app_names(root):
        m = load_app(a, root)
        approws += ["", "### %s" % a, "",
                    "Requires: %s. Optional: %s." % (", ".join(m.get("requires", [])) or "-", ", ".join(m.get("optional", [])) or "-"), "",
                    "| board | built | built in | left out |", "|---|---|---|---|"]
        for r in release(a, root):
            if r["fits"]:
                approws.append("| `%s` | yes | %s | %s |" % (r["board"], ", ".join(r["features"]), ", ".join(r["left_out"]) or "-"))
            else:
                approws.append("| `%s` | **skipped**: %s | - | - |" % (r["board"], skip_reason(r)))
    md = ["# Boards in Target-XS", "",
          "<!-- " + HEADER.replace("\n", " | ") + " -->", "",
          "Generated by `tools/tgxs.py docs` from `boards/esp32/devices/*.yaml`. Each value in a device file carries its",
          "grade: *vendor* (vendor documentation), *measured* (seen on our board), *derived* (worked out, not yet",
          "confirmed). Status *tested* means a board of ours ran it.", "",
          "| id | board | status | chip flash/PSRAM | display | touch | backlight | sound | LED | sensors | MCS4 layout |",
          "|---|---|---|---|---|---|---|---|---|---|---|"] + rows + ["",
          "## Capabilities", "",
          "The catalog boards and apps share (`catalog/capabilities.yaml`); the grade in brackets, `?` not known yet.", "",
          "| id | " + " | ".join(CAP_NAMES) + " |", "|---|" + "---|" * len(CAP_NAMES)] + caprows + ["",
          "## Apps", "",
          "What each app needs is in `apps/<app>/requires.yaml`. A board that lacks a requirement is skipped at",
          "build time, with the reason, and has no image in the release; an optional capability the board lacks is",
          "not built in."] + approws + ["",
          WITHOUT_GUARANTEE, "",
          "Trademarks: Waveshare, Freenove and Espressif are trademarks of their owners; not affiliated.", ""]
    path = os.path.join(root, "docs", "BOARDS.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    return path


def _plug(c, fams):
    s = fams[c["family"]]["name"]
    if c.get("pins"):
        s += ": " + ", ".join(c["pins"])
    return s


def hardware(root=ROOT):
    """docs/HARDWARE.md: the directory - what fits where"""
    raws = raw_all(root)
    ds = [resolve(i, raws, root) for i in sorted(raws)]
    con = connectors(root)
    fams = {f["id"]: f for f in con["families"]}
    opts, plan = options(root), planned(root)

    def pitch(d, name):
        c = [x for x in d.get("connectors", []) if x["name"] == name]
        return "%.2f mm" % fams[c[0]["family"]]["pitch_mm"] if c and "pitch_mm" in fams[c[0]["family"]] else "-"
    md = ["# Hardware directory", "", "<!-- " + HEADER.replace("\n", " | ") + " -->", "",
          "What plugs in where, what can be added, and which boards come next. Generated by `tools/tgxs.py docs`; the",
          "facts are in the files named with each table. Boards and their capabilities: [BOARDS.md](BOARDS.md).", "",
          "**Before connecting a battery:**", ""] + ["- " + r for r in con["rules"]] + ["",
          "## At a glance", "",
          "| board | battery plug | battery voltage readable | clock and its cell | I2C for added parts |", "|---|---|---|---|---|"]
    for d in ds:
        clock = "none" if not capabilities(d)["rtc"]["has"] else \
            {"header": "yes; plug for a rechargeable cell, %s" % pitch(d, "RTC cell"), "holder": "yes; holder"}.get(d.get("rtc_battery", {}).get("kind"), "yes")
        md.append("| `%s` %s | %s | %s | %s | %s |" % (d["id"], d["name"], pitch(d, "battery"),
                  "yes, GPIO%d" % d["battery"]["pin"] if d["battery"]["kind"] == "adc" else "no", clock,
                  {"yes": "yes", "no": "no", "unknown": "not known yet"}[(d.get("i2c_port") or {"reach": "unknown"})["reach"]]))
    md += ["", "## Added parts (options)", "",
           "A part you add to a board, one file each in `catalog/options/`. The analyzer looks for it, only at addresses the",
           "board leaves free and only by reading its identity; `factory options` does the same with the app that is on the",
           "board. The result is kept on the board; apps read that and never search the bus.", ""]
    for o in opts:
        md += ["### %s" % o["name"], "",
               "Status: **%s**%s. Product: %s. Plugs: %s." % (o["status"], " (only against a stand-in so far)" if o["status"] == "untested" else "",
               ", ".join("[%s](%s)" % (p["name"], p["url"]) for p in o["products"]),
               "; ".join("%d x %s, %d pins (%s)" % (c.get("count", 1), fams[c["family"]]["name"], c["pins"], c["what"]) for c in o["connectors"])), ""]
        if o["powered_by"] == "battery":
            md += ["It gets its supply from the battery: without one it does not answer, so \"no answer\" does not mean \"not there\".", ""]
        md += ["| board | fits? |", "|---|---|"] + ["| `%s` | %s |" % (d["id"], option_words(o, d)) for d in ds] + [""]
    md += ["## Plugs, board by board", "", "From `connectors:` in `boards/esp32/devices/*.yaml`. Pin order as in the vendor's schematic.", ""]
    for d in ds:
        md += ["### `%s` %s" % (d["id"], d["name"]), "", "| plug | type and pins | note |", "|---|---|---|"]
        md += ["| %s | %s | %s |" % (c["name"], _plug(c, fams), c.get("note", "")) for c in d.get("connectors", [])]
        port = d.get("i2c_port") or {}
        if port.get("taken"):
            md += ["", "I2C addresses in use: %s." % ", ".join("0x%02X-0x%02X" % tuple(x) if isinstance(x, list) else "0x%02X" % x for x in port["taken"])]
        md += ["", "%s" % port["note"][0].upper() + port["note"][1:] + "."] if port.get("note") else []
        for k in ("battery", "rtc_battery"):
            if d.get(k, {}).get("note"):
                md += ["", "%s: %s" % ("Battery" if k == "battery" else "Clock cell", d[k]["note"].strip().rstrip(".") + ".")]
        if d.get("battery_switch"):
            md += ["", "Battery switch: %s" % d["battery_switch"].strip()]
        md += [""]
    md += ["## Plug families", "", "From `catalog/connectors.yaml`. Measure the pitch: middle of one pin to the middle of the next.", "",
           "| pitch | name | also sold as | used for | note |", "|---|---|---|---|---|"]
    for f in con["families"]:
        md.append("| %s | %s | %s | %s | %s |" % ("%.2f mm" % f["pitch_mm"] if "pitch_mm" in f else "-", f["name"], ", ".join(f.get("also_called", [])) or "-", f["used_for"], f.get("note", "")))
    md += ["", "## Planned boards", "", "From `boards/esp32/planned/`: notes with sources. Nothing is built for them and the analyzer does not know them.", ""]
    for b in plan:
        md += ["### %s" % b["name"], "", "State: **%s**. Chip: %s. Display: %s. Touch: %s. Battery: %s." % (b["state"], b["chip"], b["display"], b["touch"], b["battery"]), "",
               "| plug | type and pins | note |", "|---|---|---|"]
        md += ["| %s | %s | %s |" % (c["name"], _plug(c, fams), c.get("note", "")) for c in b["connectors"]]
        if b.get("same_as"):
            md += ["", b["same_as"].strip()]
        md += ["", "Added parts: %s." % b["options"]] if b.get("options") else []
        for k, t in (("recognition", "How it will be recognized"), ("needs", "What it needs first"), ("first_steps", "First steps with the real board")):
            if b.get(k):
                md += ["", "%s:" % t, ""] + ["- " + x for x in b[k]]
        md += ["", "Sources: " + ", ".join("[%s](%s)" % (s["what"], s["url"]) for s in b["sources"]) + ".", ""]
    md += ["## Adding something", "",
           "- **A board you have:** copy the closest file in `boards/esp32/devices/`, grade every value, `tgxs.py check`, `tgxs.py docs`.",
           "- **A board you only read about:** a note in `boards/esp32/planned/`, with sources.",
           "- **A part for any board:** a file in `catalog/options/`. `tgxs.py options` then says which boards it fits.",
           "- **A plug nobody listed:** a family in `catalog/connectors.yaml`.", "",
           WITHOUT_GUARANTEE, "",
           "Trademarks: Waveshare, Freenove, Espressif, M5Stack, Adafruit, STEMMA, SparkFun, Qwiic, JST, Molex, PicoBlade, Seeed,",
           "Grove, Maxim Integrated and Analog Devices are names or trademarks of their owners; not affiliated.", ""]
    path = os.path.join(root, "docs", "HARDWARE.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    return path


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[1]
    if cmd == "check":
        rep = check()
        bad = 0
        for i, errs in rep.items():
            print("%-10s %s" % (i, "ok" if not errs else "FAIL"))
            for e in errs:
                print("    " + e)
            bad += bool(errs)
        for e in stacks()[1]:
            print("stacks     FAIL\n    " + e)
            bad += 1
        wrong = readmes()
        print("%-10s %s" % ("readmes", "ok, %d folders" % len(READMES) if not wrong else "FAIL"))
        for e in wrong:
            print("    " + e)
            bad += 1
        import cleaner                  # the apps that come with Target-XS: code and requires.yaml go together
        for a in sorted(os.listdir(os.path.join(ROOT, "apps"))):
            if os.path.isfile(os.path.join(ROOT, "apps", a, "requires.yaml")):
                wrong = [f["en"] for f in cleaner.look(load_app(a))]
                print("%-10s %s" % (a, "ok, code and requires.yaml go together" if not wrong else "FAIL"))
                for e in wrong:
                    print("    " + e)
                    bad += 1
        if not bad:                     # nobody is taken for somebody else: every board and variant against every other
            import variants
            raws = raw_all()
            vs = variants.released()
            wrong = variants.confusions([resolve(i, raws) for i in sorted(raws)], vs)
            print("%-10s %s" % ("variants", "ok, %d released" % len(vs) if not wrong else "FAIL"))
            for e in wrong:
                print("    " + e)
            bad += len(wrong)
        print("tgxs: %d boards, %s" % (len(rep), "all pass" if not bad else "%d FAIL" % bad))
        return 1 if bad else 0
    if cmd == "list":
        raws = raw_all()
        for i in sorted(raws):
            if "--ids" in argv:
                print(i)
                continue
            d = resolve(i, raws)
            print("%-10s %-9s %-8s %s" % (i, d["status"], d["chip"]["target"], d["name"]))
        return 0
    if cmd == "show" and len(argv) == 3:
        d = resolve(argv[2])
        d.pop("_file", None)
        print(json.dumps(d, indent=2))
        return 0
    if cmd == "gen" and len(argv) in (4, 6) and (len(argv) == 4 or argv[4] in ("--app", "--manifest")):
        app = argv[5] if len(argv) == 6 else None
        try:
            d = gen(argv[2], argv[3], app=app)
        except NoFit as e:
            print(e, file=sys.stderr)
            return 3
        print("tgxs: %s generated into %s (target %s%s)" % (d["id"], argv[3], d["chip"]["target"], ", app " + load_app(app)["app"] if app else ""))
        return 0
    if cmd == "caps" and len(argv) == 3:
        for c, f in capabilities(resolve(argv[2])).items():
            print("%-14s %-4s %-9s %s" % (c, "yes" if f["has"] else "-", f["grade"] or "", f["what"]))
        return 0
    if cmd == "match" and len(argv) == 4:
        r = match(load_app(argv[2]), resolve(argv[3]))
        if not r["fits"]:
            print("%s on %s: skipped: %s" % (r["app"], argv[3], skip_reason(r)))
            return 3
        print("%s on %s: fits; built in: %s; left out: %s" % (r["app"], argv[3],
              ", ".join("%s (%s)" % (c, f["grade"]) for c, f in r["features"].items()), ", ".join(r["left_out"]) or "-"))
        return 0
    if cmd == "app" and len(argv) == 3:
        i = app_info(argv[2])
        print("\n".join(i[k] for k in ("dir", "home", "app", "version", "ui")))
        return 0
    if cmd == "release" and len(argv) == 3:
        for r in release(argv[2]):
            if r["fits"]:
                print(r["board"])
            else:
                print("tgxs: %s skipped for %s: %s" % (r["app"], r["board"], skip_reason(r)), file=sys.stderr)
        return 0
    if cmd == "target" and len(argv) == 3:
        print(resolve(argv[2])["chip"]["target"])
        return 0
    if cmd == "boards" and len(argv) == 4:
        path, n = gen_boards(argv[2], argv[3])
        print("tgxs: %d %s boards written to %s" % (n, argv[2], path))
        return 0
    if cmd == "options" and len(argv) in (2, 3):
        raws = raw_all()
        for o in options():
            print("%s (%s)" % (o["name"], o["status"]))
            for i in sorted(raws) if len(argv) == 2 else [argv[2]]:
                print("  %-10s %s" % (i, option_words(o, resolve(i, raws))))
        return 0
    if cmd == "docs":
        print("tgxs: written %s and %s" % (docs(), hardware()))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
