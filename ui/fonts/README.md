# The fonts of LVGL apps

<!-- Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../README.md)

## What is here

| file | what |
|---|---|
| `tgxs_text_*.c` | text, Latin-1, 9 to 48 pixels |
| `tgxs_num_*.c` | digits and the signs of times and values, 56 to 160 pixels |
| `tgxs_sym_*.c` | LVGL's signs |
| `tgxs_fonts.h` | declares them all |
| `metrics.json` | widths and heights, for the resolver |
| `OFL.txt` | their licence |

## How it works

Generated from Montserrat Medium and, for the signs, Font Awesome Free 5. All digits have the same width, so a running time does not jump. The linker keeps only the sizes an app uses.

## How it connects

- `tools/resolve.py` picks a size by `metrics.json`: the largest that fits, and it says when that is too small to read.
- `boards/esp32/lvgl_port` compiles them; `tgxs_text_*` fall back to `tgxs_sym_*`.

## If you change something

- Another size or character: change the lists in `tools/mkuifont.py` and run it, then the previews.
- A font for one app does not belong here: `tools/mkuifont.py --own` makes a folder for it.

## What not to touch

- Do not edit the `.c` files.
- `OFL.txt` stays beside the fonts. The licence asks for it.

(C) 2026 Thomas Walloschke, secon trust consult
