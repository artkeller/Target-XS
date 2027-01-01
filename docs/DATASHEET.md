# Target-XS P1V1R19 - data sheet

<!-- Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

Deutsch: [DATASHEET.de.md](DATASHEET.de.md)

◐ = there and tested on the PC, not yet or not completely confirmed on a real board or in real use; the letter and number name the test in the [test plan](TESTPLAN.md). Without a mark: seen working in a release up to P1V1R19.

| Feature | P1V1R19 |
|---|---|
| **PRODUCT** | |
| Product | **Target-XS P1V1R19**<br>One description of an app, many ESP32 boards with a display |
| Release, project, maker | **2026-12-30, TGXS, SECON-TC**<br>Phase P1: proof of concept |
| Licence | **Apache-2.0**<br>Bills of materials: CC0 1.0. Names and trademarks of others: [NOTICE.md](../NOTICE.md) |
| Apps included | **2: Clock, Smoketest**<br>Clock: a design file and a program of three lines. Smoketest: shows that every part of a board works ◐ [B1](TESTPLAN.md) |
| Not included | **Board, cable, battery, radio**<br>You need one of the boards below and a USB data cable |
| **HARDWARE** | |
| Supported boards | **4**<br>Freenove ESP32 Display 2.8" (`fnk0114b`) and 4.0" (`fnk0114s`), Waveshare ESP32-S3-Touch-LCD-2.8B (`ws28b`) and -4.3B (`ws43b`). More: [BOARDS.md](BOARDS.md), [HARDWARE.md](HARDWARE.md) |
| Processor | **ESP32, ESP32-S3**<br>Freenove: ESP32. Waveshare: ESP32-S3 |
| Memory | **4 MB or 16 MB flash**<br>Freenove 4 MB, no PSRAM. Waveshare 16 MB and 8 MB PSRAM |
| Room for an app | **3 MB or 6 MB**<br>Freenove 3 MB, Waveshare 6 MB |
| Size of the Clock | **773,312 / 975,376 / 1,401,408 / 1,518,656**<br>In bytes: `fnk0114b`, `fnk0114s`, `ws28b`, `ws43b`. On `ws43b` half of it is the background picture |
| Size of the Smoketest | **615,232 / 629,696 / 738,112 / 690,176**<br>In bytes, same order |
| Boards noted for later | **5**<br>CYD 2.8", M5Stack CoreP4X and CoreS3-Lite, Waveshare 1.43" AMOLED (round), ESP32-C6 1.47" |
| **SCREEN** | |
| Screen size | **2.8" to 4.3"**<br>`fnk0114b` 2.8", `fnk0114s` 4.0", `ws28b` 2.8", `ws43b` 4.3" |
| Resolution | **240 × 320 to 800 × 480**<br>240 × 320, 320 × 480, 480 × 640, 800 × 480 pixels, in the same order |
| Sharpness | **143 to 286 ppi**<br>143, 144, 286, 217 pixels per inch |
| Colours | **65,536**<br>16 bits a pixel |
| Orientation | **Upright and wide**<br>As the panel is built. An app has a layout for each; the picture is not rotated |
| Brightness | **0 to 100 %**<br>`ws43b`: on and off only |
| Graphics library | **LVGL 9.4.0**<br>Buttons, lists, charts, QR codes, animations |
| Fonts | **9 to 160 px**<br>Text 9 to 48, digits 56 to 160, equally wide. Western European characters. The largest one that fits is taken; own fonts possible |
| Background picture | **PNG up to 2048 × 2048**<br>Cut, scaled and shaded behind texts for each board by itself ◐ [B1](TESTPLAN.md) |
| **OPERATION** | |
| Touch | **Resistive or capacitive**<br>Freenove: resistive, calibrated once. Waveshare: capacitive |
| Fingers at once | **1 or 5**<br>Freenove 1, Waveshare up to 5 ◐ [E3](TESTPLAN.md) |
| Size of touch targets | **7, 9, 12 mm**<br>Middle, edge, corner. Checked for each app and board |
| Legibility | **16′ at least, 22′ recommended**<br>Height of capitals as a visual angle at 300 mm. Exceptions are written down with a reason |
| Keypads | **One line in the design file**<br>Every key is checked on its own ◐ [D1](TESTPLAN.md) |
| Running text | **Scrolls, size by key**<br>Never smaller than legible ◐ [D2](TESTPLAN.md) |
| **TIME** | |
| Time zones | **598 IANA zones, release 2026f**<br>From `Europe/Berlin` to `Asia/Kathmandu`. 27478 changes until 2099 checked to the second on the PC ◐ [F1](TESTPLAN.md) |
| Summer time | **By itself, worldwide**<br>The clock chip holds UTC; local time is worked out when shown ◐ [F6](TESTPLAN.md) |
| Zone kept by the board | **Yes**<br>`--zone Asia/Tokyo` stays, whatever PC sets the clock; `--zone auto` follows the PC ◐ [F1](TESTPLAN.md), [F6](TESTPLAN.md) |
| New zone rules | **Looked for every week**<br>A workflow on GitHub opens a pull request; an older board gets the new rule from the PC ◐ [G7](TESTPLAN.md) |
| Setting the clock | **By USB, one command**<br>`factory settime`; by itself with `flash`, `analyze`, `log`. Says how wrong the clock was |
| Setting it in the browser | **Chrome, Edge**<br>[settime.html](settime.html), nothing to install ◐ [F3](TESTPLAN.md) |
| Clock chip | **PCF85063 (Waveshare)**<br>Freenove: none, the time is lost with the power |
| Battery of the clock | **Judged: ok, missing, unknown**<br>By whether the clock went on without power ◐ [F4](TESTPLAN.md) |
| Forms | **Free, English and German**<br>`{time:HH:MM:SS}`, `{date:DD.MM.YYYY}`, `{weekday:de}`. Without a time: dashes, never a wrong one ◐ [B2](TESTPLAN.md), [B3](TESTPLAN.md) |
| **POWER** | |
| Dimming | **After any time, to any brightness**<br>Clock: 20 % after 2 minutes. `ws43b` stays bright ◐ [A1](TESTPLAN.md), [B5](TESTPLAN.md) |
| Sleep | **Light sleep**<br>**No board has slept yet: the most important open test.** Waveshare boards on a PC only go dark ◐ [A2](TESTPLAN.md), [A4](TESTPLAN.md) |
| Waking | **Touch, movement, BOOT key, time, PC**<br>Movement: `ws28b`. PC: Freenove. The touch that wakes presses nothing ◐ [A3](TESTPLAN.md), [A5](TESTPLAN.md), [A6](TESTPLAN.md), [A9](TESTPLAN.md) |
| Lithium battery | **Voltage and tendency (`ws28b`)**<br>The other boards have a plug for one, but R19 cannot measure it there ◐ [C4](TESTPLAN.md) |
| Battery gauge to add | **MAX17048**<br>Adafruit 5580. Never met a real one ◐ [I1](TESTPLAN.md) |
| **SOUND, LIGHT, SENSORS, CONNECTIONS** | |
| Sound | **Beeps and patterns**<br>`ws28b` buzzer; Freenove with a speaker you add; `ws43b` none ◐ [E4](TESTPLAN.md) |
| RGB LED | **Freenove**<br>Even steps for the eye, with an upper limit ◐ [C1](TESTPLAN.md), [C2](TESTPLAN.md) |
| Motion sensor | **QMI8658 (`ws28b`)**<br>Acceleration on three axes |
| USB | **Data and power**<br>Flash, log, set the clock |
| Wi-Fi, Bluetooth | **No**<br>Planned, together with security. Until then the weather on the Clock is made up and says so |
| Memory card, CAN, RS485, digital in and out | **No**<br>Some boards have them; no app can use them yet |
| Video, GIF, music, camera, LED matrix | **No**<br>Not in this release |
| **MAKING APPS** | |
| Design file | **`requires.yaml`, in percent**<br>Pixels and fonts are worked out for each board. Texts, time and picture need no code |
| Programming languages | **C17, C++23**<br>C++ has run in the emulator only ◐ [E1](TESTPLAN.md) |
| Second core | **One worker beside the screen**<br>With queues between the two ◐ [E1](TESTPLAN.md) |
| Settings of an app | **Kept**<br>Over a restart and an update ◐ [F5](TESTPLAN.md) |
| Studio | **In the browser, 4 boards live**<br>Change a file, save, and seconds later every board shows it. Needs no board |
| App as a web page | **One file, offline**<br>[live-clock.html](live-clock.html), [live.html](live.html) |
| Help from an AI | **Prompt and model file**<br>[target-xs-model.md](target-xs-model.md) describes everything an AI must know |
| Building the image | **Linux, WSL**<br>`build.sh` fetches ESP-IDF 5.5.6 itself; no sudo. New in R19: one folder for Windows and WSL ◐ [G1](TESTPLAN.md), [G2](TESTPLAN.md), [G3](TESTPLAN.md) |
| Building on Windows without WSL, button "to the board" | **No**<br>Planned for R20 |
| **TOOLS FOR THE BOARD** | |
| Operating systems | **Windows, Linux**<br>Windows on ARM64 seen, x64 under Wine only. No autostart, no administrator rights |
| Backup of the factory firmware | **Complete, compulsory**<br>Without it nothing is flashed |
| Restore | **Yes**<br>Byte for byte in the emulator ◐ [H1](TESTPLAN.md) |
| Recognizing the board | **Automatic**<br>`probe` writes nothing. An image for another board stops before it drives a pin |
| Boards that differ | **Need a release by a person**<br>`doctor`, `release` ◐ [H3](TESTPLAN.md) |
| Calibrating again | **Yes (Freenove)**<br>`recal` ◐ [H2](TESTPLAN.md) |
| **SECURITY** | |
| Bill of materials (SBOM) | **CycloneDX 1.6**<br>With the properties of BSI TR-03183-2, for every image; also as a page to look at |
| Board BOM, Integration BOM | **Yes**<br>What is on the board, and which parts of it an image uses: [BOMS.md](BOMS.md) |
| Reproducible images | **Yes, byte for byte**<br>SHA-256 beside every image, checked before flashing |
| Privacy | **No telemetry**<br>No MAC address in published files; the internet is used only to fetch tools |
| Irreversible steps | **None**<br>No eFuse is changed |
| Signed firmware, secure boot, update by radio | **No**<br>Planned with the radio |

*As of 2026-12-31. Compiled to the best of our knowledge and belief, without guarantee.*

(C) 2026 Thomas Walloschke, secon trust consult
