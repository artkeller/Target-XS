# The board analyzer

<!-- Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `CMakeLists.txt` | the ESP-IDF project |
| `main/` | `main.c` asks every guard and reports, `fingerprint.c` writes down whatever can be measured |
| `sdkconfig.base` | settings for both chips |
| `sdkconfig.esp32` | settings for the ESP32 |
| `sdkconfig.esp32s3` | settings for the ESP32-S3 |

## How it works

One image per chip. It holds the guards of all boards of that chip and runs each with the same code the apps use. Then it takes the fingerprint: pins, addresses on the bus, identity registers. Nothing is driven. If exactly one board fits, it sets that board's clock and looks for added parts.

## How it connects

- The guards come as `devboards.h`, written by `tools/tgxs.py boards <target> <folder>`.
- `tools/factory.py analyze` flashes it, reads its lines and keeps the fingerprint; `tools/variants.py` judges it.
- The probe compiles `main/fingerprint.c` too: one source, two programs.

## If you change something

- The lines that begin with `TGXS` are read by `tools/factory.py`: change both sides together.
- A new mark needs its class in `tools/variants.py` (board, variant, swing or restless), and the released variants need it recorded.
- Build with `./build.sh --analyzers`, test with `tests/test_factory_qemu.py`.

## What not to touch

- Never drive a pin here, and never write to a part to find out what it is. Some parts take an address alone as a command.
- Read registers one by one. Read in one go, a motion sensor gave the first one twice after a cold start.

(C) 2026 Thomas Walloschke, secon trust consult
