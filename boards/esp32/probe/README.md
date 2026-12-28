# The probe

<!-- Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `CMakeLists.txt` | the ESP-IDF project, for a program that lives in the RAM only |
| `main/` | `main.c` looks and reports, `nocache.c` answers three calls of the SPI driver that need no cache here |
| `sdkconfig.base` | settings for both chips |
| `sdkconfig.esp32` | settings for the ESP32 |
| `sdkconfig.esp32s3` | settings for the ESP32-S3 |

## How it works

The PC loads it through the boot loader in the chip's ROM. It has no driver for the flash, so it cannot write there; after a reset the board runs its own firmware. How far it may go is written into the image before it is loaded: look only, ask the parts of one board, or ask around.

## How it connects

- `tools/factory.py probe` finds the mark `TGXS-PROBE-1` in the image and writes the wish behind it.
- The fingerprint is `../analyzer/main/fingerprint.c`.
- It reports no flash and no PSRAM: the PC asks the boot loader for these.
- The boards come as `probeboards.h`, written by `tools/tgxs.py`.

## If you change something

- Compare with the analyzer: on the same board both must give the same marks (`factory.cmd marks`).
- It has to fit into the RAM: about 142 KB on the ESP32 and 164 KB on the ESP32-S3 in P1V1R13.

## What not to touch

- Do not add a flash driver, not even for reading. That it cannot write is what the probe promises.
- The first step addresses nobody. Leave it so.

(C) 2026 Thomas Walloschke, secon trust consult
