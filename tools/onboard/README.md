# The onboarding page

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../README.md)

## What is here

| file | what |
|---|---|
| `page.html` | the frame of the page and its looks |
| `page.js` | connecting, recognising the board, the questions, the backup, writing an app, setting its clock |
| `silk.jpg` | the picture of the Clock, small, for "show it on your board" (`#show`) |
| `data.yaml` | every sentence in English and German, and the settings tried for a richer picture |

## How it works

The browser speaks to the board (Web Serial), by Espressif's esptool-js. It loads a program into the RAM of the board, reads the pins, compares them with the boards we know, and then asks a person what is to be seen. An answer never needs a technical word; what follows from it is worked out here. If the display is the one an image is for, the page reads the whole flash, hands it over as a file, writes an app and sets its clock.

## How it connects

- `tools/onboard.py --make` puts everything into one file, `docs/onboard.html`; `factory onboard` opens it.
- On the board: `boards/esp32/look`.
- The boards come from `boards/esp32/devices` and `governance/variants`.

## If you change something

- Then `python tools/onboard.py --make`. `tests/test_onboard.py` runs the page in Chrome against an emulated ESP32.
- A new question: a key in `data.yaml` in both languages, an `ask()` in `page.js`.

## What not to touch

- The MAC address names the backup and nothing else. It never leaves the browser, not in part and not as a hash. The page sends nothing; it fetches only the images beside it.
- No app is written before the factory software is kept, and none on a display its image is not for.
- Nothing is driven on a board whose pins do not fit.

(C) 2026 Thomas Walloschke, secon trust consult
