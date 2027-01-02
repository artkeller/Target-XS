# The look program

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `CMakeLists.txt` | the ESP-IDF project, for a program that lives in the RAM only |
| `main/` | `main.c` takes commands from the PC, `panel.c` sets up the display and draws, `panel.h` is its interface, `nocache.c` as in the probe |
| `sdkconfig.base` | settings |
| `sdkconfig.esp32` | settings for the ESP32 |

## How it works

Some displays cannot be asked who they are: their answer line is not connected. Then a person has to look. The program first reads the pins and drives nothing, as the probe does. Then it waits for commands: which pins, which setting, which picture. Every command has a number and a checksum, so noise on the line sets no pin.

## How it connects

- `docs/onboard.html` loads it into the RAM and asks the questions; `tools/onboard/` is its source.
- The pins come from the board's file, by way of `tools/onboard.py`. The program has none of its own.
- The fingerprint is `../analyzer/main/fingerprint.c`.

## If you change something

- A picture: `panel.c` and `rects()` in `tools/onboard/page.js` draw the same. `tests/test_onboard.py` compares them.
- A command: `main.c` lists them at the top; the page uses them.
- Then `./build.sh --look` and `python tools/onboard.py --make`.

## What not to touch

- The list of display commands that may be set (`allowed()`): some of the others write a memory in the controller for good.
- Do not add a flash driver. That it cannot write is what the page promises.
- It draws only after the PC has recognised the board by its pins. Leave it so.

(C) 2026 Thomas Walloschke, secon trust consult
