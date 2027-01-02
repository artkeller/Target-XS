#!/usr/bin/env python3
# Target-XS - render the Smoketest app's 8x16 font (ASCII 32-126) from DejaVu Sans Mono
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
# DejaVu fonts: Bitstream Vera licence (free to use and embed); see THIRD-PARTY-NOTICES.md.
import os
import sys

from PIL import Image, ImageDraw, ImageFont

TTF = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "boards", "esp32", "board", "font8x16.c")


def main():
    font = ImageFont.truetype(TTF, 14)
    rows = []
    for ch in range(32, 127):
        im = Image.new("L", (8, 16), 0)
        ImageDraw.Draw(im).text((0, 0), chr(ch), fill=255, font=font)
        glyph = []
        for y in range(16):
            b = 0
            for x in range(8):
                if im.getpixel((x, y)) >= 110:
                    b |= 0x80 >> x
            glyph.append(b)
        rows.append("    /* %-3s */ {%s}," % (repr(chr(ch)) if ch != 0x2F else "'/'", ", ".join("0x%02X" % b for b in glyph)))
    src = ["// Target-XS - 8x16 font, ASCII 32-126, rendered from DejaVu Sans Mono by tools/mkfont.py",
           "// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>",
           "// (C) 2026 Thomas Walloschke, secon trust consult. DejaVu: Bitstream Vera licence.",
           "#include <stdint.h>", "const uint8_t font8x16[95][16] = {"] + rows + ["};", ""]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(src).replace("/* '*/' */", "/* star */"))
    print("mkfont: %s" % os.path.normpath(OUT))


if __name__ == "__main__":
    sys.exit(main())
