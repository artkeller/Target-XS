# Target-XS

<!-- Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

Capability-based board support. An app says what it needs - a display, touch, a clock - in words of a shared
catalog; Target-XS decides which boards fit, says why the others do not, generates the app's configuration
for each board that fits, checks at start that the board is the one the build is for, and flashes it (with a
backup of the factory firmware first). Programs carry no board knowledge of their own.

Three layers:

| layer | what | platform |
|---|---|---|
| `catalog/`, `schema/` | the capability names and the formats of app manifests and board files | neutral |
| `apps/` (or the app's own repository) | what each app requires and can use besides (`requires.yaml`) | neutral |
| `boards/esp32/` | board files, board check, analyzer, drivers; `tools/factory.py` for backup and flashing | ESP32 |

The ESP32 layer comes first. A layer for another platform (RP2040, Raspberry Pi, ...) would sit beside it
and use the same catalog, so an app's manifest stays the same. The first apps: Smoketest in this repository (a
board test) and, later, MCS4-Twin. Target-XS grew out of ESP32-DeviceDB (P1V2R4), see VERSION.md.

Deutsch: [README.de.md](README.de.md)

## Boards

See [docs/BOARDS.md](docs/BOARDS.md) (generated). Status P1V1R1:

| id | board | chip | display |
|---|---|---|---|
| `ws28b` | Waveshare ESP32-S3-Touch-LCD-2.8B | ESP32-S3, 16 MB flash, 8 MB PSRAM | 480 × 640 ST7701, RGB |
| `ws43b` | Waveshare ESP32-S3-Touch-LCD-4.3B | ESP32-S3, 16 MB / 8 MB | 800 × 480, RGB |
| `fnk0114b` | Freenove ESP32 Display 2.8″ FNK0114B | ESP32 (WROOM-32E), 4 MB, no PSRAM | 240 × 320 ST7789, SPI |
| `fnk0114s` | Freenove ESP32 Display 4.0″ FNK0114S | ESP32 (WROOM-32E), 4 MB, no PSRAM | 320 × 480 ST7796, SPI |

## Layout

```
catalog/capabilities.yaml     the capability names apps and boards share
schema/app.schema.json        what an app manifest may contain (strict)
schema/board.schema.json      what a board file may contain (strict)
apps/smoketest/                  the Smoketest app: requires.yaml and its ESP-IDF sources
boards/esp32/devices/*.yaml   one file per ESP32 board (init/: register tables)
boards/esp32/devguard/        the board check, shared by the analyzer and the apps
boards/esp32/analyzer/        the board analyzer (ESP-IDF), one image per chip target
tools/tgxs.py                 check, list, show, caps, match, release, gen, boards, target, docs
tools/factory.py              backup, list, verify, restore, analyze, flash, log (factory.cmd / factory.sh)
build.sh                      builds the analyzers and the Smoketest images
firmware/                     the released images with SHA-256 and write address, and the release list
tests/                        run_tests.sh: catalog, boards, apps, host and emulator tests
```

Coming from ESP32-DeviceDB: copy its `backups/` folder (with `boards.json`) into this folder to keep the
factory backups; the Python environment under `_local/` is made anew on the first run. The commands of
`factory.cmd` / `factory.sh` are the same.

## A device file

Every value says where it comes from: `grade: vendor` (vendor documentation or examples), `measured` (seen
on our board) or `derived` (worked out, not yet confirmed). A board is `tested` once one of ours ran it.

Sections: `chip`, `i2c`, `expander`, `display` (`spi`, `rgb`, `setup`), `backlight`, `touch`, `sound`,
`led`, `sensors`, `storage` (TF card; `unknown` where not checked yet), `battery`, `io` (digital inputs and
outputs, CAN, RS485), `guard`, `defaults`, `apps` (app settings such as the layout), `safety`. A board can build on another:
`extends: fnk0114b` takes everything from that file, `replace: [touch, guard]` swaps those sections whole
instead of merging them.

`guard` describes how a program recognises the board before it drives anything: chip, minimum flash and
PSRAM, lines that must or must not be pulled up, I2C devices that must answer (with identity registers),
and an identity register of the display controller. `safety.never_drive` lists pins a program must leave
alone (on the 4.3B: RS485 and CAN).

To add a board: copy the closest file, change what differs, grade every value, then
`python tools/tgxs.py check` and `python tools/tgxs.py docs`.

## Capabilities and apps: what is built for which board

Two sides, kept apart:

- **Static (build time).** `tgxs.py caps <id>` describes a board by one catalog of capabilities: display,
  backlight, backlight_dim, touch, sound, led, imu, rtc, psram, storage, battery, di, do, can, rs485, each with
  its grade. An app says in `apps/<app>/requires.yaml` what it `requires` and what it can use as `optional`.
  `tgxs.py match <app> <id>` and `tgxs.py release <app>` decide: a board that lacks a requirement is
  skipped, with the reason, and has no image in the release; an optional capability the board lacks is not
  built in at all (no code, no stand-in, no screen line). `docs/BOARDS.md` shows the result per app.
- **Dynamic (run time).** The app checks that the board is the one it was built for (board check), then tries
  each built-in part once and reports it: `ok`, `no answer`, or `not readable` (driven, but nothing to read
  back). The run time never adds a part; it only reports a built-in one that does not answer.

The Smoketest app requires display, backlight and touch; sound, LED, motion sensor and RTC are optional.

## Before flashing anything: the factory backup

A board comes with the vendor's firmware. It is read out completely before anything of ours is written.
Plug in one board with a data cable, then (Windows: `factory.cmd`, Linux/macOS: `./factory.sh`):

```
factory.cmd ports                       the serial ports; the board is marked "board?"
factory.cmd backup                      reads the one board found (several: add --port COM5)
factory.cmd list                        the backups; "ok" = complete and its SHA-256 matches
factory.cmd verify                      the newest backup: what is inside, and region by region against the board
factory.cmd analyze                     flashes the board analyzer: which board is this? sets its RTC to the PC's local time (--utc: UTC)
factory.cmd flash                       analyze, then the Smoketest app for the board found
factory.cmd flash ws43b                 writes firmware/smoketest_ws43b_P1V1R1.bin directly, then reports the app's board check
                                        (both refused without a backup of this board)
factory.cmd restore                     the newest backup of the attached board, after typing the last 4 MAC digits
factory.cmd log                         the board's serial log, without a reset (Ctrl+C ends);
                                        with --reset the board restarts and the log begins at its boot
```

The first start makes the Python environment in `_local/venv` (a minute; Python 3.10 or newer, Windows x64 or
ARM64; no C compiler needed). If a board does not answer: hold BOOT, press RESET, release BOOT, run again.
If the port is in use, close the serial monitor or browser tab that holds it.

`verify` answers "is this backup right?" in three steps: the file's SHA-256 is the one written at backup time;
the content is what ESP-IDF writes (bootloader with its checksum and SHA-256, partition table with its MD5,
each app image with its checksum and SHA-256, the app's name and version); with the board attached, the chip
computes the MD5 of each region of its flash and the tool compares it with the file. No flash data travels for
this, so it takes seconds even where reading is slow. Regions the firmware writes while it runs (NVS, PHY data,
file systems) may differ after the board has been reset; they are named, not failed. A difference in the
bootloader, the partition table, an app or outside the partitions fails.

## The board analyzer

Which image fits a board is decided on the board, not by its name: the analyzer (`firmware/analyzer_esp32_*.bin`,
`firmware/analyzer_esp32s3_*.bin`, one per chip target) holds the guards of every ESP32 board of Target-XS for its
chip and runs them with the same code as the Smoketest app (`boards/esp32/devguard`): chip and memory, pull-ups read with
the internal pull-down on, I2C devices that must answer with their identity, the display controller's identity.
Nothing else is driven. It reports each board as passed or failed with the reason, and the result: one board,
none, or several (then their guards need telling apart in `boards/esp32/devices/`). If the board found has an RTC (the
Waveshare boards: PCF85063), the analyzer sets it to the PC's local time (or UTC, see below) and reads it back, so the app that
follows starts with the right time. `factory flash` without an id runs the analyzer and then flashes the Smoketest
app of the board found. A board that fits none stays with the analyzer, which drives nothing; `restore` brings
the factory firmware back.

A backup is `backups/<chip>_<mac>_<UTC>.bin` with `.json` (chip, MAC, flash size, features, SHA-256, time,
tool versions) and `.sha256`. Reading writes nothing to the board. Nothing here reads, burns or changes
eFuses, and nothing needs Secure Boot. The tools stay in this folder (`_local/venv`, `backups/`): no autostart,
no files elsewhere, no sudo; the serial port is open only while a command runs. `factory.cmd` asks before it
installs Python with winget.

### Which time the RTC holds

`factory analyze` (and `factory flash` without an id) sets a board's RTC to the PC's local time, or to UTC
with `--utc`. The RTC keeps which one it holds (in its free RAM byte), so the Smoketest app shows
`RTC 2026-12-25 18:31:05 +01:00`, `... UTC`, or `... zone?` when someone else set the clock. The offset is the
one in force when the clock is set: the RTC does not follow daylight saving time.

## Using Target-XS from another project (MCS4-Twin and others)

The layers stay apart:

| layer | what | platform |
|---|---|---|
| the app (e.g. MCS4-Twin's ESP32 part) | its logic and its manifest: which capabilities it requires, which it can use | neutral |
| capability catalog and app schema | the names (display, touch, rtc, ...) and the manifest format | neutral |
| Target-XS board layer `boards/esp32/` | board files, board check, drivers, analyzer, factory | ESP32 |

The app defines what it needs, in its own repository; Target-XS decides per board whether that fits:

```
python tools/tgxs.py release ../mcs4-twin/esp32/requires.yaml        which boards, and why not
python tools/tgxs.py gen ws28b out/gen --manifest ../mcs4-twin/esp32/requires.yaml
```

Board-side settings of an app (such as the MCS4 layout) stay in the board file under `apps:`; a board file
never states a requirement. Pin the version of Target-XS the app builds against, so board data does not
change underneath it. A board layer for another platform (RP2040, Raspberry Pi, ...) sits beside `boards/esp32/`
and uses the same catalog and schema: then one manifest serves every platform.

## The Smoketest app

One program for every board, built from the board's file. It shows that the board is what its file says and
that each part moves:

- board check first; if it fails, nothing is driven and the reason is written to the serial console;
- colour bars with their names, board name, Target-XS version and test status, a marker in each corner
  (red top left, green top right, blue bottom left, white bottom right);
- a dot that follows the finger, with its coordinates; resistive panels (Freenove) ask for the four corners
  once, the calibration is kept in NVS (finger on the screen at start: calibrate again);
- backlight ramp at start (on/off backlights blink three times), the RGB LED cycling, a beep at start and on
  each touch - each only where it is built in, and the beep where the device file has sound on;
- one line for the motion sensor and one for the RTC, read only, each only where it is built in;
- the copyright line bottom left.

On the serial console it reports the built-in parts with their state and grade (`features: ...; left out:
...`) and how much of its stack was never used, at start and every 5 s.

## Building

The released images are in `firmware/` (`smoketest_<id>_P1V1R1.bin`, `.sha256`, `.json` with the write address:
0x0 for the ESP32-S3, 0x1000 for the ESP32). To build yourself you need ESP-IDF 5.5:

```
. $IDF_PATH/export.sh
./build.sh ws43b       or   ./build.sh --all
```

The build writes `apps/smoketest/out/<id>/` (generated files, the three flash parts) and the image to `firmware/`,
which `factory flash` writes. A board the app does not fit is skipped with the reason; `--all` also writes the
release list `firmware/release_smoketest_<version>.json` (built boards with SHA-256, skipped ones with the reason). A self-built image is your own version: see NOTICE.md for name
and version of modified builds. Images are used at your own risk.

## What is tested (P1V1R1)

- P1V1R1 renames the board test app Zappel to Smoketest (`apps/smoketest/`, images `smoketest_<id>_<version>.bin`);
  nothing else changes. P1V1R0 renamed and rearranged ESP32-DeviceDB P1V2R4; the tests gave the same decisions,
  and the images differed only in name and version. The measurements below were made with ESP32-DeviceDB (its version named).

- measured on all four boards with P1V2R3 (2026-12-25, `factory log`): every board runs its Smoketest image;
  the start report matches the static decision (fnk0114b/s: display, backlight, touch, sound, LED - no motion
  sensor, no RTC; ws43b: display, backlight, touch, RTC; ws28b: display, backlight, touch, sound, motion
  sensor, RTC), each part `ok` or `not readable`, none `no answer`. Both Waveshare RTCs read back
  "local UTC+01:00": the zone byte works on the boards. Stack while running: 2240 of 8192 bytes used on the
  Freenove boards, 2432 on the 4.3B, 2456 on the 2.8B. ESP32-DeviceDB P1V2R4 gave the Smoketest app 4096 bytes from these
  numbers; the analyzer keeps 8192 until its own number on the S3 boards is in.
- measured (ESP32-DeviceDB P1V2R4): a manifest kept outside this repository (`--manifest`) is checked against the same
  schema and catalog, decides the same way and generates `devapp.h` under its own app name.

- measured (P1V2R3): capability catalog and app manifest: Smoketest fits all four boards; ws43b builds with
  the RTC and without sound, LED and motion sensor, the Freenove boards without RTC. A test board without
  touch (tests only) is skipped with "requires touch, board has none", gets no `devapp.h` and no image. The
  Smoketest sources hold no stand-in functions for missing parts. In QEMU (ESP32) the apps report their stack:
  Smoketest after the board check 1952 of 8192 bytes used, the analyzer 2080. Not yet measured: the S3 boards and
  the Smoketest app past the board check (needs a real board).

- measured: all four boards pass `tgxs.py check`; the Smoketest app builds for all four without warnings; the
  build is reproducible (a clean unpack in another folder gives the same images byte for byte).
- measured, in QEMU: the ESP32 board analyzer reports "none" without a panel and answers the time; an S3
  test build reaches the I2C step without the stack overflow of P1V2R1.
- measured, in QEMU (emulated ESP32, flash as a file): backup byte for byte, list, flash refused without a
  backup and for the wrong chip, flash with the parts at their addresses, restore refused on a wrong
  confirmation and byte for byte on the right one; the Smoketest board check stops the app when no panel answers.
- measured on our boards (2026-12-25):
  - 4.3B: picture, touch (GT911 "911" at 0x5D), on/off backlight, RTC read. The panel reset is EXIO3 of the
    CH422G; until P1V1R6 it was held low (black picture).
  - Freenove 2.8″ FNK0114B: board check (panel identity 81 81 B3, programmed by the module maker instead of the
    ST7789 default 85 85 52), picture, corners, colours with RGB order (the vendor's set-up says BGR), 3-point
    calibration, touch, RGB LED.
  - Freenove 4.0″ FNK0114S: board check (ST7796 ID4 00 77 96), picture the right way round and colours right
    with BGR and mirrored columns. Touch works across the screen with P1V1R16 (read like the vendor's sketches);
    the edges ended 4-17 pixels short and values jumped now and then at the very edge. P1V1R17 calibrates on
    the four corners and reports a point only after two steady readings: the dot reaches every edge, the screen
    is fairly well controlled with stylus and fingernail; the corner taps need a firm press.
  - 2.8B: `tested` because MCS4-Twin runs on it.
  - With P1V2R2 all four boards went through `factory flash` (the analyzer found each board, then its Smoketest
    app was written) and run. The detail of the 2.8B (picture, touch, sound, motion sensor) is not reported yet.
- reading the flash: on our Windows ARM64 notebook reads fail at 460800 and 921600 baud ("Corrupt data"), with
  the board's CH340 and with the S3's own USB, on two USB ports, and also with the Linux driver under WSL.
  Writing at 921600 works. The backup steps down to 230400, which reads cleanly there. On the ATOM (Linux) an
  earlier backup of the 2.8B ran without trouble; the cause on the notebook is open.

- open: the analyzer's stack on the S3 boards (`factory analyze` prints `analyzer stack: ...`); the Smoketest
  stack during a new touch calibration on the Freenove boards (finger on the screen at start), measured with
  the 4096 bytes of ESP32-DeviceDB P1V2R4.

Open questions, to settle on the boards:

- 4.3B: the CH422G sets all its EXIO lines as outputs; EXIO0 and EXIO5 are the digital inputs DI0/DI1. They
  are set high (released), as in the vendor's examples; whether that holds against a driven input is open.
  The open-drain outputs DO0/DO1 are never written.

## Tests

```
tests/run_tests.sh           (catalog, board and host tests; QEMU tests when ESP-IDF's QEMU and esptool are there)
```

## Licence and trademarks

Apache-2.0, see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) (the copyright line on the screen stays, also in
modified builds). Trademark notices: [NOTICE.md](NOTICE.md). Third-party parts: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

(C) 2026 Thomas Walloschke, secon trust consult
