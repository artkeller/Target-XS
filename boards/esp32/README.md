# The ESP32 layer

<!-- Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../README.md)

## What is here

| file | what |
|---|---|
| `devices/` | the boards we have, one file each |
| `parts.yaml` | names and makers of the hardware parts, for the boards' bills of materials |
| `planned/` | boards that come next: notes, nothing is built from them |
| `board/` | start, display, touch, sound, light; the interface for apps |
| `devguard/` | is this the board the image is for? |
| `lvgl_port/` | LVGL on a board |
| `timekeep/` | the clock service |
| `battery/` | voltage and tendency of the lithium battery |
| `options/` | parts a user added |
| `app/` | the ESP-IDF project around any app |
| `analyzer/` | which board is this? flashed |
| `probe/` | the same, in the RAM, nothing flashed |
| `look/` | pictures on a display that cannot be asked, for a person to look at; in the RAM as well |

## How it works

Everything that knows an ESP32 is here. A board file says what a board is; `tools/tgxs.py` makes C headers from it; the parts below read those headers and know no board by name.

## How it connects

- Above: `catalog/` and `schema/` give the words, `apps/` use them. Neither knows this folder.
- Order of building on each other: `devguard`, `options`, `timekeep` and `battery` stand alone or nearly so; `board` uses them; `lvgl_port` uses `board`; `app` puts all of them together.
- Another platform would be a folder beside this one, with the same catalog.

## If you change something

- A new board starts in `devices/`, not in C.
- A new kind of chip on a board (another touch controller, another panel) is a driver in `board/`, chosen by a word in the board file.
- After any change: `python tools/tgxs.py check`, then `tests/run_tests.sh`.

## What not to touch

- No `if` on the name of a board in C. What differs between boards is data.

(C) 2026 Thomas Walloschke, secon trust consult
