# The Smoketest app

<!-- Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../README.md)

## What is here

| file | what |
|---|---|
| `requires.yaml` | what the app needs and can use, and the design of its two pages |
| `logo.png` | the logo of Target-XS, shown on page 2 while the copyright line is away; put your own PNG in its place |
| `main/main.c` | the start, the page change and what both pages show |
| `main/page_direct.c` | page 1, drawn directly in blocks |
| `main/page_smooth.c` | page 2, drawn with LVGL |
| `main/pages.h` | what the two pages have in common |

## How it works

The app names no pin, no chip and no size. `tgxs_start()` checks the board, starts every part and returns only when the app may go on; `tgxs_lvgl_run()` runs it. The code uses optional parts without asking: where a board lacks one, its functions do nothing and its line on the screen (`when:`) is empty. So the layout is changed in `requires.yaml` alone; its comments say what each value means.

## How it connects

- `requires.yaml` is read by `tools/tgxs.py` (does it fit?) and `tools/resolve.py` (where does everything go?). They write `devapp.h`, from which the pages take every rectangle and font.
- The board is reached only through `boards/esp32/board/include/tgxs.h`, LVGL through `boards/esp32/lvgl_port/include/tgxs_lvgl.h`.
- `tools/mkmodel.py` puts this app into `docs/target-xs-model.md` as the example for others.

## If you change something

- The layout: change `requires.yaml` only. `./factory.sh studio smoketest` shows it at once and says in plain words when the code no longer goes with it.
- Look first: `./factory.sh fits smoketest`, then `./factory.sh preview smoketest`.
- Then `./build.sh ws28b` for one board, or `--all`.
- A longer text needs its new `longest:` in `requires.yaml`; the resolver sizes the line by it.
- Run `python tools/mkmodel.py`: the example in the model has changed.

## What not to touch

- Do not write a pin, a size in pixels or the name of a board into the sources. If you miss something, it belongs into the board layer.
- `out/` is made by the build and may be deleted.

(C) 2026 Thomas Walloschke, secon trust consult
