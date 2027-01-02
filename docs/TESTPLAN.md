# Target-XS P1V1R20 - test plan

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

Deutsch: [TESTPLAN.de.md](TESTPLAN.de.md)

What no real board, or no real use, has confirmed yet. The most important comes first: A, then B; the rest in any order. A passed test removes its mark in the [data sheet](DATASHEET.md).

**How to fill it in:** in each box `ok`, or what you saw. `-` means the board does not have it. A short message is enough: `A4 ws43b: picture shifted to the left`. With an error, the last 30 lines of `factory.cmd log` help.

## Before you begin

1. Each board has its backup: `factory.cmd list` says `ok`.
2. A, D and E use test apps. Their images are not in the repository: take the test images that go with this plan, or build them: `./build.sh --app tests/idle_app --all`, the same with `tests/keys_app` and `tests/cpp_app/app`.
3. On Linux it is `./factory.sh` and `/` instead of `factory.cmd` and `\`.

**Rescue.** If a board no longer answers at the PC: hold BOOT, press RESET, release BOOT, then flash again. This works whatever the app does, also when it sleeps.

## A Sleep and waking

The test app `idle_app` goes down to 5 % after 2 s and sleeps after 5 s. It shows the time with seconds and a button.

`factory.cmd flash --app tests\idle_app`

**The Waveshare boards sleep only without a PC.** Flash them, then plug them into a wall charger. A power bank may switch off because a sleeping board takes too little. The Freenove boards sleep at the PC as well; leave `factory.cmd log` running there.

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| A1 | Touch nothing for 2 s | The light goes down softly. ws43b: stays bright, it cannot dim | ☐ | ☐ | ☐ | ☐ |
| A2 | Touch nothing for 5 s | The screen is dark. Freenove, log: `idle: asleep after 5 s without a sign of life`, then no more `tick` lines | ☐ | ☐ | ☐ | ☐ |
| A3 | Tap on the button of the sleeping board | It wakes within about half a second. This tap presses nothing: no `tapped at` in the log (Freenove), the button does not light up. The next tap counts | ☐ | ☐ | ☐ | ☐ |
| A4 | **Look at the picture after waking**, ten times in a row | The same picture as before: not shifted, no stripes, right colours, no restart. Matters most on ws28b and ws43b | ☐ | ☐ | ☐ | ☐ |
| A5 | Wake it with the BOOT key | It wakes; afterwards the picture is right. On ws43b BOOT shares its pin with the display, so look closely | ☐ | ☐ | ☐ | ☐ |
| A6 | Wake it by moving the board | It wakes when you pick it up, and does not wake by itself on a quiet table | - | - | ☐ | - |
| A7 | Let it sleep for 10 minutes, wake it, compare the time with the PC | Waveshare: right to the second. Freenove has no clock chip: write down the difference in seconds | ☐ | ☐ | ☐ | ☐ |
| A8 | Back to the PC: plug it in while it sleeps, touch the screen, then `factory.cmd ports` | The board is listed. If not: the rescue above | - | - | ☐ | ☐ |
| A9 | End the log with Ctrl+C, let it sleep, then `factory.cmd settime` | The board wakes and its clock is set | ☐ | ☐ | - | - |

## B The Clock

`factory.cmd flash --app clock`

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| B1 | Look at the picture | Silk picture without steps or wrong colours; every text easy to read; `9° clear` with the word *demo* | ☐ | ☐ | ☐ | ☐ |
| B2 | Compare time, weekday and date with the PC | All right, and the minute changes with the PC's | ☐ | ☐ | ☐ | ☐ |
| B3 | Take the power away for a moment | No clock chip: dashes instead of a time, until `factory.cmd settime` | ☐ | ☐ | - | - |
| B4 | Wait 10 s, then tap at the lower edge | The copyright line slides away and comes back. ws28b: also when you move it | ☐ | ☐ | ☐ | ☐ |
| B5 | Touch nothing for 2 minutes, then touch | Down to 20 %, then bright again at once. ws43b: stays bright | ☐ | ☐ | ☐ | ☐ |

## C Smoketest

`factory.cmd flash`

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| C1 | Look at the LED for one round | Off, red, green, blue, in this order and not mixed up | ☐ | ☐ | - | - |
| C2 | Judge its brightness | Easy to see, not dazzling. Is 40 % right? Rather more or less? | ☐ | ☐ | - | - |
| C3 | Tap the top: page 2. Then tap every corner of the bars | The page changes; the dot is where the finger is | ☐ | ☐ | ☐ | ☐ |
| C4 | With a battery: compare `BAT` with a multimeter | Write down both values. After 10 minutes it says charging, steady or discharging, and that is true | - | - | ☐ | - |
| C5 | Page 2: wait 10 s, then move the board | The small logo wanders; moving brings the copyright line back | - | - | ☐ | - |

## D Keys and running text

`factory.cmd flash --app tests\keys_app`

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| D1 | Type `C0DE1234`, then CLR | Every key is hit at the first try with a finger (Freenove: a firm press or a stylus) | ☐ | ☐ | ☐ | ☐ |
| D2 | "How it works": drag the text, press A+ and A-, then back | Runs with the finger; letters get larger and smaller; the line at the top stays there | ☐ | ☐ | ☐ | ☐ |

## E C++, second core, several fingers, sound

`factory.cmd flash --app tests\cpp_app\app`, then `factory.cmd log`

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| E1 | Let it run for 5 minutes | The number rises by about 1000 a second; "behind" stays small and does not grow. Write down the last value | ☐ | ☐ | ☐ | ☐ |
| E2 | Read the QR code with a phone | `Target-XS` | ☐ | ☐ | ☐ | ☐ |
| E3 | Put two fingers on the screen | The log says `two fingers` | - | - | ☐ | ☐ |
| E4 | Tap the button "sent" | The counter on the key rises by one, with two short beeps. ws43b has no sound. Freenove: a speaker has to be plugged in | ☐ | ☐ | ☐ | ☐ |

## F Time zones, clock battery, settings

With the Clock (B) on the board.

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| F1 | `factory.cmd settime --zone Asia/Tokyo`, then once `factory.cmd settime` | 8 hours ahead of Berlin in winter, and still so after the second command. In the evening the date is already tomorrow's | ☐ | ☐ | ☐ | ☐ |
| F2 | `factory.cmd settime --zone auto` | The time of the PC again | ☐ | ☐ | ☐ | ☐ |
| F3 | `docs/settime.html` in Chrome or Edge: choose the board and set it | It says how the clock was and that it is set. If double-clicking the file does not allow the port, it needs a web server; tell me | ☐ | ☐ | ☐ | ☐ |
| F4 | With a suitable cell: set the clock, no power for more than 1 hour, then `factory.cmd settime` | `RTC battery: ok`. Which cell: [HARDWARE.md](HARDWARE.md), **read it before plugging one in** | - | - | ☐ | ☐ |
| F5 | Set `--zone Asia/Tokyo`, then flash the Smoketest and the Clock again | Zone kept; Freenove: no new calibration | ☐ | ☐ | ☐ | ☐ |
| F6 | `factory.cmd settime --zone Australia/Sydney`, then `--zone auto` | 10 hours ahead of Berlin: it is summer time there now. So summer time can be tested in winter | ☐ | ☐ | ☐ | ☐ |

## G On the PC

No board needed, except in G4. One result is enough, not one per board.

| | do | expected | result |
|---|---|---|---|
| G1 | Unpack R20 into a new folder in WSL: `./build.sh --app clock ws43b` | Runs through; near the end stand name and size of the image: 1518672 bytes | ☐ |
| G2 | `./build.sh --all` | Builds Smoketest, Clock and analyzers for every board | ☐ |
| G3 | The same folder from Windows and from WSL, one after the other | Neither breaks the other's Python environment | ☐ |
| G4 | Make a new app in the studio, then `factory.cmd flash --app ..\<app>` without building | A message with the two lines for WSL. Copied there they build the image, and the same flash command then works | ☐ |
| G5 | Studio on Windows: first page, app from another folder, button for the folder | All apps are listed; the folder opens or the page says what happened | ☐ |
| G6 | `factory.cmd -q list`, `factory.cmd -v list`, and double-click `docs/live-clock.html` | `-q` says less, `-v` more; the clock runs in the browser on five boards | ☐ |
| G7 | GitHub, Actions, "time zones": Run workflow | Green, with `nothing new` or a pull request. It must have been allowed once under Settings, Actions | ☐ |

## H Way back and unusual boards

H1 last: it replaces the app by the factory firmware.

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| H1 | `factory.cmd verify --no-board`, then `factory.cmd restore`, then `factory.cmd verify` | The factory firmware starts; verify finds no difference that fails. One Waveshare and one Freenove are enough | ☐ | ☐ | ☐ | ☐ |
| H2 | `factory.cmd recal`, then type RECAL | Asks for the four corners again; after that the dot follows the finger | ☐ | ☐ | - | - |
| H3 | `factory.cmd doctor` | All your boards: known. The case "to the doctor" needs a board that really differs, for example one you buy later | ☐ | ☐ | ☐ | ☐ |

## I Only with the part at hand

Can wait.

| | do | expected | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| I1 | MAX17048 with a battery on the I2C plug, then `factory.cmd options` | `found`, and the Smoketest shows percent. Not possible on fnk0114b; ws43b only with an address translator. **Check the polarity first** | - | ☐ | ☐ | - |

## J New in R20

Results of the plan for R19 stay good: of what A to I test, R20 has changed two things: the page stands still, and the boards with a touch interrupt wake by it. The Yellow Board (`cyd2usb`) comes first here.

| | do | expected | cyd2usb | fnk0114b | fnk0114s |
|---|---|---|---|---|---|
| J1 | Flash the clock with the onboarding page. Hold the board across, the USB side on the left | The picture is upright and fills the display; weekday and date below the time; a tap at the lower edge calls the copyright line back. The corners are asked for once more | ☐ | - | - |
| J2 | `factory.cmd flash --app tests\idle_app`, leave it alone for 5 s, then tap | It wakes at once, and that tap presses nothing. The command first sends the board to the doctor: look at the picture, then `factory.cmd release <last 4 digits of its MAC>` | ☐ | - | - |
| J3 | `docs/onboard.html#show` ("Show it on your board"), once without and once with the proof | Our picture is on the display; afterwards your app starts again. With the proof: the checksum before and after is the same. It takes about a minute longer | ☐ | ☐ | ☐ |
| J4 | The whole onboarding page on a Freenove | Recognised; picture, corners, colours; backup; the clock runs | - | ☐ | ☐ |
| J7 | Clock: wait until the copyright line is gone, then drag over the display | The page stands still, upwards and downwards | ☐ | ☐ | ☐ |

Once, on the PC:

| | do | expected | result |
|---|---|---|---|
| J5 | GitHub, Actions, "website" after the push. Once before that: Settings, Pages, Source "GitHub Actions" | Green, and the last step says `online: ... shows P1V1R20` | ☐ |
| J6 | The website in Chrome, on a phone as well, in three languages | The clock runs on all five boards; a line of the 26 lights up its place | ☐ |

## Already confirmed on boards, no need to repeat

- LVGL and the clock on all four boards (R9); Smoketest with both pages (R10, R11).
- Probe on four boards, writes nothing (R13).
- A wrong image stops at the board check; smaller stacks (R14).
- Live page, studio on Windows ARM64, the word of the board check after flashing (R15).
- Studio with its files; `factory options` on fnk0114s and ws43b (R16).
- Analyzer, flash and `settime` on ws43b: clock right, battery "missing or empty" without a cell (R18).
- Building an app of one's own in WSL for ws43b (R18 with the fix).
- cyd2usb: display test, backup, clock and Smoketest, setting the clock, all in the browser, still upright (interim 2 of R20, 2027-01-01).

## Nothing to test in R20

Card slot, CAN, RS485, digital inputs and outputs: the boards have them, the release offers nothing for them. Do not connect anything there for this plan.

(C) 2026 Thomas Walloschke, secon trust consult
