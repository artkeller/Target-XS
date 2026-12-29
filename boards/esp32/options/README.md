# Parts a user added

<!-- Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `include/` | `options.h`: the parts, the board and the profile as data |
| `options.c` | the check, without any bus or flash in it |
| `options_store.c` | keeps the profile in NVS |
| `CMakeLists.txt` | the ESP-IDF component |

## How it works

The analyzer looks once for each part of the catalog, only at addresses the board leaves free, and only by reading its identity. The result is kept on the board as a profile. Apps read the profile and never search the bus.

## How it connects

- The parts are data in `catalog/options/`; `tools/tgxs.py` writes them into `devoptions.h` and leaves out every address the board uses.
- `factory options` asks the running app to look again.

## If you change something

- A new part: a file in `catalog/options/` and, if apps are to use it, its driver. `python tools/tgxs.py options` says which boards it fits.
- `tests/test_options.py` tries every part on every board.

## What not to touch

- Never ask an address the board uses itself. On the 4.3B, a transfer to 0x20-0x27 or 0x30-0x3F can switch outputs.

(C) 2026 Thomas Walloschke, secon trust consult
