#!/usr/bin/env python3
# Target-XS - what an app takes on a board: flash, fixed memory and stacks, by who takes it
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/sizes.py <build folder> <generated folder> <sdkconfig> <app> <board> <version> <report without ending>

Called by build.sh after each build, with the Python of ESP-IDF (it needs its esp_idf_size). Reads the linker's map and
writes <report>.size.md for people and <report>.size.json for programs; prints one line. "Fixed memory" is what the image
itself occupies in RAM; LVGL's objects, picture buffers and the stacks come from the free memory at run time - the log
says how much of that was left at the least ("free memory: ..., at least ...")."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MAGIC = "TGXS-P1V1R19-20261230"
OURS = ("board", "lvgl_port", "timekeep", "battery", "options", "devguard")
# in this order in the report
GROUPS = {"app": "the app itself", "fonts": "fonts", "lvgl": "LVGL", "target_xs": "Target-XS (board, clock, options)",
          "texts": "texts of all parts (the linker keeps equal ones once)", "libc": "C and C++ library", "idf": "ESP-IDF",
          "gaps": "gaps between the parts, headers"}


def group(name, own):
    """which group a file of the map belongs to: 'esp-idf/<component>/lib<component>.a:<file>.obj', or a library's path"""
    lib, _, obj = name.rpartition(":")
    base = re.sub(r"\.(c|cpp|S)?\.?obj?$|\.o$", "", obj)
    comp = os.path.basename(lib)[3:].rsplit(".", 1)[0] if lib else ""
    if base.startswith(("tgxs_text_", "tgxs_num_", "tgxs_sym_", "lv_font_montserrat_", "lv_font_unscii")) or base in own:
        return "fonts"
    if base == "esp_app_desc":
        return "texts"
    if comp == "main":
        return "app"
    if comp in OURS:
        return "target_xs"
    if "lvgl" in comp:
        return "lvgl"
    if comp in ("c", "m", "gcc", "stdc++", "c_nano", "nosys", "newlib", "cxx", "gcov"):
        return "libc"
    return "idf"


def measure(files, own):
    """(per group: flash, fixed, code in RAM), and the fonts one by one, from esp_idf_size's list of files"""
    g = {k: {"flash": 0, "ram": 0, "iram": 0} for k in GROUPS}
    fonts = {}
    for name, x in files.items():
        k = group(name, own)
        for mem, t in x["memory_types"].items():
            for sec, s in t["sections"].items():
                n = s["size"]
                if mem.startswith("Flash"):
                    g[k]["flash"] += n
                    if k == "fonts" and n:
                        f = x["abbrev_name"].split(".")[0]
                        fonts[f] = fonts.get(f, 0) + n
                elif mem in ("DIRAM", "DRAM", "IRAM"):
                    if sec.endswith(".bss") or sec.endswith(".noinit"):
                        g[k]["ram"] += n
                    elif sec.endswith(".data"):         # its first values are in the flash as well
                        g[k]["ram"] += n
                        g[k]["flash"] += n
                    else:
                        g[k]["iram"] += n
                        g[k]["flash"] += n
    return g, fonts


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def stacks(gen, cfg):
    """the stacks this image gives its tasks: what is set, in bytes"""
    out = {"main": int(re.search(r"^CONFIG_ESP_MAIN_TASK_STACK_SIZE=(\d+)", cfg, re.M).group(1)),
           "clock": int(re.search(r"#define TASK_STACK (\d+)", _read(os.path.join(ROOT, "boards", "esp32", "timekeep", "timekeep.c"))).group(1))}
    if re.search(r"#define APP_FEAT_SOUND\s+1", _read(os.path.join(gen, "devapp.h"))):
        out["sound"] = int(re.search(r"#define SOUND_STACK (\d+)", _read(os.path.join(ROOT, "boards", "esp32", "board", "sound.c"))).group(1))
    return out


def room(build):
    """the size of the app partition, from the built table"""
    raw = open(os.path.join(build, "partition_table", "partition-table.bin"), "rb").read()
    for i in range(0, len(raw) - 31, 32):
        if raw[i:i + 3] == b"\xaa\x50\x00":
            return int.from_bytes(raw[i + 8:i + 12], "little")
    return 0


def report(r):
    kb = lambda n: "%.1f" % (n / 1024)                                     # noqa: E731
    L = ["# %s %s on %s: what it takes" % (r["app"], r["version"], r["board"]), "",
         "<!-- Magic: %s | made by tools/sizes.py with the build -->" % MAGIC, "",
         "**Flash:** %s KB of %d KB for the app (%.0f %%). **Fixed memory:** %s KB data, %s KB code kept in RAM." % (
             kb(r["image"]), r["room"] // 1024, 100 * r["image"] / r["room"], kb(r["ram"]), kb(r["iram"])), "",
         "| Part | Flash KB | Fixed data KB | Code in RAM KB |", "|---|---:|---:|---:|"]
    L += ["| %s | %s | %s | %s |" % (GROUPS[k], kb(x["flash"]), kb(x["ram"]), kb(x["iram"])) for k, x in r["parts"].items() if any(x.values())]
    if r["fonts"]:
        L += ["", "**Fonts:** " + ", ".join("%s %s KB" % (f, kb(n)) for f, n in sorted(r["fonts"].items(), key=lambda z: -z[1])) +
              ("" if r["signs"] else ". LVGL's signs are left out: the app draws none.")]
    L += ["", "**Stacks**, from the free memory at run time: " + ", ".join("%s %d bytes" % z for z in r["stacks"].items()) +
          ". Their sizes come from measurement: `boards/esp32/app/stacks.yaml`.", "", "(C) 2026 Thomas Walloschke, secon trust consult", ""]
    return "\n".join(L)


def files_json(python, mapfile):
    """What esp_idf_size says of each file of a map, as subprocess gives it. ESP-IDF's own list of versions decides whether
    that is esp_idf_size 1 or 2; 1 knows the format json2 only with --ng, 2 has it always. The answer is the same."""
    for more in ([], ["--ng"]):
        r = subprocess.run([python, "-m", "esp_idf_size", *more, "--files", "--format", "json2", mapfile], capture_output=True, text=True)
        if not r.returncode or "invalid choice: 'json2'" not in r.stderr:
            break
    return r


def main(argv):
    if len(argv) != 8:
        print(__doc__)
        return 2
    build, gen, cfg, app, board, version, out = argv[1:]
    m = os.path.join(build, app + ".map")
    r = files_json(sys.executable, m)
    if r.returncode:
        print("sizes: esp_idf_size failed: %s" % (r.stderr.strip().splitlines() or ["?"])[-1], file=sys.stderr)
        return 1
    own = set(re.findall(r"LV_FONT_DECLARE\((\w+)\)", _read(os.path.join(gen, "app_fonts.h"))))
    g, fonts = measure(json.loads(r.stdout), own)
    image = os.path.getsize(os.path.join(build, app + ".bin"))
    g["gaps"]["flash"] = image - sum(x["flash"] for x in g.values())         # what the list of files does not account for
    rep = {"app": app, "version": version, "board": board, "magic": MAGIC, "image": image,
           "room": room(build), "ram": sum(x["ram"] for x in g.values()), "iram": sum(x["iram"] for x in g.values()), "parts": g,
           "fonts": fonts, "signs": "TGXS_APP_SIGNS 1" in _read(os.path.join(gen, "app.cmake")), "stacks": stacks(gen, _read(cfg))}
    with open(out + ".size.json", "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(out + ".size.md", "w", encoding="utf-8") as f:
        f.write(report(rep))
    top = sorted(((x["flash"], k) for k, x in g.items()), reverse=True)[:3]
    print("%s: takes %d of %d KB flash (%s), %d KB fixed memory, main stack %d bytes - %s.size.md" % (
        board, rep["image"] // 1024, rep["room"] // 1024, ", ".join("%s %d" % (k, n // 1024) for n, k in top), rep["ram"] // 1024,
        rep["stacks"]["main"], os.path.basename(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
