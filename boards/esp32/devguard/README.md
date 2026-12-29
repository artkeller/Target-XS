# The check of the board

<!-- Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `include/` | `devguard.h`: the guard as data and the call that runs it; `panel_match.h`: finds an identity in a panel's reply |
| `devguard.c` | the check |
| `CMakeLists.txt` | the ESP-IDF component |

## How it works

Four steps, each only if the one before passed: chip and memory; lines that must or must not be held up, read with the internal pull-down on; I2C addresses that must answer, with their identity registers; the identity of the display controller.

## How it connects

- The guard of a board stands in its file under `guard:`; `tools/tgxs.py` turns it into C.
- The apps run it with one guard (`../board/guard.c`), the analyzer with those of all boards of the chip, the probe with the one that fits.

## If you change something

- Two boards that look alike need a further mark in their files, not a further rule here.
- `python tools/tgxs.py check` tries every board against every other. `tests/test_factory_qemu.py` runs the check in the emulator.

## What not to touch

- Do not turn a failed check into a warning. An image for another board can drive an output against something.
- I2C registers are read, never written.

(C) 2026 Thomas Walloschke, secon trust consult
