# VERSION

| Field | Value |
|---|---|
| Version | **P1V1R1** (P1 = proof of concept, V1 = first version of Target-XS, R1 = its second release) |
| Magic | `TGXS-P1V1R1-20261225` |
| Project ID | `TGXS` |
| Organisation ID | `SECON-TC` |
| User ID | read from the login at runtime, not stored in the code |
| Date | 2026-12-25 |
| Origin | grew out of ESP32-DeviceDB P1V2R4 (magic `DEVDB-P1V2R4-20261225`); its history follows below, with its own names and paths |

(C) 2026 Thomas Walloschke, secon trust consult

## New in P1V1R1

**The board test app Zappel is now called Smoketest**, so that its purpose is clear from the name.

| up to P1V1R0 | from P1V1R1 |
|---|---|
| `apps/zappel/` (app id `zappel`) | `apps/smoketest/` (app id `smoketest`) |
| `firmware/zappel_<id>_<version>.bin` | `firmware/smoketest_<id>_<version>.bin` |
| `firmware/release_zappel_<version>.json` | `firmware/release_smoketest_<version>.json` |
| log lines `zappel: Zappel <version> status: ...` | `smoketest: Smoketest <version> status: ...` |
| `tests/test_zappel_host.py` | `tests/test_smoketest_host.py` |

Nothing else changes: the same requirements (display, backlight, touch; optional sound, LED, motion sensor,
RTC), the same screen, the same stack. The NVS namespace of the touch calibration stays `devdb`, so the
Freenove boards keep theirs. `factory log` reads the verdict of an older Zappel image on a board as well (it
looks for the board check, not the app's name). Measurement notes in the board files keep the name and
version the app had when they were taken (e.g. "Zappel P1V1R12").

## New in P1V1R0

**ESP32-DeviceDB becomes Target-XS: catalog and schemas on top, the ESP32 board layer below.**

Nothing changes in what is decided, checked or driven: the same board data, the same board check, the same
apps, the same stack sizes. The tests give the same decisions as ESP32-DeviceDB P1V2R4.

| ESP32-DeviceDB P1V2R4 | Target-XS P1V1R0 |
|---|---|
| capability list inside `tools/devdb.py` | `catalog/capabilities.yaml` (platform-neutral; the tests check it against the app schema) |
| `schema/device.schema.json` | `schema/board.schema.json` |
| `devices/` | `boards/esp32/devices/` |
| `common/devguard/` | `boards/esp32/devguard/` |
| `analyzer/` | `boards/esp32/analyzer/` |
| `zappel/` | `apps/zappel/` (sources beside `requires.yaml`) |
| `tools/devdb.py` | `tools/tgxs.py` (same commands) |
| `build_zappel.sh` | `build.sh` (same arguments) |
| `docs/DEVICES.md` | `docs/BOARDS.md` |
| `sdkconfig.devdb`, `DEVDB_GEN` | `sdkconfig.tgxs`, `TGXS_GEN` |
| analyzer lines `DEVDB board/result/rtc/stack` | `TGXS ...`; `factory` reads both, so an old analyzer on a board is still understood |
| magic `DEVDB-...`, project ID `DEVDB` | `TGXS-...`, `TGXS` |

Kept on purpose: the NVS namespace `devdb` of the touch calibration (the Freenove boards keep theirs) and the
RTC zone byte (same meaning, so clocks set by ESP32-DeviceDB P1V2R3/R4 are read right). `factory.cmd` and
`factory.sh` keep their names and commands. The venv under `_local/` is made anew on the first run; copy
`backups/` (and `boards.json` in it) from the old folder to keep the factory backups.

Trademark note added: "Target" is a trademark of Target Brands, Inc.; the project name has no connection
with it (NOTICE.md).

# History: ESP32-DeviceDB

## New in P1V2R4

**A manifest can live in the app's own repository; the Zappel stack is set from measurement.**

- `devdb.py gen <id> <dir> --manifest <file>` (and `match`, `release` with a file in place of the app name):
  an app such as MCS4-Twin keeps its `requires.yaml` in its own repository. It is checked against this
  database's schema and capability catalog and decided the same way. The catalog is platform-neutral, so a
  database for another platform can keep it and the same manifest serves there too. README: "Using the
  database from another project".
- Zappel main task stack 4096 bytes (was 8192), from the P1V2R3 logs of all four boards while running: 2240
  bytes used on the Freenove boards, 2432 on the 4.3B, 2456 on the 2.8B. The app keeps logging it.
- The analyzer keeps 8192 bytes: its number on the S3 boards is not in yet.

Measured with P1V2R3 (2026-12-25, all four boards): each runs its image, the start report matches the
static decision, every built-in part `ok` or `not readable`. Both Waveshare RTCs read back "local
UTC+01:00": the zone byte in register 0x03 works on the boards.

## New in P1V2R3

**Only what fits the board is built: a capability catalog, app manifests, and a clean line between the
static and the dynamic side.**

- Static side (build time): `tools/devdb.py` describes every board by one catalog of capabilities
  (display, backlight, dimmable backlight, touch, sound, LED, motion sensor, RTC, PSRAM, TF card, battery
  measurement, digital inputs and outputs, CAN, RS485), each with its grade. What an app needs is in its own
  manifest, `apps/<app>/requires.yaml` (schema `schema/app.schema.json`): `requires` and `optional`.
- `devdb.py gen <id> <dir> --app zappel` matches the two. A board that lacks a requirement is skipped with
  the reason ("zappel skipped for <id>: requires touch, board has none"), gets no image and is missing from
  the release list `firmware/release_zappel_P1V2R3.json`, which `build_zappel.sh --all` writes. An optional
  capability the board lacks is not built in at all: no code, no stand-in, no screen line (`devapp.h`).
  `factory flash <id>` names the reason when the app was not built for a board.
- Zappel requires display, backlight and touch; sound, LED, motion sensor and RTC are optional. All four
  boards fit; the skip path is tested with a test board without touch (only in the tests, not in `devices/`).
- Dynamic side (run time): every built-in part is tried once at start and reported with its grade, again
  every 5 s: `features: display ok (measured), touch ok (measured), rtc ok, not set (vendor), ...; left out:
  led`. States: ok, no answer, not readable (driven, nothing to read back: PWM backlight, DAC sound, LED). The
  run time never adds a part; it can only report a built-in one as not answering. Motion sensor and RTC each
  have their own line on the screen, and only where they are built in.
- New in the device files: `storage` (TF card: 2.8B and 4.3B vendor, Freenove "not known yet"), `io` (4.3B:
  DI0/DI1, DO0/DO1, CAN, RS485, all never driven by this firmware), `battery` now required. `docs/DEVICES.md`
  has the capability table and the app matrix.
- The board check writes its result into a buffer the caller provides (`bool dg_check(board, &result)`); no
  result travels by value on a stack any more.
- RTC with a recognisable time base (finding with P1V2R2): the analyzer sets the RTC to the PC's local time
  by default, to UTC with `factory analyze --utc` / `factory flash --utc`. Which of the two the clock holds is
  written into the RTC's free RAM byte (PCF85063 register 0x03, from the datasheet; read back on both
  Waveshare boards with P1V2R3): bit 7 "set by ESP32-DeviceDB", bits 6..0 the offset in quarter hours, or the UTC mark
  (`common/devguard/include/rtc_zone.h`). The analyzer reports `set 2026-12-25 18:31:05 local UTC+01:00` or
  `... UTC`; the Zappel app shows `RTC 2026-12-25 18:31:05 +01:00`, `... UTC` or `... zone?` (clock set by
  someone else), in orange when the clock stopped since it was set. The offset is the one in force when the
  clock is set; the RTC does not follow daylight saving time. Console protocol: `time <s> <offset minutes>`
  or `time <s> utc`; `time <s>` alone (older factory) means UTC as before.
- Both apps report how much of the main task's stack was never used (`stack: <n> of 8192 bytes never used`,
  analyzer `DEVDB stack: ...`, `factory analyze` prints it). Measured so far, in QEMU (ESP32): Zappel after the
  board check 1952 bytes used, the ESP32 analyzer 2080 bytes used. The S3 path (I2C step, RGB display) has
  not been measured yet: the size stays at 8 KB until the logs of the S3 boards are in, then it is set from
  them.

Measured with P1V2R2 (2026-12-25): all four boards were flashed through `factory flash` (analyzer, then the
Zappel app of the board found) and run.

## New in P1V2R2

**The analyzer no longer crashes at the I2C step on the S3 boards.**

- Measured with P1V2R1 on our 2.8B: the analyzer restarted in a loop, "Guru Meditation Error (LoadProhibited)"
  in `i2c_new_master_bus`, called from the board check. Cause: the main task's stack (ESP-IDF default 3.5 KB)
  overflowed - the check's result with the panel answers (about 800 bytes) lay on it twice - and corrupted
  the interrupt allocator's memory.
- Reproduced in QEMU (esp32s3, a test build whose guards reach the I2C step): the old build crashes the same
  way, the new one reports both boards as failed ("not found on I2C", no devices in the emulator) and the
  result "none".
- The main task now has 8 KB, in the analyzer and in the Zappel app, and the result is kept off the stack.
  The Zappel app would have crashed the same way on the S3 boards; it is built with the same settings now.

## New in P1V2R1

**The analyzer reads the chip's real flash size.**

- Measured with P1V2R0 on our 2.8B: the analyzer refused both Waveshare boards with "flash 4 MB, need 16".
  It took the size from its own image header, which says 4 MB for every board. The board check now reads the
  chip's real size (JEDEC ID, `esp_flash_get_physical_size`). The Zappel apps carry the right size in their
  headers and were not affected; they use the same function now.
- Backup and verify of the 2.8B with MCS4-Twin on it worked (13 MB erased flash not transferred).

## New in P1V2R0

**The board analyzer: the board says which board it is, and gets the right time.**

- `analyzer/`: one image per chip target (`firmware/analyzer_esp32_P1V2R0.bin`, `..._esp32s3_...`) holding the
  guards of every board of the database for that chip (`devdb.py boards <target>` writes them). It runs each
  guard and reports passed or failed with the reason, and the result: one board, none, or several. Nothing is
  driven apart from the guards' own reads.
- The guard is now one component, `common/devguard`, used by the analyzer and the Zappel app alike, with each
  board's guard as data (`devguard_board.h`, written by `devdb.py gen`). The buses it opens are closed again.
- RTC: the analyzer waits for the PC's time and, if the board found has an RTC (PCF85063 on the Waveshare
  boards), sets it in UTC, clears its "clock was stopped" flag and reads it back. The Zappel app that follows
  shows the RTC with the right time.
- `factory analyze`: with a backup of exactly this board only, flashes the analyzer for the chip found, reads
  its report, sends the time, prints the result and the RTC. `factory flash` without an id: analyze, then the
  Zappel app of the board found. A board that fits none stays with the analyzer.
- Zappel: one layout for every board, scaled by the shorter side of the display.
- Tested in QEMU: the ESP32 analyzer reports "none" without a panel and answers the time ("rtc: no board").

## Measured with P1V1R17

- FNK0114S: with the corner calibration the dot reaches every edge, and the screen is fairly well controlled
  with stylus and fingernail. The corner taps need a firm press with the stylus before they register; with
  the crosses of P1V1R14/15 a light press was enough there, but control afterwards was worse.

## New in P1V1R17

**Resistive touch: calibration on the four corners, steady points.**

- Measured with P1V1R16 on the FNK0114S: touch works across the screen. The left and right edges ended at
  x 4-17 and 305-314, top and bottom at y 6-9 and 473-476 (the screen is 320 x 480), and values jumped now
  and then at the very edge. The panel identity read matched (ST7796 ID4 after one dummy bit).
- Calibration: the four corners, tapped as close to the corner as the stylus goes, as in the vendor's
  calibration sketch; the raw values there become the first and last pixel. The crosses a tenth inward left
  the edges short. The log names the raw values of each corner. The format changed, so the corners are
  asked for once on both Freenove boards.
- A point is reported only when two readings in a row lie within 30 raw units: single stray values at first
  contact and when lifting no longer move the dot.
- The display's SPI bus is started once; P1V1R16 started it three times and the IDF logged "SPI bus already
  initialized" each time (no harm, but noise in the log).

## New in P1V1R16

**Resistive touch read like the vendor's sketches; the log from the boot.**

- Measured with P1V1R15 on the FNK0114S: no calibration crosses were seen and the dot jumped between left and
  right - as if the controller reported presses without a touch, which took the crosses at once.
- The controller is now read the way the vendor's sketches do it (they use TFT_eSPI): power-down between
  conversions (0xB0, 0xC0, 0xD0, 0x90 instead of 0xB1 ...), each channel converted several times and the last
  value kept, pressure z = 4095 + Z1 - Z2 above 350, and two readings in a row that agree within 20 raw units.
  Own code, the procedure follows the controller's data sheet.
- Calibration: it starts only after half a second without any press (if the panel keeps reporting presses, the
  log says so); a tap shorter than 150 ms does not count. The format changed, so the crosses come again.
- `factory log --reset` restarts the board once the port is open, so the log begins at its boot (the
  calibration lines included).

## New in P1V1R15

**Resistive touch: filtered readings, an easier calibration.**

- Measured with P1V1R14 on the FNK0114S: the bottom-left cross could be hit with a stylus, but the left edge
  still ended at about x 15, and at the edge the dot moved a few pixels left and then jumped far right.
- Each reading now takes 7 conversions per axis and uses the median; a reading whose samples spread more
  than 80 or whose median sits within 40 of either end is refused (the pressure check of P1V1R14 stays).
- Calibration: the crosses sit a tenth of the way in from the edges, where the panel reads reliably; the
  edges follow from the line through them. A cross turns green when its tap is taken; a tap with too few
  good readings is asked for again ("again, a bit firmer"). The calibration format changed once more, so the
  crosses come again on both Freenove boards.
- README: the test status of all boards brought up to date (it still described P1V1R11).

## New in P1V1R14

**Freenove 4.0″: picture right, touch at the left edge.**

- Measured with P1V1R13: picture the right way round, red top left, colours right (BGR, mirrored columns).
- Touch: the dot follows the fingernail and sits under it at the right edge, but near the left edge taps were
  lost - x went no lower than about 18, and the bottom-left calibration cross only answered beside it. A press
  is now detected by the pressure z = Z1 + 4095 - Z2 (floor 300) instead of Z1 alone, which also depends on
  where the panel is pressed; that this was the cause is our assumption.
- The calibration format changed, so the crosses come once more. The status line every 5 s shows the
  resistive touch counters: reads, presses, last raw x, y and pressure.

## New in P1V1R13

**Freenove 4.0″: mirrored picture and colour order; the 2.8″ colours confirmed.**

- FNK0114B (2.8″): with RGB order, corners, bars and dot show the right colours (measured with P1V1R12).
- FNK0114S (4.0″), measured with P1V1R12: board check passed (ST7796 ID4 00 77 96, the datasheet value),
  calibration came, but the picture was mirrored, red and blue swapped, and the dot sat beside the
  fingernail. Now BGR and mirrored columns (MADCTL 0x48); not yet seen. Status `tested`.
- `display.mirror_x` / `display.mirror_y` (new in the schema) set MADCTL MX / MY.
- The touch calibration is stored with the display mapping (size and mirroring) it was made under; when the
  mapping changes, the crosses come again. The log names the raw values of the three taps.

## New in P1V1R12

**Two boards tested, what was measured on them is in their files.**

- Freenove 2.8″ FNK0114B, measured with Zappel P1V1R11: board check passed, picture, corners, 3-point
  calibration, touch and RGB LED as expected; red and blue swapped. The vendor's TFT_eSPI set-up says BGR; the
  panel takes RGB (MADCTL BGR bit clear). `color_order: rgb` now, not yet seen. Status `tested`.
- Waveshare 4.3B: status `tested`; display timing and GT911 touch graded `measured` (from P1V1R6).
- Freenove 4.0″ keeps its own notes (it extends the 2.8″ file and would otherwise carry the 2.8″
  measurements).
- README: what is measured on which board, and the open question of reading on the Windows ARM64 notebook.

## New in P1V1R11

**Freenove 2.8″: the panel's own identity.**

- Measured with P1V1R10 on our FNK0114B: RDDID answers 40 C0 D9 80/C0 - after the dummy bit 81 81 B3 - the
  same at 1 and 4 MHz and in SPI modes 0 and 3, and RDID1-3 (0xDA-0xDC) give 81, 81, B3. The read is
  reliable; the panel carries the identity 81 81 B3, not the ST7789 datasheet default 85 85 52 (module
  makers can program these IDs).
- `guard.panel_id.also` (new in the schema): further identities the same board is known to answer with.
  fnk0114b expects 81 81 B3 (measured) and also accepts 85 85 52.
- The panel read now goes into an aligned buffer of its own: the SPI driver writes whole 32-bit words, and
  the 5-byte buffer on the stack was overrun (the failure line of P1V1R10 showed 00 00 00 80 00 instead of
  the bytes read).

## New in P1V1R10

**Freenove 2.8″: what the panel answers.**

- Measured on our FNK0114B with P1V1R9: the ST7789 identity read (RDDID 0x04, 4 MHz, SPI mode 0) gave
  40 C0 D9 C0 00 instead of 85 85 52, so the board check stopped the app and nothing was driven. Whether the
  read is unreliable (clock, edge) or the panel answers with another identity is open.
- The check now reads the register at 1 MHz and 4 MHz in SPI modes 0 and 3, twice each, and passes if any
  read shows the expected identity; it also reads the one-byte ID registers 0xDA-0xDC. All of these are
  reads on the panel's own pins. The answers go to the log, are repeated with every failure line, and
  `factory flash` shows them.

## New in P1V1R9

**`verify` no longer fails on an OTA slot that does not start.**

- On our Freenove board (Arduino layout with two OTA slots) `verify` failed because app1 holds no image
  (first byte 0x7C), although the board and the backup were the same in every region. An OTA slot that does
  not start may hold anything - an older or half-written update, leftovers. `verify` now reads otadata (both
  entries, sequence number and CRC) to find the app that starts; only that one, or the absence of any valid
  app, fails. A slot that does not start and holds no image is a note.
- `tests/test_imagecheck.py`: empty otadata, sequence 1 and 2, a damaged entry, a changed byte in the
  starting app.

## New in P1V1R8

**Reading at the rate the line carries.**

- Measured with plain esptool on our Windows ARM64 notebook and the Freenove's CH340: reading fails at 921600
  and 460800 baud ("Corrupt data") and runs cleanly at 115200; writing works at 921600. The larger receive
  buffer of P1V1R7 did not change this; the cause named there was wrong. While reading, the chip sends 4 KB
  packets back to back and nothing throttles it; while writing, it acknowledges each block. Espressif's own
  advice for this error is a lower baud rate.
- The backup now reads at 460800 and steps down to 230400 and 115200 after a damaged piece, for the rest of
  the read. Writing (flash, restore) stays at 921600. Erased pieces are still not transferred.
- `factory verify` without a file takes the newest backup of the attached board (before: the newest of all).

## New in P1V1R7

**Reading the flash: the receive buffer, and erased flash is not transferred.**

- Cause of the damaged pieces on both boards (chip's own USB and CH340), found in the code: pyserial opens a
  Windows port with 4096-byte buffers and esptool keeps them, while one flash packet of the stub is 4096 bytes
  plus framing. When Python is a moment late, the driver drops bytes. The receive buffer is now 1 MB. Writing
  was never affected, as there the PC sends. (Measured afterwards: this did not cure it - see P1V1R8.)
- Pieces of 256 KB that the chip reports as erased (the MD5 it computes equals that of all 0xFF) are written
  as 0xFF without being transferred. Most of a flash is usually erased, so a backup takes a fraction of the time.
- `factory ports` names a USB serial adapter that is plugged in but has no serial port (driver missing), with
  the vendor's driver page; read with the built-in `pnputil` on Windows and from `/sys` on Linux.

## New in P1V1R6

**4.3B: the panel's reset line.**

- On the 4.3B the panel reset is EXIO3 of the CH422G (LCD_RST in the vendor's pin table). The device file
  did not name it, so the expander drove it low and held the panel in reset: black picture with the backlight
  on (measured on our 4.3B with P1V1R5). EXIO3 is now `lcd_rst`, released at idle; the app pulses it before
  the picture stream starts. `display.rst` is new in the schema (expander output or GPIO) for panels whose
  reset is neither an SPI pin nor on a set-up bus.
- Touch: the log names the GT911's product id and configuration, its first status changes, and every 5 s
  the counters (reads, errors, points ready, last status), to find why the 4.3B reported no touch.

## New in P1V1R5

**After flashing, the tool says whether the image fits the board.**

- `factory flash <id>` reads the app's board check from the serial log right after the restart and reports it:
  "the board is a ws43b - the Zappel app runs", or "this board is NOT a ws28b (reason)" with the way back.
  Before, an image for another board went on without a word on the PC; the app refused on the board, but
  said so only on its serial console.
- A board that passed the check is remembered (`backups/boards.json`); flashing an image for another id
  onto it asks first.
- `factory log` shows the board's serial log without resetting it (Ctrl+C ends; the port is released).
- The app repeats its verdict every 5 s with version and board id, so a PC that connects late still sees it,
  and reports whether the expander answered.
- `factory restore` finds a backup by its name in `backups/`, and without a name takes the newest backup of
  the attached board.

## New in P1V1R4

**`factory verify`: is the backup right?**

- The file: its SHA-256 against the one written at backup time, its size against the flash.
- The content (`tools/imagecheck.py`, no board needed): bootloader as an ESP image with its XOR checksum and
  SHA-256, the partition table with its MD5 entry, every app partition as an image with checksum and SHA-256
  and its app description (project, version, ESP-IDF, date); whether the file merely repeats its first part.
- Against the board (same MAC only): the chip computes the MD5 of each region - bootloader area, partition
  table, each partition, the space outside - and the tool compares it with the file. No flash data is read,
  so it takes seconds also at 11 KB/s. Data regions changed by the running firmware are named and allowed;
  a difference anywhere else fails and names the 64 KB blocks.
- Tested in QEMU: match, changed NVS (allowed), changed app (fails, block named), changed backup file (fails).

## New in P1V1R3

**The backup holds out against a damaged transfer on the chip's own USB.**

- On an ESP32-S3 at its own USB port (USB Serial/JTAG) under Windows a read stopped with "Corrupt data,
  expected 0x1000 bytes but received 0xf69 bytes". The flash is now read in pieces of 256 KB; a damaged piece
  is read again after a fresh connection, with 8 and then 1 packet in flight instead of 64, up to 5 times.
  Every piece is checked against the MD5 the chip computes.
- The baud rate is not changed on the chip's own USB, where it does not apply.
- Progress in percent with KB/s; esptool errors as one line instead of a traceback.

## New in P1V1R2

**The factory tool starts on Windows ARM64 with current Python and finds the board itself.**

- PyYAML 6.0.5 instead of 6.0.3: it comes as a ready-made package for Python 3.12 to 3.15 on Windows x64 and
  ARM64 (6.0.3 had none for Python 3.15 on ARM64 and asked for a C compiler). Packages with compiled parts
  are taken only ready-made, so a missing compiler can no longer stop the set-up.
- `factory.cmd` / `factory.sh` notice an environment left half-made by an earlier attempt and make it anew.
- `factory ports` lists the serial ports and marks the boards; without `--port` the one board found is used,
  with none or several the ports are listed.
- Clear messages for a port in use and for a board that does not answer (BOOT/RESET).
- `factory flash <id>` writes the shipped image `firmware/zappel_<id>_P1V1R2.bin` after checking its SHA-256;
  before, it needed a local build.

## New in P1V1R1

**The device database, the factory backup and the Zappel app for four boards.**

- `devices/*.yaml`: one file per board, checked against `schema/device.schema.json` (strict: unknown keys
  are refused). Every value carries its grade: vendor, measured or derived. A board can extend another and
  replace whole sections (`extends`, `replace`). Boards: Waveshare ESP32-S3-Touch-LCD-2.8B and -4.3B,
  Freenove ESP32 Display FNK0114B (2.8″) and FNK0114S (4.0″).
- `tools/devdb.py`: check (schema plus cross-checks: pins twice, never-drive pins, chip limits, expander
  references, init tables), list, show, gen (devcfg.h, sdkconfig.devdb, devcfg.json), target, docs.
- `tools/factory.py` with `factory.cmd` / `factory.sh`: backup of the whole flash before anything is written
  (read only, SHA-256, metadata), list, restore (same board only, typed confirmation), flash (refused without
  a complete backup of exactly this board). Portable, no sudo, no autostart, eFuses never touched.
- Zappel app (`zappel/`): one ESP-IDF program for every board, own drivers, board check before anything is
  driven; colour bars, board name, version, corner markers, touch dot, backlight ramp, LED, beep, sensors.
- Tests: database and generator, host tests of the panel check and font, factory and board check in QEMU.

Status: built for all four boards, reproducibly; backup, flash and restore verified against an emulated ESP32; the
Zappel app has not yet run on any of the real boards (see README, "What is tested").
