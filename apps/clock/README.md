# The clock whose program is nothing

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../README.md)

## What is here

| file | what |
|---|---|
| `requires.yaml` | the whole design: the picture, four texts, when the light goes down |
| `main/main.c` | the whole program: it starts the board and shows the page |
| `silk.png` | the picture behind the page; put your own PNG in its place |
| `silk-original.jpg` | the same as it came, with its proof of origin (C2PA) still in it; not part of any image |

## How it works

`tgxs_lvgl_run(NULL, NULL, 0)`: no function builds the screen, so the page is what `requires.yaml` says of it. `{time}`, `{weekday}` and `{date}` are looked up five times a second. `{weather}` is made up, and the word *demo* stands behind it: nothing here measures the weather yet. The value has to be true by day and by night, in summer and in winter, because the time beside it is the real one: *clear*, not *sunny*.

The picture is square and larger than any screen. For each board it is cut around `focus`, scaled, made darker behind a text where the text needs it, and brought down to the 65536 colours of the display. That happens on the PC, in `tools/png.py`; the board only draws it.

## How it connects

- [README.md](../../README.md) prints `requires.yaml` and `main/main.c` in full. `tests/test_clockapp.py` compares both, letter by letter.
- `boards/esp32/lvgl_port` does the work: `shows.c` the texts, `back.c` the picture, `idle.c` the light, `away.c` the copyright line.

## If you change something

- **Your own picture:** save it as PNG with 8 bits a channel, at least as large as the largest screen (800 x 480), at most 2048 x 2048, without lettering. Name it under `background: file`, and set `focus` to the point that shall stay in view.
- With the weather comes a sensor or a service; then only `demo:` goes, and the page stays as it is.
- Change `requires.yaml` or `main/main.c`: then change what the two READMEs print as well. The test says so.

## What not to touch

- The word *demo* is not a setting. A value nobody measured is not to look like a real one.
- No picture without its origin. This one was made on 2026-12-30 with Grok Imagine (xAI) from the text "Abstract flowing translucent shapes, layered like silk, deep blue to violet with a warm orange accent ... no text, no letters, no logo, no watermark".

(C) 2026 Thomas Walloschke, secon trust consult
