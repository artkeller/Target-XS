# VERSION

| Field | Value |
|---|---|
| Version | **P1V1R20** (P1 = proof of concept, V1 = first version, R20 = its twenty-first release) |
| Magic | `TGXS-P1V1R20-20270102` |
| Project ID | `TGXS` |
| Organisation ID | `SECON-TC` |
| User ID | read from the login at runtime, not stored in the code |
| Date | 2027-01-02 |

(C) 2027 Thomas Walloschke, secon trust consult

## New in P1V1R20

**The fifth board, a website, and a picture on your own board without changing anything on it.**

- Board `cyd2usb`: the Cheap Yellow Display 2.8" with two USB sockets. It starts across, because its picture turns pale when it is tilted upright.
- Board files say how a board is held: `defaults: {orientation, turn}`, and from where its display can be read: `display: {view}`. Apps need nothing for it.
- `docs/onboard.html`: the first steps in the browser. Display test by a person, complete backup, first app, clock. A preview: Yellow Board tested, Freenove open.
- "Show it on your board": a picture from the RAM. The flash is neither read out nor written, and the chip can prove it.
- A board the page does not know yet: it shows what it has measured and prepares a message at GitHub, if its owner wants to give us these data. No MAC address, no serial number, and nothing is sent by the page.
- Website: `web/`, `tools/mksite.py`, `.github/workflows/pages.yml`. The clock runs on all five boards, and each of its 26 lines says what it does. English, German, Japanese.
- `AI-DECLARATION.md`: who did what. `LIMITATIONS.md`: what you can rely on, where it ends, and how testers can help.
- Waking: a touch controller with an interrupt line wakes the chip itself.
- Corrected: after the copyright line had stepped aside, the page of the clock could be dragged away, on the boards and in the browser. A page stands still now.
- Corrected: the clock was called "a program of three lines". It is 26 lines, 21 of design and 5 of C.
- The favicon is the green pixel alone. The picture at the top shows five boards.
- Under every table made from the board files stands that it is without guarantee.

## P1V1R19

**An app may have no code for its screen at all: the clock in `apps/clock` is a program of three lines.**

- `apps/clock`: time, day, a picture, made-up weather that says so. `README.md` prints both of its files in full, and a test compares them with what runs.
- `requires.yaml`, `background:` a PNG behind the page, cut around a point you choose, scaled for each board, and made darker behind a text only where the text needs it.
- `requires.yaml`, values that live in `show:` `{time}`, `{date}`, `{weekday}`, each with a form if wanted: `{time:HH:MM:SS}`, `{date:DD.MM.YYYY}`, `{weekday:de}`.
- `requires.yaml`, `demo:` a value nothing measures yet. The word *demo* stands behind it on the screen; an app cannot leave it out.
- `requires.yaml`, `idle:` the light goes down after a while (`dim:`), then the board sleeps (`sleep:`), and a touch, a movement or the BOOT key brings it back (`wake:`). The touch that wakes
  presses nothing. An app can object (`tgxs_stay_awake`) and be woken at a time (`tgxs_wake_at`). While a PC is on the chip's own USB the board stays dark and does not sleep.
- `tgxs_lvgl_run(NULL, NULL, 0)`: the page is what `requires.yaml` says of it.
- `build.sh` works with the helpers ESP-IDF's installer brings, whatever their version; before, it needed those of our own PC. It stops when an image cannot be put together,
  says at once that libusb is missing, and a second attempt keeps what is loaded.
- One folder may be used from Windows and WSL: each has its own Python environment and compiler there.
- `factory flash` without an image for the app says how to make it, with the lines to type.
- `build.sh --all` builds every app in `apps/`.
- Noted as boards to come: Waveshare ESP32-S3-Touch-AMOLED-1.43, the first round one, and ESP32-C6-Touch-LCD-1.47-M, the first with a RISC-V chip.

## P1V1R18

**The studio finds your apps, and nothing in `requires.yaml` is measured by hand any more.**

- Studio, first page: all apps of Target-XS and in folders beside it, one from any other folder, or a new one that runs at once (`tools/template/`).
- Studio, many boards: a list to search and to pick from instead of a row of buttons; four unlike ones to begin with, the others are built after them.
- Studio: a `.md` is shown the way it is meant to be read; the button for the folder says what happened, and the path can be copied.
- `requires.yaml`: `{board.name}`, `{board.id}`, `{board.status}`, `{version}`, `{app.name}`, `{app.version}`, `{copyright}` in `longest` and `show` are filled in for each
  board. A board with a longer name gets the font that fits.
- The copyright line may step aside: `away:` says after how many seconds, what stays in its place, and what brings it back: touch, a movement of the board, another page, a time.
  Meanwhile a small logo of the app can stand above the strip, or wander slowly from side to side. The line itself can stand left, in the middle or right.
- The LED has a brightness: `led_rgb()` takes 0 to 255 for each colour, in even steps for the eye; `led: {max: 40}` in `requires.yaml` is the app's wish, `max_duty` in the board file
  the limit that protects LED and supply. `led_set()` still switches on and off.
- `docs/target-xs-model.md` is half as long: the rules in short at the beginning, the checks at the end, one small complete app. The larger ones are in `docs/target-xs-examples.md`.
  The prompt asks an AI six questions about it before the first line of code.

## P1V1R17

**Change `requires.yaml`, and leave the code alone.**

- Between resolver and compiler stands the cleaner, `tools/cleaner.py`. It reads the code and changes none of it. A region that was deleted or renamed no longer stops
  the compiler: the app is built without it, and a sentence says which line of the code still uses it. In the studio in English and German.
- Apps need no `#if` any more. A part a board lacks does nothing, a region it lacks is empty and stays hidden. The Smoketest has none left; older apps still build.
- Simpler regions: `y` can be left out (a region stands below the one before it, `gap` sets it off), `h: rest` takes what is left, `show: "..."` is a fixed text
  without code. The Smoketest's `requires.yaml` says what each key and each odd value is for.
- Messages about the layout say by how much: how far a region reaches out, where two overlap, which side of a screen is too small.
- The studio shows its files in colours: YAML, C and C++, Markdown. No library was added for it.
- Setting the clock: the command, the web page and the documents use the same words. The board *keeps* a zone, or it *follows the PC's zone*. The page has a button for
  the way back, and says so when the board keeps another zone than the one chosen.
- Smoketest, page 1: a tap on the upper edge of the bars changed the page. The page used the place of the bars of page 2, 20 to 60 pixels further down. Each
  page now has its own; found on a board, tested on all four.
- Found by the new test: regions that touch exactly could count as overlapping, by a rounding in the last digit.

## P1V1R16

**What a board is made of: from what it answers, not only from its data sheet.**

- `boms/` and `docs/BOMS.md`: a bill of materials for each of the four boards (CycloneDX 1.6). Every part says how it is known: measured,
  from the vendor's schematic, or looked up. First find: the 2.8B's schematic names a Winbond flash, our board answers as one by XMC.
- `firmware/<image>.<variant>.integration.cdx.json`, the Integration BOM: which image on which board, both named by number and SHA-256, and
  which parts of the board the image uses or leaves alone. With a page to look at.
- The studio shows what it is about: on one side the folder and the files of the app, each with a line on what it is for, on the other the app on every board. Change
  a file there and save; an error leads to its line; each file can go back to the start. `factory studio` without a name opens the Smoketest.
- `factory options` first names the board and its I2C port. The Freenove 4.0" has one, plug P4: SDA GPIO32, SCL GPIO25. The board file did not
  know it, although the board's fingerprint already showed both lines held up.
- From the Freenove schematics, noted for later: the TF card slot of both boards, and the battery voltage on GPIO34.

## P1V1R15

**One app, four boards, in your browser.**

- `docs/live.html`: the Smoketest runs live on all four boards at once, from the same sources as the images. One file, opens offline.
- `factory studio <app>`: the same for your own app while you write it. Save a file and it is built again; errors, the verdict on the layout and cut-off texts
  stand on the page. `factory live <app>` makes one file of it.
- `factory preview` runs on Windows as well (x64 and ARM64) and fetches its compiler itself.
- `factory flash` gives its verdict as soon as the board has said it: it could miss a passed check, and waited 15 seconds for a failed one.
- The probe on an ESP32-S3 reports over its own USB only, unless a serial bridge is in between: GPIO 43 belongs to RS485 or CAN on the ws43b.
- What the PC sends while a board is still starting is dropped, so that the first word the clock hears is a whole one.
- Found on the way: a character in the first seconds makes the emulator (QEMU for ESP32) hang until its watchdog strikes. Its interrupt matrix
  leaves a raised line up when the program maps it anew; on the chip it falls. `tests/stress_start.py` shows it and keeps the two apart.
- The clock's task has 5 KB of stack: on a start that also writes the state of the RTC battery it used more than measured before.

## P1V1R14

**What is really in the image?**

- Every image has its software bill of materials (SBOM), CycloneDX 1.6 with the properties of BSI TR-03183-2: made from what the linker kept, not from a list of what is
  installed. Each part with version, licence and bytes; released images also have a page to look at (CycloneDX Sunshine, opens offline).
- A README for developers in 20 folders: what is here, how it works, how it connects, what to mind when changing something. `tgxs.py check` reports one that is missing,
  names a file that is gone, or leaves one out.
- The probe of P1V1R13 has passed on all four boards.

## P1V1R13

**Which board is this? Without writing a byte to it.**

- `factory probe`: the analyzer as a program in the RAM of the chip. No backup, no flashing; after a reset the board runs its own firmware again.
- It looks first and asks later: the parts of a board are addressed only when its pins fit a board we know, or when you say so (`--board`, `--ask`).
- One small image per chip (142 KB for the ESP32, 164 KB for the ESP32-S3), without a driver for the flash.
- The groundwork for a web page on which anybody can measure a board and pass the anonymous result on.

## P1V1R12

**Is this board one we know? And what does an app really take?**

- Three outcomes for a board: known, to the doctor, foreign. Only a known one gets an app. `factory doctor` says in what a device differs and what next,
  `factory release` lets it go: first the one device, then all of its kind, as a file in `governance/variants/`. The rules: `governance/policies/board-variants.md`.
- `tgxs.py check` holds every board and variant against every other: none can be taken for another.
- Fixed: the analyzer read the motion sensor's two registers at once and got the first one twice after a power cycle; now one by one.
- What depends on what ran before (address and interrupt line of the GT911) and analog pins are recorded, but no difference any more. Analog pins get 50 ms.
- LVGL's signs have fonts of their own, linked only when the app draws any. The Smoketest is 36 to 131 KB smaller.
- A report of what an app takes with every build: flash by part and font, fixed memory, stacks (`<image>.size.md`).
- Stacks from measurement on all four boards, by one rule: main task with LVGL 7168 bytes instead of 12288, without LVGL 5120 instead of 4096. An app can ask
  for more (`stack:`). A task that runs over its stack is stopped at that moment. The log says the sound task's stack.
- The copyright line may miss 1.15 mm by 0.05 mm, so that the 12 px font fits it on a 2 inch display.

## P1V1R11

**What a large app such as MCS4-Twin needs to look right, and the first step towards board variants.**

- `keys`: a field of keys in one region; every key is judged as a touch target. `tgxs_key()` gives the place of each.
- `flow`: running text that scrolls under one finger, with zoom steps; the smallest is at the ergonomic minimum.
- `fonts`: fonts of the app's own; `tools/mkuifont.py --own` makes them, a region asks for the family.
- An app may carry approved deviations of its own, for itself only.
- The analyzer records a board's fingerprint: every pin, every I2C address, identity registers, known board or not. It is collected in
  `backups/fingerprints/`, `factory marks` compares.
- `factory list` says which app starts in each backup. `factory restore` without a file asks which, where a board has several.
- Fixed: backups whose MAC contains the letters A-F were not found (`list`, `flash`, `verify`); a fault of P1V1R10.
- Noted as planned: M5Stack CoreS3-Lite v1B.

## P1V1R10

**Two pages, one micro type, and what a large app such as MCS4-Twin needs to run.**

- The Smoketest has two pages with the same content: page 1 drawn directly in blocks, page 2 with LVGL. A tap on the top changes the page.
- The copyright line is set in micro type in every app, about 1.2 mm on every board, approved for all apps permanently. A region
  named `copyright` gets it by itself.
- The README begins with a picture: one app on four boards. `tools/mkhero.py` makes it from the real output of the preview.
- C++ and `sources:`: a core outside `main/`, shared with another program. `tgxs_worker()`: one task beside the screen, with rings.
- `snd_pattern()`: sound patterns with flutter, played by a task; `snd_beep()` does not wait any more.
- `multitouch` with `touch_points()`; `tgxs_touch_filter()` for the first touch of a dark screen; `tgxs_mem()`; QR codes.
- Room for the app: 3 MB on the Freenove boards, 6 MB on the Waveshare boards. NVS and PHY data stay where they were, so an update keeps
  calibration and time zone. With PSRAM the code runs from there and no longer competes with the flash.
- Fixed: the resolver measured texts a little narrower than LVGL draws them, so a text at the limit could be cut off on the board.
- Fixed: a long text broke at the dot of "4.0"; now at blanks, hyphens, `_` and `/` only.
- Fixed: `factory list` took other files in `backups/` for backups.

## P1V1R9

**Target-XS for any app, with LVGL, and everything an AI needs to write one.**

- The board layer is out of the Smoketest: `boards/esp32/board` with one interface, `tgxs.h`. The Smoketest is now about 200 lines and the
  example of how to use it; what it shows is unchanged.
- An app is a folder with `requires.yaml` and `main/`, no build files. `build.sh --app`, `factory flash --app`, `factory fits` and
  `factory preview` with the folder.
- LVGL 9.4.0 for apps with `ui: lvgl` (`tgxs_lvgl.h`), fetched once and pinned to its commit.
- Design by regions: areas in percent, upright and wide; the resolver picks the largest font each text fits in, refuses overlaps, judges text and touch
  targets on every board. `ui/fonts`: Montserrat from 12 to 160 px, umlauts, digits of equal width.
- `tools/preview.py` runs an LVGL app unchanged on the PC: pictures per board, taps, a board without a time, cut-off texts.
- For apps: `tk_local()`, `tk_zone_time()`, `tgxs_load()`, `tgxs_save()`.
- `docs/target-xs-model.md`: all of this in one file, made from the sources. `prompt/`: the prompt template that goes with it, English and German.
- A build after a small change takes seconds: what has not changed is not generated anew.
- `tools/requirements.txt` has one more package on Linux (Pillow): the Python environment is made anew once.
- Fixed: `factory flash` named the boards it has images for wrongly when one was missing ("st_ws28b").

## P1V1R8

**The battery, parts a user adds, and a hardware directory.**

- The 2.8B's battery voltage: volts at once, after some minutes whether it charges, stays or discharges, a rough time
  left near the end. New capability in the Smoketest, `boards/esp32/battery`.
- Added parts (`catalog/options/`): the first is the MAX17048 battery gauge (Adafruit 5580), untested. The analyzer finds
  them - never at an address the board uses - and keeps the result on the board; apps use only that.
- `factory options`: the same later on, without flashing. `tgxs.py options`: which part fits which board.
- `docs/HARDWARE.md`: which plug, battery and part fits where, and the planned boards. Generated from the board files,
  `catalog/connectors.yaml`, `catalog/options/` and `boards/esp32/planned/`.
- Planned, notes only: the "Cheap Yellow Display" ESP32-2432S028R and the M5Stack CoreP4X.
- Board files: plugs with pitch and pin order, I2C reach and taken addresses, how the clock cells are charged. 4.3B
  corrected: the LEDs without a battery as seen on our board; the CR927 of the vendor's text is not rechargeable while
  the circuit charges it.
- `tgxs.py check` counts the battery input as a used pin and refuses a board file that forgets one of its own addresses.
- `factory options` needs this release flashed once.

## P1V1R7

**The clock: UTC in the RTC, time zones for the whole world, set from any PC, and an app that says when it is wrong.**

- The RTC holds UTC; local time and daylight saving time are worked out from the zone. Until now it held local time
  with a fixed offset, so a clock set in winter would have been an hour wrong from the end of March on, battery or
  not. Such a clock is rewritten to UTC at its first start.
- `catalog/timezones.json`: the IANA time zones (2026f, 598 names), made by `tools/mktz.py`, kept current by the
  workflow `timezones.yml`.
- `factory settime`: sets the clock of the board as it is - no flashing, no backup, no restart - and says how the
  clock was found. `--zone` fixes a zone on the board. `analyze`, `flash` and `log` set the clock on the way.
  `--utc` is gone (the RTC always holds UTC now; `--zone UTC` shows it).
- `docs/settime.html`: the same from the browser.
- `boards/esp32/timekeep`: the clock service, the same in the analyzer and in the apps.
- The Smoketest says itself that its clock must be set, and whether the RTC battery holds: judged by whether the
  clock went on while the board was off, as no board has a pin that measures it.
- Catalog: `rtc_battery` is new; the 2.8B now lists its battery voltage input (GPIO4, not read by an app yet).
- A board needs this release flashed once; from then on `settime` is enough.
- `tools/requirements.txt` has two more packages (tzlocal, tzdata): the Python environment is made anew once.

## P1V1R6

**How much the tools say, and a recal that knows the board.**

- Three levels for `factory.cmd`, `factory.sh`, `tools/factory.py` and `build.sh`: `-q` / `--quiet` only errors
  (on stderr) and the exit code, questions are still asked; nothing: one line per step and the result, as
  before; `-v` / `--verbose` also everything pip, esptool, git, the ESP-IDF installer and idf.py say, with their
  progress bars (`build.sh` otherwise keeps those in log files). `TGXS_VERBOSITY=quiet|normal|verbose` sets the
  level for a whole chain; `-q` / `-v` on the command line win. The answer of a command that asks something
  (`ports`, `list`, `log`) is printed at every level.
- `factory recal` erases only on a board that calibrates its touch: it asks the running app which board it is
  (its first line after a restart), else takes the board recorded at the last `analyze` or `flash`, and reads
  the board's file. A board without `touch.calibrate` (ws28b, ws43b: capacitive, GT911) is refused with the
  reason, a board nobody has named is refused with the hint to run `factory analyze`, and when the app and the
  record disagree nothing is erased. Until now `recal` erased the NVS of any board.

## P1V1R5


**Flashing keeps the calibration; the tools say what they do; build.sh brings its own ESP-IDF.**

- `factory flash` and `factory analyze` keep the NVS. Until now each flash wrote one merged image from the
  bootloader to the end of the app, and the gap between them (NVS at 0x9000, PHY data at 0xF000) went to the
  board as 0xFF: every flash erased the touch calibration. Now a data partition the board already has at the
  same place, of the same kind and size, is left as it is, and the rest of the image is written; the analyzer
  and the Smoketest have the same data partitions, so the calibration also stays over `flash` without an id.
  On the first flash over the factory firmware the image is still written whole and the NVS starts empty.
  Each flash says which of the two it did.
- `factory recal`: erases the board's NVS partition (found in the board's partition table), after typing RECAL,
  with a backup of the board only, and restarts it: a resistive board shows its calibration marks again.
  A finger on the screen at start still calibrates again as well.
- `factory.cmd` / `factory.sh`: the first start says what it does, in three steps (Python found, environment
  made, each package as it is loaded). pip's download cache goes to `_local/pip-cache` instead of AppData.
  Optional `TGXS_ENV=<folder>`: the environment goes to `<folder>/tgxs-venv` and a later release with the same
  `tools/requirements.txt` uses it again; without it nothing is kept outside the release folder.
  `factory.cmd` has Windows line ends (CRLF).
- `build.sh` installs ESP-IDF 5.5.6 itself into `_local/esp-idf` (tools in `_local/esp-tools`) when there is
  none (no `idf.py`, no `IDF_PATH`), and says what it does; another ESP-IDF version builds with a warning that
  its images are not byte for byte the released ones. Its Python environment comes from `factory.sh`, made if
  missing. There is no `build.cmd` yet.
- The Smoketest's warning about an unreadable NVS names `factory recal`.

## P1V1R4


**Governance: where the values come from, who may deviate, and how a deviation is recorded.**

- `governance/` replaces `catalog/ergonomics.yaml`, in the structure policies / standards / exceptions:
  `policies/ergonomics-governance.md` (purpose, levels, the process of an approved deviation),
  `standards/ergonomics/internal-ergonomics-standard.md` (the values the house adopts, with the standard and the
  secondary source, or sets itself, with name, date and reason), `standards/ergonomics/deviations/` (per standard,
  where the house knowingly departs: ISO 9241-303, WCAG 2.2) and `exceptions/approved-deviations/` (one element
  of one app below the standard, on purpose, with the frozen value). Markdown with a YAML header; the standards
  are cited, not copied. The whole folder is an example: `--governance <folder>` or `TGXS_GOVERNANCE` judges by
  another one.
- Viewing distance of the profile `handheld`: 300 mm, decided (Thomas Walloschke, 2026-12-26), no longer
  provisional.
- Approved deviations of the Smoketest (Thomas Walloschke, 2026-12-26): text below the recommendation on ws28b
  (scale 3 rejected) and on fnk0114b and fnk0114s (scale 2 rejected); the calibration corner marks of the
  Freenove boards (68 and 69 px rejected).
- The resolver: each proposal has a stable id (`<board>/<element>/<proposal>`), also where an element is only
  below the recommendation; an element an approved deviation covers is `approved`, its proposal `rejected` or
  `covered`; the deviation lapses when the element gets worse than its frozen value; the verdict is taken over the
  open findings only. The report names the governance it judged by.
- Where it is seen: the report and `docs/preview/smoketest_report.md`; the release list has per built board the
  verdict, the approved deviations and the open findings; `devapp.h` has `APP_ERGO_APPROVED`, `APP_ERGO_OPEN`,
  `APP_ERGO_GOVERNANCE`; the Smoketest logs one line at start: `layout: scale ..., verdict ..., ... approved
  deviations, ... open, judged by ...`.
- Open, not decided: the touch line and the board name cut off on the 240- and 480-pixel-wide panels.

## P1V1R3


**The resolver: an app's basic design, mapped to each board and judged by ergonomic minimums.**

- The app gives its basic design on an abstract screen (`design:` in its `requires.yaml`): proportions (a grid
  of 240 x 320 for the Smoketest), the aspect it accepts, how it scales (whole steps), its font with the height
  of its capitals, the rows above and below, the flexible area to negotiate (the colour bars: at least a share
  of the height, greedy or not) and which rows yield first when it is short (`rank`). It does not know the
  size of the real panel.
- The board gives its properties (`catalog/properties.yaml`): pixels, the visible diagonal (new in the board
  files, `display.size`, from the vendor's product name, grade vendor), pixels per inch and pixel size derived
  from them, how the touch senses (`touch.sense`: capacitive or resistive, how many points).
- `catalog/ergonomics.yaml` holds the minimums a person needs, each with its source or marked provisional:
  text by the height of a capital as visual angle at the viewing distance (minimum 16', recommended 22'),
  touch targets in millimetres by place (centre 7, edge 9, corner 12). Provisional: the viewing distance
  (400 mm) and the allowance for resistive touch.
- `tools/resolve.py` maps design to board in a fixed order (features, aspect, scale, rows, the flexible area,
  rows yielding by rank) and gives each element a verdict: ok, warn (below the recommendation), fail (below
  the minimum), plus lines that do not fit the width, with a proposal where something fails. Mode `report`:
  the layout is built as designed and judged; `enforce` would build the proposal (not chosen yet).
- `tgxs.py gen --app` writes the resolved layout into `devapp.h` (scale, line height, the bars, the row of
  each line); the Smoketest draws from it (`screen.c`) and decides nothing about its layout any more. On all
  four boards the resolved layout is the one the app computed before, number for number (tested).
- `tools/preview.py`: the app's own screen code built for the PC; one picture per board in its pixels, a
  calibration picture for resistive panels, a sheet of all boards at true size on a millimetre grid, and the
  report (`docs/preview/`).
- First result (report, at 400 mm): the Smoketest's capitals are 15.1-15.3' on the 2.8B and both Freenove
  boards (fail) and 20.1' on the 4.3B (warn); the corner marks of the calibration are 3.5 mm where 12 mm are
  recommended (fail); on the 240- and 480-pixel-wide panels the touch line and the board name are cut off.
  Nothing is changed on that account yet: the decision follows the first look.

## P1V1R2: the first public release

**Capability-based board support, with the ESP32 board layer and four boards.**

- **Catalog and schemas** (platform-neutral): `catalog/capabilities.yaml` names what a board can offer
  (display, backlight, dimmable backlight, touch, sound, LED, motion sensor, RTC, PSRAM, memory card,
  battery measurement, digital inputs and outputs, CAN, RS485). `schema/app.schema.json` is the format of an
  app's manifest, `schema/board.schema.json` the format of a board file. The tests check that catalog and
  schema name the same capabilities, and that the catalog names no chip, part or pin.
- **Apps**: an app states in `requires.yaml` what it `requires` and what it can use as `optional`, here or in
  its own repository (`--manifest`). `tools/tgxs.py` decides per board: a board that lacks a requirement is
  skipped with the reason and has no image in the release list (`firmware/release_<app>_<version>.json`); an
  optional capability the board lacks is not built in at all (no code, no stand-in, no screen line).
- **ESP32 board layer** (`boards/esp32/`): board files for Waveshare ESP32-S3-Touch-LCD-2.8B and -4.3B and
  Freenove FNK0114B (2.8″) and FNK0114S (4.0″), each value graded (vendor, derived, measured); the board check
  (`devguard`) that every app runs before it drives anything; the board analyzer, one image per chip target,
  which tells which board is attached and sets its RTC (local time by default, UTC with `--utc`; the RTC keeps
  which of the two it holds).
- **factory** (`factory.cmd` / `factory.sh`): backup of the factory firmware first (read in pieces, each
  checked by MD5, erased pieces skipped, the speed stepped down where the PC loses data), verify, restore,
  analyze, flash, log. It sets up its own Python environment under `_local/` and touches nothing else.
- **Smoketest** (`apps/smoketest/`): the board test - colour bars with names, board name, version and test
  status, a dot that follows the finger, backlight ramp, LED, beep, one line each for motion sensor and RTC,
  each only where it is built in. At start it reports every built-in part (`ok`, `no answer`, `not readable`)
  with its grade, and how much of its stack was never used; again every 5 s. Requires display, backlight and
  touch.
- Measured on all four boards and in QEMU: see README, "What is tested". Open: the analyzer's stack on the S3
  boards; the Smoketest stack during a new touch calibration on the Freenove boards.
