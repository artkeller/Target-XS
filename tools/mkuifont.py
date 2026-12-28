#!/usr/bin/env python3
# Target-XS - makes the fonts of LVGL apps (ui/fonts/) from Montserrat Medium; needed only to change them
# Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/mkuifont.py <Montserrat-Medium.ttf>      (needs node: npx lv_font_conv, pinned below)
    python tools/mkuifont.py --signs                      (the signs of LVGL's widgets; from the copy of LVGL tools/lvgl.py fetched)
    python tools/mkuifont.py --own <font.ttf> --family hex --sizes 12,16,24 --chars "0-9A-F :." --from "<name and licence>" --out ../my-app/fonts

Two sets, one typeface: tgxs_text_<px> (Latin-1, so also umlauts, and a few signs) and tgxs_num_<px> (digits and
the signs of times, dates and measured values, for large numbers). All digits get the same width: a running time
does not jump. A third set, tgxs_sym_<px>, holds LVGL's signs (LV_SYMBOL_...) and nothing else; each tgxs_text_<px> falls
back to it, so only the sizes in use reach the image. ui/fonts/metrics.json holds what the resolver needs: widths, line height, height of a capital.
--own makes a folder of fonts for one app: its manifest names it (fonts: fonts), and a region asks for the family
(text: {longest: "...", font: hex}). --chars: single characters and ranges like 0-9 (a - at the end is itself). Put the
font's licence text beside the files.
The text and number fonts are derived from Montserrat, the signs from Font Awesome Free 5; both stay under the SIL Open Font
License 1.1 (ui/fonts/OFL.txt)."""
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


def make(ttf, name, size, cps, out=OUT, origin="Montserrat Medium (SIL Open Font License 1.1, see OFL.txt)"):
    path = os.path.join(out, name + ".c")
    subprocess.check_call(["npx", "--yes", CONV, "--bpp", "4", "--size", str(size), "--no-compress", "--no-kerning", "--format", "lvgl",
                           "--lv-include", "lvgl.h", "--lv-font-name", name, "--font", ttf, "-r", ",".join("0x%X" % c for c in cps), "-o", path])
    s = open(path, encoding="utf-8").read()
    g = [list(map(int, m)) for m in DSC.findall(s)][1:]             # the first one is reserved
    assert len(g) == len(cps), "%s: %d glyphs, %d expected" % (name, len(g), len(cps))
    ix = {c: i for i, c in enumerate(cps)}
    dig = [ix[ord(c)] for c in "0123456789" if ord(c) in ix]
    adv = max([(g[i][1] + 15) // 16 * 16 for i in dig] or [0])
    for i in dig:                                                   # the same width for every digit, the glyph in its middle
        g[i][4] += round((adv - g[i][1]) / 32)
        g[i][1] = adv
    n = iter([None] + g)

    def put(m):
        x = next(n)
        return m.group(0) if x is None else "{.bitmap_index = %d, .adv_w = %d, .box_w = %d, .box_h = %d, .ofs_x = %d, .ofs_y = %d}" % tuple(x)
    s = DSC.sub(put, s)
    if name.startswith("tgxs_text_"):       # LVGL's signs (LV_SYMBOL_...): a font of their own, linked where the app draws any
        sym = "tgxs_sym_%d" % max(size, 10)
        s = s.replace("    .fallback = NULL,", "#if TGXS_SIGNS\n    .fallback = &%s,\n#else\n    .fallback = NULL,\n#endif" % sym)
        s = re.sub(r"(\n/\*-+\n \*\s+BITMAPS)", "\n#ifndef TGXS_SIGNS\n#define TGXS_SIGNS 1       // 0: the app draws none of LVGL's signs "
                   "(tools/tgxs.py says so)\n#endif\n#if TGXS_SIGNS\nLV_FONT_DECLARE(%s)\n#endif\n\\1" % sym, s, count=1)
    s = re.sub(r"/\*{5,}.*?\*{5,}/", "// Target-XS - UI font %s, made by tools/mkuifont.py from %s\n"
               "// Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>" % (name, origin.replace("\\", "/")), s, count=1, flags=re.S)
    open(path, "w", encoding="utf-8").write(s)
    return {"name": name, "size": size, "line_h": int(re.search(r"\.line_height = (\d+)", s).group(1)),
            "cap_px": next((g[ix[ord(c)]][3] for c in "H0AE1" if ord(c) in ix), max(x[3] for x in g)),
            "adv16": {chr(c): g[i][1] for c, i in ix.items()}}


def signs():
    """the signs LVGL's own fonts carry beside the letters, by its list, so every LV_SYMBOL_... works"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lvgl
    src = lvgl.folder()
    head = open(os.path.join(src, "src", "font", "lv_font_montserrat_14.c"), encoding="utf-8").read(3000)
    cps = sorted({int(x) for x in re.search(r"\.woff -r ([0-9,]+)", head).group(1).split(",")})
    woff = os.path.join(src, "scripts", "built_in_font", "FontAwesome5-Solid+Brands+Regular.woff")
    for z in [x for x in TEXT if x >= 10]:
        make(woff, "tgxs_sym_%d" % z, z, cps, origin="Font Awesome Free 5 (SIL Open Font License 1.1, see OFL.txt)")
    print("mkuifont: %d signs in %d sizes in ui/fonts" % (len(cps), len(TEXT) - 1))
    return 0


def own(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="mkuifont.py --own")
    ap.add_argument("ttf")
    for a in ("--family", "--sizes", "--chars", "--from", "--out"):
        ap.add_argument(a, required=True, dest=a.strip("-").replace("from", "origin"))
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,23}", a.family) or a.family.startswith("tgxs"):
        ap.error("--family: small letters, digits and _, not beginning with tgxs")
    cps, cs, i = set(), a.chars, 0
    while i < len(cs):
        if i + 2 < len(cs) and cs[i + 1] == "-":
            cps |= set(range(ord(cs[i]), ord(cs[i + 2]) + 1))
            i += 3
        else:
            cps.add(ord(cs[i]))
            i += 1
    os.makedirs(a.out, exist_ok=True)
    mf = os.path.join(a.out, "metrics.json")
    keep = []
    if os.path.isfile(mf):                          # another family in the same folder stays
        with open(mf, encoding="utf-8") as f:
            keep = [x for x in json.load(f)["fonts"] if x["family"] != a.family]
    ms = [dict(make(os.path.abspath(a.ttf), "%s_%d" % (a.family, z), z, sorted(cps), a.out, a.origin), family=a.family)
          for z in sorted({int(x) for x in a.sizes.split(",")})]
    with open(mf, "w", encoding="utf-8") as f:
        json.dump({"$note": "made by tools/mkuifont.py --own", "unit": "adv16: width in 1/16 pixel", "fonts": keep + ms}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print("mkuifont: %d fonts of family %s in %s" % (len(ms), a.family, a.out))
    return 0


def main(argv):
    if argv[1:2] == ["--own"]:
        return own(argv[2:])
    if argv[1:] == ["--signs"]:
        return signs()
    if len(argv) != 2:
        print(__doc__)
        return 2
    os.makedirs(OUT, exist_ok=True)
    ms = [make(argv[1], "tgxs_text_%d" % s, s, TEXT_CP) for s in TEXT] + [make(argv[1], "tgxs_num_%d" % s, s, NUM_CP) for s in NUM]
    head = "// Target-XS - the fonts of LVGL apps: tgxs_text_<px> (Latin-1), tgxs_num_<px> (digits, for large\n" \
           "//             numbers), tgxs_sym_<px> (LVGL's signs, LV_SYMBOL_...; the text fonts fall back to them by themselves)\n" \
           "// Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>\n" \
           "// (C) 2026 Thomas Walloschke, secon trust consult; the glyphs: Montserrat and Font Awesome Free 5, SIL Open Font License 1.1 (OFL.txt)\n"
    with open(os.path.join(OUT, "tgxs_fonts.h"), "w") as f:
        f.write(head + "#pragma once\n#include \"lvgl.h\"\n" + "".join("LV_FONT_DECLARE(%s)\n" % x for x in [m["name"] for m in ms] + ["tgxs_sym_%d" % z for z in TEXT if z >= 10]))
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"$note": "made by tools/mkuifont.py; Target-XS P1V1R13 | Magic: TGXS-P1V1R13-20261228 | (C) 2026 Thomas Walloschke, secon trust consult",
                   "unit": "adv16: width in 1/16 pixel", "fonts": ms}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print("mkuifont: %d fonts in ui/fonts" % len(ms))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
