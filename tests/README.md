# The tests

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `run_tests.sh` | runs all of them |
| `test_*.py` | one file per subject; the second line of each says which |
| `stress_start.py` | many starts in the emulator, for a fault that shows only now and then; called by hand |
| `windows_wine.py` | the PC tools with Python for Windows, under Wine; called by hand |
| `chrome.py` | drives a headless browser for `test_live.py`, `test_onboard.py` and `test_site.py` |
| `lvgl_app/` | an app with LVGL |
| `keys_app/` | a field of keys, a font of its own, a deviation of its own |
| `cpp_app/` | an app in C++ with sources outside its folder |
| `idle_app/` | dims after 2 s, sleeps after 5 |
| `clock_app/` | the clock service with a stand-in for the RTC |
| `options_app/` | added parts with a stand-in gauge |

## How it works

Three kinds: files and rules, without anything else; C code compiled for the PC; whole images in QEMU, the emulator that comes with ESP-IDF. What needs QEMU or esptool skips itself where they are missing, and says so.

## How it connects

- The small apps here are built with `build.sh --app` like any other.
- `test_factory_qemu.py` runs the real `tools/factory.py` against an emulated chip.

## If you change something

- A check made once for a release becomes a file here. A release contains every test it was judged by.
- Every fault that reached a board gets a test that would have found it.
- A test says what is true in its line: `ok(condition, "what holds")`.

## What not to touch

- What the emulator shows is not shown on a board: no display, no touch, no real USB. The README says what was tested where.
- No MAC of a real board in a test. Take an invented one.

(C) 2026 Thomas Walloschke, secon trust consult
