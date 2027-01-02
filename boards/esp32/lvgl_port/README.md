# LVGL on a board

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `include/` | `tgxs_lvgl.h`: the interface for apps |
| `lvgl_port.c` | display, touch and the loop |
| `flow.c` | running text that scrolls under one finger |
| `shows.c` | the texts of a design (`show:`), also those that live like `{time}`; the page of an app without code for it |
| `back.c` | the picture behind a page (`background:`) |
| `idle.c` | nobody is there: dim, asleep, back (`idle:`) |
| `away.c` | the copyright line that slides away (`away:`) |
| `CMakeLists.txt` | the ESP-IDF component; takes the fonts of `ui/fonts` as well |

## How it works

The app hands over two functions: one builds the screens, one brings them up to date. Either may be missing. Both and every event run in one task, so there are no locks. The drawing buffer is 40 lines of the panel in internal memory.

## How it connects

- It draws and reads touch through `../board`.
- The picture is made on the PC (`tools/png.py`) and lies in the flash; `devback.h` holds it.
- `idle.c` decides when to sleep; how the chip does it is in `../board/doze.c`.
- LVGL itself is not in this repository: `tools/lvgl.py` fetches one pinned commit into `_local/`.
- `flow.c`, `shows.c`, `back.c`, `idle.c` and `away.c` are compiled for the PC preview and the studio too.
- The fonts of LVGL's signs are linked only when the app draws one (`TGXS_SIGNS`).

## If you change something

- A newer LVGL: version and commit in `tools/lvgl.py`, then the preview of every app and all four boards.
- A new function for apps goes into `include/tgxs_lvgl.h`; run `python tools/mkmodel.py`.

## What not to touch

- Call nothing of LVGL from another task. For work that takes long there is `tgxs_worker.h`.

(C) 2026 Thomas Walloschke, secon trust consult
