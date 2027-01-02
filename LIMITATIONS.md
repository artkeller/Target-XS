# What Target-XS can do, and where it ends

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2027 Thomas Walloschke, secon trust consult -->

Deutsch: [LIMITATIONS.de.md](LIMITATIONS.de.md)

**Target-XS is a proof of concept.** That is what the P1 in P1V1R20 stands for. In the older sense of the word it is a beta: it is complete enough to work with, it runs on our own boards, and it is not finished.

**It is made with ambition.** What has been tested on a real board is meant to work, and to work well. If it does not, that is a bug, not "only a proof of concept", and we want to know about it.

## What you can rely on

- **What is marked as tested was seen on a real board**, by a person. Everything else carries a mark in the [data sheet](docs/DATASHEET.md) and a number in the [test plan](docs/TESTPLAN.md). Passing on the PC or in the emulator does not count as seen.
- **Your way back.** Before the first app is written, the maker's software is read out completely and checked. Without that backup nothing is written.
- **The wrong board.** An image looks at the board before it drives a pin. On a board it was not built for, it stops.
- **Nothing that cannot be undone.** No eFuse is changed.

## Where it ends today

| | |
|---|---|
| **Few boards** | Five types, and of each type one single board on our table. Makers change boards without a new name; yours may differ. A board that differs is not accepted by itself, a person releases it |
| **The Yellow Board** | Sold with one of two displays under the same name. Ours has an ILI9341. We have not had one with the other display |
| **Sleeping and waking** | Tested on the PC only. No board has slept yet |
| **First steps in the browser** | A preview. Tested on the Yellow Board, not yet on the Freenove boards; not made for the boards with an ESP32-S3 |
| **No radio** | No Wi-Fi, no Bluetooth, no update by radio. They come together with the security they need, not before |
| **Not signed** | The images carry a SHA-256, no signature. There is no secure boot |
| **Not used** | Card slot, CAN, RS485, digital inputs and outputs: on some boards, but no app can use them yet |
| **Building** | Linux, or WSL on Windows. Using it needs neither |
| **Things may change** | `requires.yaml` and the functions for apps may still change from release to release. [VERSION.md](VERSION.md) says what did |

**No recommendation.** The boards are named because they lay on our table. Target-XS is independent of their makers and does not advertise for any of them.

**Not meant for** anything on which health, safety or larger sums depend. The licence, [Apache-2.0](LICENSE), gives no warranty.

## We are glad about testers

One person with five boards does not see what a hundred people with a hundred boards see. **Nothing to install: USB cable, board, done.** The [website](https://artkeller.github.io/Target-XS/) recognizes your board by itself. If we know it, you see our picture on it and can make apps of your own for it. If we do not know it yet, the page shows what it has measured, and we would be glad if you gave us these data. We try to take the board in as soon as we can.

Most useful just now:

1. **A Yellow Board**, above all one on which the display test shows wrong colours or a mirrored picture.
2. **A Freenove 2.8" or 4.0"** with the [onboarding page](docs/onboard.html), from the display test to the running clock.
3. **Any open point of the [test plan](docs/TESTPLAN.md)**, on any board.
4. **The Japanese and the English of the website**: corrections are welcome.

**How to tell us:** an [issue](https://github.com/artkeller/Target-XS/issues) with the board, the release, what you did and what you saw. A photo of the display often says more than a log. "It works" helps as well: that is how a mark disappears from the data sheet.

**Please leave out** the backup of your board, its MAC address and its USB serial number. A backup holds the maker's software, and perhaps your Wi-Fi password.

(C) 2027 Thomas Walloschke, secon trust consult
