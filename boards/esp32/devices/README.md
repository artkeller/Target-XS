# The board files

<!-- Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `*.yaml` | one file per board: `fn_` Freenove, `ws_` Waveshare |
| `init/` | register tables of panels that must be set up |

## How it works

A file says what a board is and, for each value, how sure that is: `vendor`, `measured` or `derived`. A board can build on another: `extends:` takes everything, `replace:` swaps whole sections. `tested` is a board only after one of ours has run it.

## How it connects

- `schema/board.schema.json` says what may stand here, and an unknown word is refused.
- `tools/tgxs.py` makes the C headers from it, `docs/BOARDS.md` and `docs/HARDWARE.md` as well. `tools/resolve.py` takes size and pixels.
- The released variants of a board are in `governance/variants/`.

## If you change something

- Copy the closest file, change what differs, grade every value, name the source.
- `python tools/tgxs.py check`, then `python tools/tgxs.py docs`.
- On the board: `factory probe` first, then `factory analyze`; compare the marks with the file.

## What not to touch

- Do not raise a grade without a measurement.
- Do not enter something as known because it is so on a similar board. Write `unknown`.

(C) 2026 Thomas Walloschke, secon trust consult
