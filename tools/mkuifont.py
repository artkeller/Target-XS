#!/usr/bin/env python3
# Target-XS - makes the fonts of LVGL apps (ui/fonts/) from Montserrat Medium; needed only to change them
# Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/mkuifont.py <Montserrat-Medium.ttf>      (needs node: npx lv_font_conv, pinned below)

Two sets, one typeface: tgxs_text_<px> (Latin-1, so also umlauts, and a few signs) and tgxs_num_<px> (digits and
the signs of times, dates and measured values, for large numbers). All digits get the same width: a running time
does not jump. ui/fonts/metrics.json holds what the resolver needs: widths, line height, height of a capital.
The font files are derived from Montserrat and stay under the SIL Open Font License 1.1 (ui/fonts/OFL.txt)."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "ui", "fonts")
CONV = "lv_font_conv@1.5.3"
TEXT = [9, 10, 12, 14, 16, 18, 20, 24, 28, 32, 40, 48]
NUM = [56, 64, 72, 80, 96, 112, 128, 144, 160]
TEXT_CP = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [0x2013, 0x2022, 0x2026, 0x20AC]
NUM_CP = sorted(ord(c) for c in " %+,-./0123456789:\u00b0")
DSC = re.compile(r"\{\.bitmap_index = (\d+), \.adv_w = (\d+), \.box_w = (\d+), \.box_h = (\d+), \.ofs_x = (-?\d+), \.ofs_y = (-?\d+)\}")


def make(ttf, name, size, cps):
    path = os.path.join(OUT, name + ".c")
    subprocess.check_call(["npx", "--yes", CONV, "--bpp", "4", "--size", str(size), "--no-compress", "--no-kerning", "--format", "lvgl",
                           "--lv-include", "lvgl.h", "--lv-font-name", name, "--font", ttf, "-r", ",".join("0x%X" % c for c in cps), "-o", path])
    s = open(path, encoding="utf-8").read()
    g = [list(map(int, m)) for m in DSC.findall(s)][1:]             # the first one is reserved
    assert len(g) == len(cps), "%s: %d glyphs, %d expected" % (name, len(g), len(cps))
    ix = {c: i for i, c in enumerate(cps)}
    dig = [ix[ord(c)] for c in "0123456789"]
    adv = max((g[i][1] + 15) // 16 * 16 for i in dig)
    for i in dig:                                                   # the same width for every digit, the glyph in its middle
        g[i][4] += round((adv - g[i][1]) / 32)
        g[i][1] = adv
    n = iter([None] + g)

    def put(m):
        x = next(n)
        return m.group(0) if x is None else "{.bitmap_index = %d, .adv_w = %d, .box_w = %d, .box_h = %d, .ofs_x = %d, .ofs_y = %d}" % tuple(x)
    s = DSC.sub(put, s)
    if name.startswith("tgxs_text_"):       # signs of LVGL's widgets (LV_SYMBOL_...) come from LVGL's own font of that size
        s = s.replace(".fallback = NULL", ".fallback = &lv_font_montserrat_%d" % max(size, 10))
    s = re.sub(r"/\*{5,}.*?\*{5,}/", "// Target-XS - UI font %s, made by tools/mkuifont.py from Montserrat Medium (SIL Open Font License 1.1, see OFL.txt)\n"
               "// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>" % name, s, count=1, flags=re.S)
    open(path, "w", encoding="utf-8").write(s)
    return {"name": name, "size": size, "line_h": int(re.search(r"\.line_height = (\d+)", s).group(1)),
            "cap_px": g[ix[ord("H")]][3] if ord("H") in ix else g[ix[ord("0")]][3],
            "adv16": {chr(c): g[i][1] for c, i in ix.items()}}


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    os.makedirs(OUT, exist_ok=True)
    ms = [make(argv[1], "tgxs_text_%d" % s, s, TEXT_CP) for s in TEXT] + [make(argv[1], "tgxs_num_%d" % s, s, NUM_CP) for s in NUM]
    head = "// Target-XS - the fonts of LVGL apps: tgxs_text_<px> (Latin-1), tgxs_num_<px> (digits, for large numbers)\n" \
           "// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>\n" \
           "// (C) 2026 Thomas Walloschke, secon trust consult; the glyphs: Montserrat, SIL Open Font License 1.1 (OFL.txt)\n"
    with open(os.path.join(OUT, "tgxs_fonts.h"), "w") as f:
        f.write(head + "#pragma once\n#include \"lvgl.h\"\n" + "".join("LV_FONT_DECLARE(%s)\n" % m["name"] for m in ms))
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"$note": "made by tools/mkuifont.py; Target-XS P1V1R10 | Magic: TGXS-P1V1R10-20261227 | (C) 2026 Thomas Walloschke, secon trust consult",
                   "unit": "adv16: width in 1/16 pixel", "fonts": ms}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print("mkuifont: %d fonts in ui/fonts" % len(ms))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
