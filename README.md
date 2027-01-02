# Target-XS

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo/target-xs-logo-dark.svg">
  <img src="docs/logo/target-xs-logo-light.svg" alt="Target-XS" width="140">
</picture>

![Target-XS: one app on five ESP32 display boards with the same picture](docs/hero.png)

**Built by me, with AI as a tool.** Who did what, and why you need not simply trust it: [AI-DECLARATION.md](AI-DECLARATION.md)

**A proof of concept, made with ambition.** What it can do, where it ends, and how testers can help: [LIMITATIONS.md](LIMITATIONS.md)

**See it run:** [artkeller.github.io/Target-XS](https://artkeller.github.io/Target-XS/) - the clock on five boards in your browser, and a way to see it on yours without changing anything on it.

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

**The app does not know which board it runs on.** The same sources run unchanged on five boards, from 240 × 320 to 800 × 480
pixels, with resistive or capacitive touch, with or without PSRAM.

Capability-based board support. An app says what it needs - a display, touch, a clock - in words of a shared
catalog; Target-XS decides which boards fit, says why the others do not, generates the app's configuration
for each board that fits, checks at start that the board is the one the build is for, and flashes it (with a
backup of the factory firmware first). Programs carry no board knowledge of their own.

The aim is portability: a design that moves to the next board. Pages are written in percent, and Target-XS sets the pixels, on purpose. Who would rather set every pixel by hand finds very good
tools for that; the two go together well.

What the displays above show is not drawn for the picture: it is the output of the app below, from one set of sources, in the
boards' true sizes to each other (`tools/preview.py`, `tools/mkhero.py`).

## The app above, in full

This is the whole program:

```c
// Clock - this is the whole program
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(NULL, NULL, 0);
}
```

This is the whole design:

```yaml
# Clock - this is the whole design
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: clock
name: Clock
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
optional: [rtc, imu]
demo: {weather: "9° clear"}
idle:
  dim: {after: 2 min, to: 20}
  wake: [touch, imu, boot]
design:
  kind: regions
  min_px: {short: 240, long: 320}
  background: {file: silk.png, focus: [54, 49]}
  portrait: &page
    - {name: weather,   x: 5, w: 90, h: 8, gap: 3, show: "{weather}", color: "#FFFFFF"}
    - {name: time,      x: 3, w: 94, h: 38, gap: 16, show: "{time}", align: center, color: "#FFFFFF"}
    - {name: day,       x: 5, w: 90, h: 9, show: "{weekday}, {date}", align: center, color: "#FFFFFF"}
    - {name: copyright, x: 2, w: 96, y: 94, h: 5, away: {after: 10, back: [touch, imu]}}
  landscape: *page
  ergonomics: {profile: handheld, mode: report}
```

And this brings it onto a board:

```
./build.sh --app clock ws28b            only after a change; the images of this app come with Target-XS (Linux, or WSL on Windows)
factory.cmd flash --app clock           finds out which board it is, and flashes the image for it
```

The work has not gone away. It is in Target-XS, where it is done once for a board and not again in every app: the display drivers, two kinds of touch, the fonts that fit, the picture
cut for each screen and made darker where a text needs it, the clock with its time zones, the light that goes down when nobody is there. Put your own picture in
the place of `silk.png`, and it is your clock.

The weather is made up, and the screen says so. Target-XS has no radio yet; when it has, the source of the value changes and the page does not.

**What this release can do:** the [data sheet of P1V1R20](docs/DATASHEET.md) is one table of all features, from the 598 time zones to the bill of materials, and marks what a real board has not confirmed yet.
What is still open is in the [test plan](docs/TESTPLAN.md).

**Try it without a board:** download [docs/live-clock.html](docs/live-clock.html), or [docs/live.html](docs/live.html) for the board test, and open it in a browser. The app runs there on all five boards at once, and you
can tap the screens. To change it as well: [the studio](#the-studio-change-an-app-and-see-it-at-once).

## Find your way

| you want to | go to |
|---|---|
| know what is in which board | [docs/BOARDS.md](docs/BOARDS.md) |
| know which plug, battery or add-on part fits where, and which boards come next | [docs/HARDWARE.md](docs/HARDWARE.md) |
| keep the factory firmware, find out which board you have, flash it | [the factory backup](#before-flashing-anything-the-factory-backup) |
| do the first steps in the browser: display test, backup, first app | [the onboarding page](#the-first-steps-in-the-browser) |
| set the clock | `factory settime`, [the clock](#the-clock) |
| use a battery or a part you added | [added parts and the battery](#added-parts-and-the-battery) |
| add a board, a part or a plug | the end of [docs/HARDWARE.md](docs/HARDWARE.md#adding-something) |
| change an app and see it at once, without a board | [the studio](#the-studio-change-an-app-and-see-it-at-once) |
| write an app, by hand or with an AI | [your own app](#your-own-app-by-hand-or-with-an-ai) |
| know what is inside an image | [what an image is made of](#what-an-image-is-made-of) |
| change Target-XS itself | the README in each folder, starting with [boards/esp32](boards/esp32/README.md) and [tools](tools/README.md) |

Three layers:

| layer | what | platform |
|---|---|---|
| `catalog/`, `schema/` | the capability names and the formats of app manifests and board files | neutral |
| `apps/` (or the app's own repository) | what each app requires and can use besides (`requires.yaml`) | neutral |
| `boards/esp32/` | board files, board check, analyzer, drivers; `tools/factory.py` for backup and flashing | ESP32 |

The ESP32 layer comes first. A layer for another platform (RP2040, Raspberry Pi, ...) would sit beside it
and use the same catalog, so an app's manifest stays the same. The first apps: Smoketest in this repository (a
board test) and, later, MCS4-Twin.

Deutsch: [README.de.md](README.de.md)

## The studio: change an app and see it at once

```
factory.cmd studio                      all apps: open one, add one from another folder, begin a new one
factory.cmd studio smoketest            the app that comes with Target-XS
factory.cmd studio ..\my-app            your own app: its folder            (Linux, macOS: ./factory.sh studio ...)
```

![The studio: on the left a file of the app, on the right the app on four boards, with the bar just made orange](docs/studio.png)

It opens a page in your browser. You need no board, no cable and no development environment; the first start fetches a compiler (about 100 MB) into this folder.

- **On the right is the app itself**, not a picture of it. It runs on every board it fits, in true size to each other, and you can tap the screens.
- **On the left are the files it is made of**, with their folder and a line on what each is for. Click one and change it.
- **Save, and a few seconds later all boards show it.** The app starts again from its beginning.

To try it: open `main/page_smooth.c`, look for `{0xFF0000, "R"}`, make it `{0xFF8000, "O"}` and save. Tap the top of a board to get to page 2: the red bar is
orange, on all four. "Back to the start" undoes it.

**The layout is changed in `requires.yaml` alone.** Move a region, make it larger, take it away, bind it to a part of the board (`when: imu`), add a fixed text
(`show: "Hello"`): the code stays as it is, and the app is built. What does not go together any more is said in plain words, for example that the code still writes into
a region you have deleted, and where. The comments in the file say what each value means.

If you make a mistake in the code, the message of the compiler stands above the text and leads to the line; the last good app keeps running. Under each board you see whether the
layout is good to read there and which text is cut off. So one change is checked on four boards before you flash one.

**A new app** begins with three fields: a short name, the name on the screen, yours. The studio makes a folder with a small app that runs at once, a clock with a button.

**Many boards.** Four are shown, as unlike each other as possible. The button *Boards* opens the list of all, to search and to pick from. The boards you do not look at
are built after the others, so a mistake on one of them is said as well.

**Reading.** A `.md` of the app is shown the way it is meant to be read; *Text* leads to its source. The first page has the model, `docs/target-xs-model.md`, in the same way.

You can write in any other editor as well: the studio notices when a file is saved. The page is reachable from your PC only, touches nothing but the files of the app that is open and the folder of a new one, and is
gone after Ctrl+C. It needs Chrome or Edge from 137, Firefox from 153 or Safari from 27.

## Boards

See [docs/BOARDS.md](docs/BOARDS.md) (generated). Status P1V1R20:

| id | board | chip | display |
|---|---|---|---|
| `cyd2usb` | Cheap Yellow Display 2.8″, two USB sockets | ESP32 (WROOM-32), 4 MB, no PSRAM | 240 × 320 ILI9341, SPI, held across |
| `ws28b` | Waveshare ESP32-S3-Touch-LCD-2.8B | ESP32-S3, 16 MB flash, 8 MB PSRAM | 480 × 640 ST7701, RGB |
| `ws43b` | Waveshare ESP32-S3-Touch-LCD-4.3B | ESP32-S3, 16 MB / 8 MB | 800 × 480, RGB |
| `fnk0114b` | Freenove ESP32 Display 2.8″ FNK0114B | ESP32 (WROOM-32E), 4 MB, no PSRAM | 240 × 320 ST7789, SPI |
| `fnk0114s` | Freenove ESP32 Display 4.0″ FNK0114S | ESP32 (WROOM-32E), 4 MB, no PSRAM | 320 × 480 ST7796, SPI |

## Layout

```
catalog/capabilities.yaml     the capability names apps and boards share
catalog/options/              parts a user can add to a board, one file each (battery gauge, ...)
catalog/connectors.yaml       the plugs: what they are called, what fits what
catalog/properties.yaml       the quantities a board has (pixels, size, touch), with units
governance/                   an example governance: policies, internal standard, deviations, approved deviations, released board variants
catalog/timezones.json        the time zones of the world, made from the IANA database by tools/mktz.py
schema/app.schema.json        what an app manifest may contain (strict)
schema/option.schema.json     what the file of an added part may contain (strict)
schema/board.schema.json      what a board file may contain (strict)
apps/clock/                   the clock at the top of this page: 26 lines in all
apps/smoketest/               the Smoketest app: requires.yaml and main/, the example of how an app uses all this
prompt/                       the prompt for an AI that writes an app (English, German)
ui/fonts/                     the fonts of LVGL apps, with their measures
boards/esp32/devices/*.yaml   one file per ESP32 board (init/: register tables)
boards/esp32/planned/         boards that come next: notes with sources, nothing is built from them
boards/esp32/options/         finds added parts, keeps them as a profile on the board
boards/esp32/battery/         the lithium battery: voltage and tendency
boards/esp32/board/           the board layer: start, display, touch, sound, ...; its interface for apps is include/tgxs.h
boards/esp32/lvgl_port/       LVGL on the boards: tgxs_lvgl.h; texts, picture, light and sleep out of requires.yaml
boards/esp32/app/             the ESP-IDF project around any app
boards/esp32/probe/           the analyzer as a program for the RAM: looks at a board and writes nothing
boards/esp32/devguard/        the board check, shared by the analyzer and the apps
boards/esp32/timekeep/        the clock service: UTC in the RTC, local time by zone, battery judgement, settime
boards/esp32/analyzer/        the board analyzer (ESP-IDF), one image per chip target
tools/tgxs.py                 check, list, show, caps, match, app, options, release, gen, boards, target, docs
tools/resolve.py              the resolver: an app's design mapped to each board, with an ergonomic verdict
tools/studio.py               the files of an app beside the app itself, on every board: change, save, see; tools/live.py makes one page of it to pass on
tools/preview.py              the app's screen on every board as pictures, before anything is flashed
tools/factory.py              backup, list, verify, restore, analyze, flash, settime, options, recal, log, probe, marks, doctor, release (factory.cmd / factory.sh)
tools/mktz.py                 makes the time zone files from the IANA database
docs/settime.html             sets a board's clock from the browser (Web Serial)
docs/onboard.html             the first steps with a board in the browser, made by tools/onboard.py
web/, tools/mksite.py         the website: its first page in three languages, and what collects the site
.github/workflows/            pages.yml puts the website online, timezones.yml looks for new time zone rules
AI-DECLARATION.md             who did what: the author, and AI as a tool
tools/mkhero.py               makes docs/hero.png, the picture at the top, from the preview
tools/mkmodel.py              makes docs/target-xs-model.md; tools/lvgl.py fetches LVGL, tools/mkuifont.py makes ui/fonts
tools/sbom.py                 what an image is made of (SBOM); tools/sbom_report.py makes a page to look at from it
tools/boardbom.py             what a board is made of (boms/), and an image together with its board (Integration BOM)
build.sh                      builds an app (default: the Smoketest) and the analyzers
docs/BOARDS.md, HARDWARE.md   boards and their capabilities; the hardware directory (both generated)
docs/logo/                    the logo; its use: NOTICE.md
docs/target-xs-model.md       Target-XS for whoever writes an app without this repository; docs/target-xs-examples.md: complete apps (both generated)
firmware/                     the released images with SHA-256, write address, size report and SBOM, and the release list
tests/                        run_tests.sh: catalog, boards, apps, host and emulator tests
```

## A device file

Every value says where it comes from: `grade: vendor` (vendor documentation or examples), `measured` (seen
on our board) or `derived` (worked out, not yet confirmed). A board is `tested` once one of ours ran it.

Sections: `chip`, `i2c`, `expander`, `display` (`spi`, `rgb`, `setup`), `backlight`, `touch`, `sound`,
`led`, `sensors`, `storage` (TF card; `unknown` where not checked yet), `battery`, `rtc_battery`, `connectors` (the plugs),
`i2c_port` (can a user connect an I2C part, and which addresses are taken), `io` (digital inputs and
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

The Smoketest app requires display, backlight and touch; sound, LED, motion sensor, RTC and battery voltage are optional.

## The first steps in the browser

[docs/onboard.html](docs/onboard.html) needs nothing installed: Chrome or Edge on a computer, or Firefox from 151, from the [website](https://artkeller.github.io/Target-XS/docs/onboard.html) or from this PC with `factory.cmd
onboard`. It is a **preview**, for the boards with a classic ESP32: the Yellow Board (tested), both Freenove boards (not tried on the boards yet).

**Show it on your board.** Our small program goes into the RAM of the board and draws a picture. The flash is neither read out nor written. To recognise the board, the page asks the chip for its type and
looks at the pins. Your app stops meanwhile and starts again afterwards; what it has not saved is lost, as with any restart. With the proof ticked, the chip works out the checksum of its whole flash before and after.

**Get to know your board.** Picture, corners and colours: a person says what is to be seen, because on some boards no measurement tells which display is on them. Then the complete backup of the maker's software, which goes
to your PC and nowhere else; then an app; then the clock. Without a backup nothing is written. The MAC address of your board never leaves your browser.

**A board we do not know yet.** The page shows what it has measured: chip, flash, how the pins are wired. If you like, it prepares a message at GitHub with it; you read it there and send it yourself. We try to take the
board in as soon as we can. The MAC address and the serial number are not in it.

**The Yellow Board** is sold with one of two displays under the same name, and it does not say which. So the command line sends each one to the doctor first (`factory doctor`, `factory release`), and the page asks you to look. It is held
across: upright, its picture turns pale after a few degrees of tilt.

## Before flashing anything: the factory backup

A board comes with the vendor's firmware. It is read out completely before anything of ours is written.
Plug in one board with a data cable, then (Windows: `factory.cmd`, Linux/macOS: `./factory.sh`):

```
factory.cmd ports                       the serial ports; the board is marked "board?"
factory.cmd backup                      reads the one board found (several: add --port COM5)
factory.cmd list                        the backups; "ok" = complete and its SHA-256 matches; in brackets the app that starts in it
factory.cmd verify                      the newest backup: what is inside, and region by region against the board
factory.cmd analyze                     flashes the board analyzer: which board is this? sets its clock and time zone
factory.cmd probe                       which board is this? writes nothing, needs no backup
factory.cmd flash                       analyze, then the Smoketest app for the board found
factory.cmd flash ws43b                 writes firmware/smoketest_ws43b_P1V1R20.bin directly, then reports the app's board check
                                        (both refused without a backup of this board)
factory.cmd flash --app ..\my-app       the same for another app, built with build.sh --app
factory.cmd settime                     sets the board's clock from this PC and says how it was found; flashes nothing, needs
                                        no backup (firmware P1V1R7 or newer on the board); --zone Asia/Tokyo: the
                                        board keeps this zone, even if another PC sets the clock; --zone auto: it follows
                                        the PC's zone again
factory.cmd options                     looks for parts you added to the board and keeps the result there; flashes nothing,
                                        needs no backup (firmware P1V1R8 or newer on the board)
factory.cmd recal                       erases the board's NVS (touch calibration and time zone are kept there), after
                                        typing RECAL; the board restarts and calibrates again. Only on a board whose
                                        file says it calibrates (the Freenove boards); the running app names the board
factory.cmd restore                     the backup of the attached board, after typing the last 4 MAC digits; of several it asks which
factory.cmd log                         the board's serial log, without a reset (Ctrl+C ends);
                                        with --reset the board restarts and the log begins at its boot
```

The first start in a folder makes the Python environment and says what it does, step by step: the Python it
found (3.10 or newer, Windows x64 or ARM64; no C compiler needed), where the environment goes (`_local/venv`),
and each package as it is loaded from the internet (a minute or two). pip's download cache goes to
`_local/pip-cache`, not to AppData. Each release unzipped into a new folder loads them again. If you want to
keep the environment between releases, say where: `set TGXS_ENV=D:\tools\tgxs-env` (Linux: `export
TGXS_ENV=...`); the environment then goes to `<folder>\tgxs-venv` and a later release uses it again as long as
`tools/requirements.txt` is the same. Without TGXS_ENV nothing is kept outside the release folder.

How much the tools say: `-q` only errors and the exit code (questions are still asked), nothing: one line per
step and the result, `-v` also everything pip and esptool say. `TGXS_VERBOSITY=quiet|normal|verbose` sets it for
a chain, `-q`/`-v` win. `build.sh` takes the same switches (`-v`: the ESP-IDF output on the screen as well as in
its log files).

If a board does not answer: hold BOOT, press RESET, release BOOT, run again. If the port is in use, close the
serial monitor or browser tab that holds it.

**Flashing keeps the NVS.** `flash` and `analyze` write the image without the data partitions (NVS, PHY data)
that the board already has at the same place and size, so a touch calibration stays over an update and over
the analyzer. On the first flash over the factory firmware (another partition table) the image is written
whole and the NVS starts empty. To calibrate again on purpose: `factory recal`, or a finger on the screen while
the board starts.

`verify` answers "is this backup right?" in three steps: the file's SHA-256 is the one written at backup time;
the content is what ESP-IDF writes (bootloader with its checksum and SHA-256, partition table with its MD5,
each app image with its checksum and SHA-256, the app's name and version); with the board attached, the chip
computes the MD5 of each region of its flash and the tool compares it with the file. No flash data travels for
this, so it takes seconds even where reading is slow. Regions the firmware writes while it runs (NVS, PHY data,
file systems) may differ after the board has been reset; they are named, not failed. A difference in the
bootloader, the partition table, an app or outside the partitions fails.

## The resolver: design, board and ergonomics

An app gives its **basic design on an abstract screen** (`design:` in `requires.yaml`): its proportions (a
grid), the aspect it accepts, how it scales, its font, the rows above and below, the **flexible area** that is
negotiated (at least a share of the height; greedy or not) and which rows yield first when it is short. The
app does not know the size of the real panel.

`tools/resolve.py` maps the design to each board - aspect, scale, rows, flexible area, rows yielding by rank -
and judges the result: the height of a capital as visual angle at the viewing distance, touch targets in
millimetres by where they sit, and whether each line fits the width. Verdict per element: ok, warn (below the
recommendation), fail (below the minimum), each with a proposal that has a stable id
(`<board>/<element>/<proposal>`). In mode `report` the layout is built as designed and the verdict is
reported; `enforce` would build the proposal. The result goes into `devapp.h`, and the app draws from it.

### Governance

The values the resolver judges by, and the decisions about them, are in `governance/`:

```
governance/
├── policies/ergonomics-governance.md                     purpose, levels, the process of an approved deviation
├── standards/ergonomics/
│   ├── internal-ergonomics-standard.md                    the values the house adopts or sets (handheld: 300 mm)
│   └── deviations/
│       ├── iso-9241-303-deviations.md                     where the house departs from a standard, and why
│       └── wcag-2.2-deviations.md
└── exceptions/approved-deviations/
    └── smoketest-<board>-<element>.md                     one element of one app below the standard, on purpose
```

Each file is Markdown with a YAML header: the values for the resolver on top, the reasons for people below.
The standards themselves are cited, not copied. An approved deviation names the proposal it rejects, the
value it accepts (frozen), the reason, the name and the date. The resolver reports a covered element as
`approved`; the deviation lapses when the element gets worse than its frozen value, and the finding is open
again. Findings without a decision stay open: in the report, in the release list and in the start line of the
device (`layout: ... approved deviations, ... open`).

**The governance in this repository is an example**: the values and decisions of the author for his boards.
Anyone may change it or bring their own folder of the same structure:

```
python tools/resolve.py smoketest --governance <folder>
TGXS_GOVERNANCE=<folder> ./build.sh --all
```

Whoever builds a product with Target-XS is responsible for the values they choose.

```
python tools/resolve.py smoketest              the report for every board
python tools/preview.py smoketest              pictures per board, a true-size sheet, the report (docs/preview/)
```

**The copyright line** is set in micro type in every app: one line, the smallest font with capitals of 1.15 mm or more, so it looks the same on every
board. It is below the legibility minimum on purpose; the deviation is approved for all apps and boards, permanently
(`governance/exceptions/approved-deviations/all-copyright-micro.md`). A region named `copyright` gets it by itself.

See [docs/preview/smoketest_report.md](docs/preview/smoketest_report.md) for the current result.

## The board analyzer

Which image fits a board is decided on the board, not by its name: the analyzer (`firmware/analyzer_esp32_*.bin`,
`firmware/analyzer_esp32s3_*.bin`, one per chip target) holds the guards of every ESP32 board of Target-XS for its
chip and runs them with the same code as the Smoketest app (`boards/esp32/devguard`): chip and memory, pull-ups read with
the internal pull-down on, I2C devices that must answer with their identity, the display controller's identity.
Nothing else is driven. It reports each board as passed or failed with the reason, and the result: one board,
none, or several (then their guards need telling apart in `boards/esp32/devices/`). Then the analyzer sets the
clock of the board found (see below), so the app that follows starts with the right time. `factory flash` without an id runs the analyzer and then flashes the Smoketest
app of the board found. A board that fits none stays with the analyzer, which drives nothing; `restore` brings
the factory firmware back.

A backup is `backups/<chip>_<mac>_<UTC>.bin` with `.json` (chip, MAC, flash size, features, SHA-256, time,
tool versions) and `.sha256`. Reading writes nothing to the board. Nothing here reads, burns or changes
eFuses, and nothing needs Secure Boot. The tools stay in this folder (`_local/`, `backups/`; elsewhere only
the folder you name in TGXS_ENV): no autostart, no sudo; the serial port is open only while a command runs. `factory.cmd` asks before it
installs Python with winget.

### The fingerprint of a board

The guard asks whether the parts we expect are there. That does not notice a later revision, or another product that happens to have
the same parts. So the analyzer also writes down what it can measure without driving anything, used by an app or not:

- every pin: held up or down from outside, or open;
- every I2C address on the board's bus: the ones that answer, and by that the ones that do not;
- identity registers of known parts, the display controller's ID registers, chip revision and package, flash and PSRAM;
- from the PC: the USB chip; from the oldest backup: the partition table and the app that came with the board.

"Not there" and "not looked at" are two results: pins of flash, PSRAM and console are not touched, pins that no board of ours may drive are
not even pulled up, and the addresses the CH422G on `ws43b` takes as commands are never addressed. A board that fits none is recorded as well, with the
buses of known and planned boards that are pulled up on it.

Each `analyze` (and each `flash` without a board id) keeps one file in `backups/fingerprints/`; `factory.cmd marks` compares all of them. The file does
not contain the MAC, its name does.

### The probe: the same without writing anything

`factory.cmd probe` finds out which board it is without a backup and without flashing. The analyzer runs as a program in the RAM of the chip, loaded through
its boot loader; it has no driver for the flash. After a reset the board runs its own firmware again, unchanged.

It goes in two steps. First it only looks: each pin with the weak pulls of the chip, chip, flash and PSRAM. Only when the pins fit a board we know does it
load again and ask that board's parts. On any other board nothing is addressed, because some parts take an address on the bus as a command, and
something may be connected that switches. With nothing connected you can go on:

```
factory.cmd probe                       which board is this? writes nothing, needs no backup
factory.cmd probe --board ws28b         runs the board check of ws28b, whatever the pins say
factory.cmd probe --ask                 asks around on the I2C buses that can be seen
```

It keeps the same fingerprint file as `analyze`. What only the analyzer does: set the clock and look for parts you added.

### Known, to the doctor, or foreign

The fingerprint is compared with the released variants of the board (`governance/variants/`):

- **known:** apps are flashed;
- **to the doctor:** the board check passes, but something differs from every released variant. No app is flashed;
- **foreign:** none of our boards. No app is flashed; it needs a board file.

```
factory.cmd doctor                      every device seen; in what it differs, and what to do next
factory.cmd release CD24                lets one device go, named by the end of its MAC; asks for a name and your reason
factory.cmd release CD24 --for-all      when the Smoketest runs well there: a file in governance/variants, for all of its kind
```

Nothing unknown is accepted by itself. Other wiring, panel or memory speaks for a board of its own, another flash maker or sensor for a variant; you
decide. Two kinds of marks are recorded but not judged: the address and interrupt line of a touch controller, which depend on what ran before, and
analog pins. Analyze with nothing plugged in. The rules: [governance/policies/board-variants.md](governance/policies/board-variants.md).
`tgxs.py check` makes sure that no board and no variant can be taken for another.

## The clock

**The RTC holds UTC. Local time is worked out from the time zone each time it is shown**, so daylight saving time
follows by itself, on every board and anywhere in the world. A clock that an earlier release set to local time is
rewritten to UTC at the first start.

**The time zones** are the IANA database, 598 names (`Europe/Berlin`, `Asia/Kathmandu`, ...), made by
`tools/mktz.py` into `catalog/timezones.json`, the boards' tables and the web page; no rule is typed in by hand.
Zones whose changes follow no rule (Cuba, Gaza, Hebron) carry them one by one. A workflow looks for a new IANA
release every week, compares every zone with the reference and opens a pull request (once per repository: allow
GitHub Actions to create pull requests). A board with older firmware takes a newer rule from the PC with `settime`.

**Setting it.** USB brings no time by itself: something on the PC has to send it. `factory settime` does, and
`analyze`, `flash` and `log` do it on the way; without anything installed, `docs/settime.html` does it from Chrome or
Edge, opened from a web server (GitHub Pages). Nothing runs in the background and the port is free again
afterwards. `settime` first says how the clock was found:

| it says | it means |
|---|---|
| the RTC had stopped | never set, or without power: no battery, an empty one, no contact |
| ahead or behind by whole hours | set as local time, or from a clock in another zone |
| ahead or behind by seconds or minutes | the drift of the crystal since it was last set |

The PC's zone is taken, unless the board keeps one of its own (`--zone Asia/Tokyo`); `--zone auto` lets it follow the PC's zone again. A board without an RTC (Yellow Board, Freenove) keeps the
time until its next restart. A board whose time is lost says so instead of showing a wrong one.

**The RTC battery.** No board here has a pin that measures it. The firmware judges it by its effect: *missing or
empty* when a clock that had been set lost its time, *ok* when it went on while the board was without power. While
the board runs, the service writes the time into the RTC's unused alarm registers every 10 s; the gap at the next
start is the time off. It counts from 5 minutes on (charge left in capacitors can carry the clock for a while) where the
board can tell that the power was gone (2.8B: its expander is back at its power-on values), else from one hour on
(4.3B). There, a board that ran other firmware for longer than that can be taken for one that was off.
The 2.8B has a plug for a rechargeable cell, the 4.3B a holder; which cell, and what to mind, is in
[docs/HARDWARE.md](docs/HARDWARE.md).

An app uses all this through `boards/esp32/timekeep` (`tk_start()`, `tk_local_text()`, `tk_battery()`).

## Added parts and the battery

**Added parts.** A battery gauge on the I2C port is not part of a board, but any board with a free I2C port can get
one. `catalog/options/` describes such parts, each board file says whether its I2C can be reached and which addresses
are taken. From both, `tgxs.py options` tells where a part fits - before anything is plugged in.

The analyzer looks for them, by three rules: never at an address the board uses itself (on the 4.3B the port extender
fills 0x20-0x27 and 0x30-0x3F, and a transfer there could switch its outputs); it only reads the part's identity;
once. The result is kept on the board as a profile, and an app reads that instead of searching the bus. Plugged
something in later: `factory options`.

| it says | it means |
|---|---|
| found at 0x36 | the identity is right; apps use it from now on |
| no answer | not there, or - a gauge is supplied by the battery - no battery connected |
| something else answers | another part sits at that address |
| not possible | its addresses are taken on this board, or the board has no I2C a user can reach |

First entry: the MAX17048 (Adafruit 5580). **Untested**: its driver has only met a stand-in so far.

**The battery.** The Smoketest shows it in the RTC line, two of every eight seconds, and writes it to the log every
5 s: `BAT 3.87 V discharging`, with a gauge `BAT 3.87 V 65% -8.3%/h`. On the 2.8B it needs nothing added (GPIO4 behind
200 / 100 kOhm); a gauge goes first where there is one. The tendency (charging, steady, discharging) is a line through
the last ten minutes and is said after three at the earliest, only when it is clearly more than the noise. Below
3.7 V, with a falling line, a rough time left follows; above that a lithium cell's voltage says too little about it. To know: a changed load (screen on
or off) moves the voltage too and can look like a tendency for some minutes; and with nothing plugged in, the charger
may hold its output near 4.2 V, which looks like a full battery.

## Your own app, by hand or with an AI

An app is a folder of its own - and a repository of its own - with `requires.yaml` and its C or C++ sources in `main/`. No build files, no pins, no
sizes: the manifest says what the app needs and how its screen is arranged, in percent; Target-XS brings the rest.

| what | where |
|---|---|
| the whole description: rules, manifest, design, fonts, interfaces, a small complete app | [docs/target-xs-model.md](docs/target-xs-model.md) |
| the interface of the board, with or without LVGL | `boards/esp32/board/include/tgxs.h`, `boards/esp32/lvgl_port/include/tgxs_lvgl.h` |
| the prompt for an AI: a fixed frame, and a part for your app | [prompt/app-prompt.md](prompt/app-prompt.md), [Deutsch](prompt/app-prompt.de.md) |

**With an AI:** copy the prompt, fill in part B, attach `docs/target-xs-model.md`. The AI first answers with a concept; after "go" it delivers the
files. Put them into a folder beside this one, then:

```
./factory.sh fits ../my-app                  which boards it fits, its layout and verdict on each
./factory.sh studio ../my-app                its files beside the app itself, running on every board: change, save, see
./factory.sh preview ../my-app               the same as pictures, with a report: look before you flash
./build.sh --app ../my-app --all             the images, into ../my-app/firmware
./factory.sh flash --app ../my-app           finds out the board and flashes the image for it
```

and give what they say back to the AI. `studio` and, on Windows, `preview` fetch their compiler once (about 100 MB); on Linux `preview` uses gcc. All the tools
need goes into `_local/`, nothing is installed.

**[The studio](#the-studio-change-an-app-and-see-it-at-once)** shows it on every board while you write. `./factory.sh live ../my-app` makes one file of it that opens
offline, to pass on or to put on a website.

The app is C with an endless loop, as on the board. Where it waits (`tgxs_wait()`, or inside `tgxs_lvgl_run()`), it yields to the browser and goes on at the
same place in the next frame. It shows the screen and what a finger does, not the speed of a board and not its other parts.

**What an app can use besides LVGL:** sources shared with another program (`sources: [../core]`), one worker task beside the screen
with rings to hand data over (`tgxs_worker.h`), sound patterns that never wait (`snd_pattern`), several fingers (`touch_points`), a filter for the
first touch of a dark screen, QR codes, images as C arrays, and 3 MB (Freenove) or 6 MB (Waveshare) for the image. `tgxs_mem()` says what is free.

**For larger apps:** a field of keys (`keys: {cols: 4, rows: 5}`) in which every key is judged as a touch target; running text (`flow`) that
scrolls under one finger, with zoom steps from the ergonomic minimum up; fonts of the app's own (`fonts:`, made by `tools/mkuifont.py --own`);
and approved deviations that belong to one app, in `approved-deviations/` beside its manifest.

**What an app takes:** every build writes a report beside the image, `firmware/<app>_<board>_<version>.size.md`: flash by part and font, fixed memory,
stacks. LVGL's signs (`LV_SYMBOL_...`) are linked only when the app draws any (`signs:` in the manifest says so where the sources do not show it). The stacks
are set from measurement (`boards/esp32/app/stacks.yaml`: the highest use on any board plus half, at least 2 KB more); an app that needs more asks for it
with `stack: 10240`.

**LVGL.** An app with `ui: lvgl` gets LVGL 9.4.0, fetched once from GitHub into `_local/` and checked against its commit. Layout regions carry
the longest text they will show; the resolver takes the largest font it fits in and judges legibility and touch targets on each board.

A project that only wants the board data (MCS4-Twin) generates it from its own manifest, as before:

```
python tools/tgxs.py gen ws28b out/gen --manifest ../mcs4-twin/esp32/requires.yaml
```

Board-side settings of an app (such as the MCS4 layout) stay in the board file under `apps:`; a board file never states a requirement. Pin the
version of Target-XS an app builds against, so board data does not change underneath it. A board layer for another platform (RP2040,
Raspberry Pi, ...) sits beside `boards/esp32/` and uses the same catalog and schema: then one manifest serves every platform.

## The Smoketest app

One program for every board, built from the board's file. It shows that the board is what its file says and
that each part moves. It has two pages with the same content: page 1 is drawn directly, in blocks; page 2 is drawn with LVGL
and shows how smooth it can look. **A tap on the top changes the page.**

- board check first; if it fails, nothing is driven and the reason is written to the serial console;
- colour bars with their names, board name, Target-XS version and test status, a marker in each corner
  (red top left, green top right, blue bottom left, white bottom right);
- a dot that follows the finger, with its coordinates; resistive panels (Freenove) ask for the four corners
  once, the calibration is kept in NVS, also over an update (finger on the screen at start, or `factory recal`:
  calibrate again);
- backlight ramp at start (on/off backlights blink three times), the RGB LED cycling, a beep at start and on
  each touch - each only where it is built in, and the beep where the device file has sound on;
- one line for the motion sensor and one for the RTC, each only where it is built in. The RTC line is local time;
  `RTC --:--:-- factory settime` in orange says that the clock must be set, and every eight seconds the line says
  for two seconds whether the RTC battery holds, as soon as that is known, and for two the battery voltage, where
  something measures it;
- the copyright line bottom left.

The app itself is about 400 lines, half of them for the two pages; everything about boards is below `tgxs.h`. On the serial console it reports the built-in parts with their state and grade (`features: ...; left out:
...`) and how much of its stack was never used, at start and every 5 s.

## Building

The released images are in `firmware/` (`smoketest_<id>_P1V1R20.bin`, `.sha256`, `.json` with the write address:
0x0 for the ESP32-S3, 0x1000 for the ESP32). They are built with ESP-IDF 5.5.6 on Linux. To build yourself
(Linux, or WSL on Windows; there is no build.cmd yet):

```
./build.sh ws43b       or   ./build.sh --all                      the Smoketest (--all: the analyzers and the other apps as well)
./build.sh --app ../my-app ws43b   or   ./build.sh --app ../my-app --all
```

`build.sh` takes ESP-IDF from `idf.py` on the PATH, else from `IDF_PATH`, else from its own copy in `_local/`.
Without any of these it installs ESP-IDF 5.5.6 itself, once, into `_local/esp-idf` with its tools in
`_local/esp-tools`, and says what it does (git, python3 with venv, the library libusb-1.0 and the internet needed; no sudo, nothing
outside this folder; a few GB). Its Python environment for the tools comes from `factory.sh`, made if missing.
Another ESP-IDF version builds too, with a warning: its images are not byte for byte the released ones.

**On Windows** it runs in WSL. Once, in Ubuntu (type `wsl`): `sudo apt install git python3 python3-venv libusb-1.0-0`. The folder may be the one you use on Windows, as
`/mnt/c/Users/...`; each system keeps its own Python environment there. It is faster in the home folder of Ubuntu. When `factory flash` finds no image for your app,
it prints the two lines to type.

The build writes `out/<id>/` in the folder of the app and the image to `firmware/`, which `factory flash` writes - here for the
Smoketest, in its own folder for any other app. A board the app does not fit is skipped with the reason; `--all` also writes the
release list `firmware/release_smoketest_<version>.json` (built boards with SHA-256, skipped ones with the reason). A self-built image is your own version: see NOTICE.md for name
and version of modified builds. Images are used at your own risk.

### What an image is made of

Every image has its software bill of materials beside it, `<image>.cdx.json` (CycloneDX 1.6, with the properties of the German BSI guideline TR-03183-2), and the
released ones a page to look at, `<image>.sbom.html` (CycloneDX Sunshine; one file, opens offline).

It is not a list of what might be in there. The linker says which object files really are in the image, the compiler from which source each was made, and
the source under which licence it stands. Each part says how many bytes of it were kept (`tgxs:bytes`). A ready-made library nobody has described stops the build.

- The time stamp is the release date, so the same sources give the same SBOM.
- Vulnerabilities are not in it. They change, the image does not. The page counts them, and its zeros mean "not looked up".
- The chip, its ROM and the other parts on the board are not in it. They belong to the board, not to the image: see below.
- For an app of your own: the licence comes from the `SPDX-License-Identifier` line in its sources. Without one the SBOM says "not stated".

The SBOM files may be used by anybody for anything (CC0 1.0). `build.sh` writes the SBOM with each image, and `--all` also the pages:

```
python tools/sbom_report.py ../my-app/firmware/<image>.cdx.json
```

### What a board is made of

[docs/BOMS.md](docs/BOMS.md) lists the parts of each board; `boms/*.cdx.json` is the same for programs. The list starts from what a real board answered: its chip and
revision, its flash, the display and touch controllers, the addresses on its I2C bus. The vendor's schematic adds the parts that cannot be asked. Each part says
which of the two it was. That can differ: the schematic of the Waveshare 2.8B names a Winbond flash, our board has one by XMC.

The **Integration BOM** puts the two together: `<image>.<variant>.integration.cdx.json` beside each image of an app says which image runs on which board, names the
SBOM and the board BOM by number and SHA-256, and says for every part whether this image uses it. A note about a CAN transceiver matters less where no program talks to it.

- No list of a board is complete, and the file says so: resistors, plugs and the glass of the panel are missing.
- Nothing in it tells your board from another of its kind: no MAC address, no serial number.
- Vulnerabilities are in none of the three. They belong into a VEX document, which can point to each part by its BOM-Link.

## What is tested (P1V1R20)

- P1V1R20 on the Yellow Board (2027-01-01, by hand, picture still upright): display test, backup, clock and Smoketest, calibration, LED, setting the clock, all from the browser. Reading ran at 230,400 baud to about the middle and then
  more slowly: the page steps down by itself. **Open, on the boards:** the picture across, the touch that wakes, "show it on your board", the page with both Freenove boards.
- P1V1R20, in the tests: the onboarding page in Chrome against an emulated ESP32: every answer, a wrong board, a cable pulled, a damaged piece of a picture; "show it on your board" leaves every byte of the flash as it was, and the boot loader
  gets no command that reads or writes it. A board held across shows the picture the right way round with every mirroring. The clock page stands still when dragged, on all five boards.
- P1V1R20: the website (`tests/test_site.py`): every link, the 26 lines against the clock's own files, the clock running on five boards in three languages, on a phone's width too. **Open:** online.
- P1V1R19: dimming, sleep and waking in the preview on all four boards (`tests/test_idle.py`): the touch that wakes presses nothing, an app can object and can be woken at a time.
  In QEMU the firmware goes to sleep as far as the emulator can follow; it does not know the chip's sleep. **Open, on the boards:** the sleep itself, and each way out of it: touch,
  moving, BOOT; above all the picture after it on the two boards with an RGB panel.
- P1V1R19: an app built with ESP-IDF 5.5.6 as its installer sets it up under WSL on Windows ARM64 (Ubuntu 26.04, Python 3.14; esptool 4, esp-idf-size 1), on a real PC and with stand-ins
  in `tests/test_buildtools.py`: the image is byte for byte that of the newer helpers.
- P1V1R19: `tests/test_clockapp.py`: what this page prints is what runs; every text of the clock stands out from its picture by at least 4.5 : 1 on all four boards.
- P1V1R18: `apps/smoketest/logo.png` on all four boards, scaled from 11 to 22 px. In the preview: the copyright line slides away after its time, the strip stays, a finger at the lower edge brings it back; board names of any length. The studio in
  Chrome: its first page, a new app, a `.md` with table, lists and links, 24 boards of which four are shown. **Open, on the boards:** how bright the LED is at `led: {max: 40}`,
  and the copyright line brought back by moving the ws28b.
- P1V1R17: `tests/test_cleaner.py`: the Smoketest changed in `requires.yaml` only (a region bound to a part, deleted, renamed, added) and compiled each time; 17
  mistakes, each with an understandable message in English and German; an app written with `#if` still builds. `docs/settime.html` in Chrome with a stand-in for the board.
- P1V1R16 on the boards (2026-12-30): the studio with its files on Windows ARM64; `factory options` names board and port on the Freenove 4.0" and the 4.3B.
- P1V1R16: the studio with its files, in Chrome: change, save, an error and its line, back to the start; it writes nothing outside the app, and nothing for another
  site's page.
- P1V1R16: board BOMs and Integration BOMs against the CycloneDX 1.6 schema; every link between them holds by number and SHA-256; a board that answers differently
  gives another list. The I2C of the Freenove 4.0" with a stand-in for the gauge. **Open:** a real part on its plug P4.
- P1V1R15 on the boards (2026-12-29): the live page; the studio on Windows ARM64, a file changed and changed back; the verdict of `factory flash` on a Freenove; the probe.

- P1V1R15: the live preview in Chrome 159, all four boards at once: both pages of the Smoketest, the tap on the top, the dot under the finger; a C++ app with
  a worker; the studio with a file saved, a typing error and its repair. Made with Python for Windows (x64, under Wine) the programs in the page are byte for
  byte the same as on Linux. In QEMU: the probe for the ESP32-S3 without a serial bridge says nothing on the UART; a word from the
  PC while the app is starting does not stop it.
- P1V1R14 on the boards (2026-12-28): the image for the ws28b, flashed to a ws43b on purpose, stops at the board check ("GPIO 15 not pulled up") and drives
  nothing; the right image brings the board back. Smoketest with the smaller stack on ws43b and fnk0114s, 3120 and 4736 of 7168 bytes never used; the sound
  task measured for the first time, 580 of 3072 bytes used; the analyzer with its corrected reading. The preview ran on Windows ARM64.
- P1V1R14: the SBOM of all eight images against the CycloneDX 1.6 schema; in the tests, each belongs to the image beside it, every part has version, supplier, licence and
  bytes, the parts add up to the program, and the pages load nothing from the internet. An SBOM of an app of one's own (C++, sources outside its folder) as well.
  The images themselves differ from P1V1R13 only in the version; nothing new to try on the boards.
- P1V1R13, in QEMU: the probe is loaded into the RAM of an emulated ESP32 and ESP32-S3, reports in all three ways of asking, and every byte of the flash is as
  before. In the tests: on all four boards the pins alone tell which board it is, cold and warm; one pin apart, and nothing is asked. On
  our four boards (2026-12-28): six probes, four of them over the ESP32-S3's own USB; every mark equals the analyzer's, all are recognised as the released variants, and after a reset
  each board ran its firmware from before. The analyzer also notes the reply to the other Freenove board's panel question; the probe asks only the board that fits.
- P1V1R12: 19 fingerprints of our four boards, recorded with P1V1R11 on 2026-12-28, are all recognised as the released variants, whether the
  Smoketest had run before or not. In the tests: another flash maker, pin, panel or part on the bus goes to the doctor; one device is released, then all of its
  kind; no board or variant can be taken for another; signs and stacks. The stack sizes come from the logs of the four boards of the same day.
- P1V1R11 runs on the boards (2026-12-28; running text and an app's own keys not tried there). In the tests: a field of keys is judged key by key and cut without gaps on all four boards; an app's own deviation covers its
  keys and lapses when they get smaller; the zoom steps of running text start at the minimum and hold the line length asked for; an app with keys, running text
  and a font of its own is drawn and operated in the preview, built for all four boards and run in QEMU. The analyzer records a fingerprint in QEMU, of a
  board it does not know. `list` finds backups whose MAC has letters.
- P1V1R10 runs on the boards (2026-12-27; several fingers at once not tried). In the tests: both pages of the Smoketest on all four boards, no element fails; the copyright line in micro type on every board
  (capitals 1.16 to 1.24 mm); the ring between the cores with two million items and a check for data races; a C++ app with a shared core, a
  worker, a QR code and an image, built for all four boards without warnings. In QEMU on a stand-in board: the Smoketest, an LVGL app and
  the C++ app start, run and answer `settime`; the worker counts on the second core.
- In the tests: the resolved layout of the Smoketest's page 1 equals, on all four boards, the layout the app computed before
  (scale, line height, bars, the row of each line); a row yields by rank when the bars get less than their
  share, a board is refused for an aspect outside the design's range or below its grid; the verdicts of the
  first result (below); the preview draws one picture per board with the app's own screen code.
- First result, from the stated diagonals at a provisional 400 mm: the Smoketest's capitals were 15.1-15.3'
  on the 2.8B and both Freenove boards (below the minimum of 16') and 20.1' on the 4.3B. 400 mm and 16' were
  synthetic values; the viewing distance is now decided at 300 mm (internal standard), where the capitals are
  20.2-20.4' and 26.8' (4.3B). Decided as approved deviations: the text below the recommendation of 22' on the
  2.8B and the Freenove boards (scale 3 and scale 2 rejected), the calibration corner marks of 3.5 mm where
  12 mm are asked for (68 and 69 px rejected). Open: on page 1 the board name is cut off on
  the 240- and 480-pixel-wide panels (page 2 breaks it into two lines); on page 2 some lines of the 2.8 inch boards are below the
  recommendation of 22', none below the minimum of 16'.
- In the tests: rejected proposals are reported by id; an element worse than its frozen value makes the
  deviation lapse; another governance folder judges by its own values; a folder without its policy is refused.

- In the emulator (QEMU): the first flash over a foreign flash writes the image whole; an update keeps the NVS
  and the PHY data byte for byte and writes the app; `recal` without RECAL erases nothing, with RECAL exactly the
  NVS partition; the analyzer and the Smoketest share their data partitions. On the boards: open.
- `recal` in the emulator: refused on a board nobody has named and on a ws43b (capacitive), done on an fnk0114b.
  `-q`, normal and `-v` against the emulator: 1, 4 and 35 lines for the same flash. `factory.cmd` itself is not
  tested here (no Windows); `factory.sh` and `build.sh` at all three levels on Linux.
- `build.sh` with no ESP-IDF on the machine: it installed ESP-IDF 5.5.6 into `_local/` and built the ws28b image
  byte for byte as released (Linux, 2026-12-26). The step for a missing cmake/ninja: their download tested, not a
  build on a machine without them.

Measured means: seen on our boards or in the emulator, on the date named; everything else is marked open.

- In the tests (every release): all four boards pass `tgxs.py check`; the catalog, the app schema and the
  board files agree; the Smoketest app fits all four boards, with the RTC built in only on the Waveshare boards
  and the motion sensor only on the 2.8B; a test board without touch (tests only) is skipped with "requires
  touch, board has none" and gets no image; a manifest kept outside this repository (`--manifest`) is decided
  the same way. The Smoketest sources hold no stand-in functions for missing parts. The images build without
  warnings and reproducibly (a clean unpack in another folder gives the same images byte for byte).
- In QEMU (emulated ESP32, flash as a file): backup byte for byte, list, flash refused without a backup and for
  the wrong chip, flash with the parts at their addresses, restore refused on a wrong confirmation and byte for
  byte on the right one; the ESP32 analyzer reports "none" without a panel; the Smoketest
  board check stops the app when no panel answers. Stack in QEMU: Smoketest after the board check 1952 bytes
  used, the analyzer 2080.
- On our boards (2026-12-25), each through `factory flash` (the analyzer found the board, then its Smoketest
  image was written), read with `factory log`:
  - (P1V1R1, before the clock service) the start report matches the static decision, every built-in part `ok` or `not readable`, none `no
    answer`; both Waveshare RTCs were set and read back;
  - stack while running, drawing directly: 2240 bytes used on the Freenove boards, 2432 on the 4.3B, 2456 on the 2.8B. With LVGL (P1V1R11,
    2026-12-28): 3424 and 3440 on the Freenove boards, 3656 on the 2.8B, 4240 on the 4.3B. The analyzer keeps 8192 until its own number on the S3
    boards is in;
  - 4.3B: picture, touch (GT911 "911" at 0x5D), on/off backlight, RTC. The panel reset is EXIO3 of the CH422G;
    held low, the picture stays black;
  - 2.8B: touch, sound, motion sensor and RTC answer; MCS4-Twin runs on this board as well;
  - Freenove 2.8″ FNK0114B: board check (panel identity 81 81 B3, programmed by the module maker instead of the
    ST7789 default 85 85 52), picture, corners, colours with RGB order (the vendor's set-up says BGR),
    calibration, touch, RGB LED;
  - Freenove 4.0″ FNK0114S: board check (ST7796 ID4 00 77 96), picture the right way round and colours right
    with BGR and mirrored columns; after the corner calibration the dot reaches every edge and the screen is
    fairly well controlled with stylus and fingernail; the corner taps need a firm press.
- Reading the flash: on our Windows ARM64 notebook reads fail at 460800 and 921600 baud ("Corrupt data"), with
  the board's CH340 and with the S3's own USB, on two USB ports, and also with the Linux driver under WSL.
  Writing at 921600 works. The backup steps down to 230400, which reads cleanly there. On a Linux PC a backup of
  the 2.8B ran without trouble; the cause on the notebook is open.
- The clock (P1V1R7), in the tests: all 598 zones, 27478 changes until 2099, by the boards' own code against Python's
  zoneinfo, each to the second; damaged and impossible lines refused; the RTC registers there and back to 2099;
  the battery judgement in 12 cases. In QEMU, the real service and the real `factory settime` with a stand-in for
  the RTC chip over four starts: never set, went on for two hours, lost its time, held local time. The web page
  against a stand-in board in Chromium. On the boards: open, above all the battery judgement (real cells, the
  300 s, the expander of the 2.8B) and the clock task's stack there.
- Apps (P1V1R9), in the tests: regions on all four boards (every longest text fits, overlaps and foreign characters refused), local time for
  20006 moments in 598 zones against Python's zoneinfo, the model document against its sources, the preview with a tap and a cut-off
  text. In QEMU, on a stand-in board without a panel to check: the Smoketest and an LVGL app start, run their loop and answer
  `settime`; on an ESP32 without PSRAM the LVGL test app leaves about 250 KB of memory free. The Smoketest's pictures are those of
  P1V1R8, except the version. **On the boards: open** - the Smoketest after its drivers moved, LVGL's drawing and touch, its speed.
- Added parts and the battery (P1V1R8), in the tests: on every board, no address the board uses is ever asked; the gauge
  found directly and behind a translator, a stranger at its address told apart; the tendency on 6000 simulated curves;
  the registers as values. In QEMU, the real code and the real `factory options` with a stand-in gauge over four
  starts: no search without a profile, found, kept over a restart, battery taken off. **On the boards: open** - the
  voltage of the 2.8B against a multimeter, the tendency with a real battery and a real load, a real MAX17048.
- Open: the analyzer's stack on the S3 boards (`factory analyze` prints `analyzer stack: ...`); the Smoketest
  stack during a new touch calibration on the Freenove boards (finger on the screen at start).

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
