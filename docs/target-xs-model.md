# The Target-XS model

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

**What this file is.** The complete description of Target-XS P1V1R20 for someone - a person or an AI - who writes an app for
it without having the repository at hand. It is made by `tools/mkmodel.py` from the sources of this release: the interfaces, the
tables and the example below are the real files, not a retelling. Where this file and your general knowledge of ESP32 boards
disagree, this file is right. What is not in it does not exist: do not invent functions, macros, fonts or capabilities.

Contents: 0 The rules in short - 1 The idea - 2 What an app consists of - 3 The manifest - 4 Capabilities - 5 Boards - 6 Design and resolver -
7 Fonts - 8 Interface of the board - 9 Interface to LVGL - 10 Time, battery, settings - 11 A complete small app - 12 Building, previewing, flashing -
13 Mistakes to avoid - 14 What there is no interface for - 15 Before you deliver

## 0 The rules in short

If you keep only one page of this file in mind, keep this one. The number in brackets is the section that explains it.

1. Only what stands in this file exists: functions, macros, fonts, capabilities (4, 7, 8, 9, 10). What is missing is said, not invented (14).
2. The code names no board, no chip, no pin, no resolution (1). It contains no `#if` on a part or a board (13).
3. Everything about places and sizes is in `requires.yaml`, in percent (6). The code uses `APP_R_<REGION>` and `APP_F_<REGION>` and calculates no layout.
4. `portrait` and `landscape` have the same region names. Leave `y` out, use `gap` and one `h: rest`: then nothing overlaps (6).
5. `text.longest` is the longest text the region will ever show, in every language of the app (6).
6. An optional part is listed under `optional:` and used without asking; where it is missing it does nothing (4, 8).
7. Two functions make an app: `create` builds the screen once, `tick` brings it up to date. Neither waits (9). A page with texts only (`show`) needs neither: `tgxs_lvgl_run(NULL, NULL, 0)`.
8. No time is a state of its own: `tk_local()` returns false, and the app shows that, never an invented time (10).
9. Settings are saved when the user has changed them, never in `tick` (10).
10. The last region of the main page is `copyright`, with `APP_COPYRIGHT` as its text (6).

## 1 The idea

One app, many boards. The app says what it needs - a display, touch, a clock - in words of a shared catalog, and how its screen is
arranged - in proportions. It knows no board, no pin, no chip and no size. Target-XS knows the boards. Before the build it decides:

1. **Capabilities.** Does the board have what the app requires? If not, the board is skipped, with the reason. What the app can use
   besides and the board has is built in; what the board lacks is not built in at all - no code, no substitute, no empty line on the
   screen.
2. **Design.** The resolver maps the app's proportions to the panel, picks the fonts, and judges the result by ergonomic minimums:
   text by its visual angle at the viewing distance, touch targets by millimetres.
3. **Generation.** Both decisions go into headers the app is compiled with (`devcfg.h`, `devapp.h`).

At run time only one question is left: does a built-in part answer? `tgxs_part("rtc")` says so.

Consequences for an app, not negotiable:

- The same look on every board. Sizes and positions come from the resolver; an app never computes a layout from pixels, never asks
  which board it runs on, never contains `if` or `#if` on a board's name, chip or resolution.
- An app compiles for every board it fits, from the same sources, without a change.
- A panel with one touch point cannot zoom. What does not fit legibly is scrolled or put on another page, not made smaller.

## 2 What an app consists of

```
my-app/                 a folder (and repository) of its own, beside target-xs/
  requires.yaml         the manifest: name, version, capabilities, design
  main/                 the sources: every .c and .cpp in here is compiled; headers beside them
  sdkconfig.app         only if ESP-IDF settings differ from the common ones; usually not there
  README.md, VERSION.md, NOTICE.md, LICENSE
```

**There are no build files**: no CMakeLists.txt, no partition table, no idf_component.yml. Target-XS brings the project around the app.
`out/`, `firmware/` and `preview/` are made by the tools. The language is C (C17, GNU extensions) or C++ (C++23, GNU extensions, without exceptions and RTTI; `app_main` is `extern "C"`), the framework ESP-IDF 5.5.6, with
LVGL 9.4.0 for apps with `ui: lvgl`. Every file starts with name and purpose, version, IDs and copyright, as the files below do. The code is
compiled with `-Wall -Wextra`; it has to be free of warnings.

## 3 The manifest

`requires.yaml` is checked strictly: an unknown key is an error.

| key | needed | meaning |
|---|---|---|
| `app` | yes | short name: `a-z 0-9 _`, 2 to 24 characters; names the images and the app's settings |
| `name` | yes | the name for people |
| `version` | yes | `P<phase>V<version>R<release>`, e.g. `P1V1R1` |
| `ui` | for LVGL | `lvgl`, or `draw` (the default: `disp_fill` and `disp_text` only, no LVGL in the image) |
| `copyright` | for LVGL | the line the app shows at the bottom left, as `APP_COPYRIGHT` |
| `idle` | no | nobody is there: `{dim: {after: 30 s, to: 5}, sleep: {after: 10 min}, wake: [touch, imu, boot]}`, each part if wanted. `to` in percent; a light that is only on or off stays on, unless `to: 0`. The touch that wakes presses nothing. For an app that has to be seen all the time leave `sleep` out |
| `demo` | no | made-up values by name, `{weather: "9° clear"}`, for `show: "{weather}"`. The word *demo* stands behind them on the screen; use it for what nothing measures yet, never pretend |
| `led` | no | `{max: 40}`: how bright the LED gets at 255, in percent as the eye sees it. A limit of the board holds besides |
| `requires` | yes | capabilities without which the app makes no sense; always at least `[display, backlight, touch]` |
| `optional` | no | capabilities the app uses where they are. The code uses them without asking: on a board without the part its functions do nothing |
| `sources` | no | further sources outside `main/`: a list of folders (their `.c` and `.cpp`, not deeper) or single files, relative to `requires.yaml`, e.g. `[../core]` for a core shared with another program. Headers beside them are found |
| `note` | no | text |
| `design` | for LVGL | the basic design, section 6 |
| `fonts` | no | a folder with fonts of the app's own, made by `tools/mkuifont.py --own`, e.g. `fonts`. Without need, use the fonts of section 7 |
| `design_rows` | no | a second design of kind rows, for a page drawn directly beside LVGL; only the Smoketest needs it |

Put into `requires` only what the app is pointless without: each entry costs boards. A clock without an RTC is still a clock, so `rtc`
belongs into `optional`.

## 4 Capabilities

| name | what | interface for apps |
|---|---|---|
| `display` | a display | LVGL, or `disp_fill`, `disp_text` |
| `backlight` | a backlight that can be switched | `bl_set` |
| `backlight_dim` | a dimmable backlight | `bl_set` with values between; `bl_dimmable()` |
| `touch` | a touch controller | LVGL's events, or `touch_read` |
| `multitouch` | a touch panel that reports two or more fingers at once | `touch_points`; LVGL itself follows one finger |
| `sound` | a buzzer or a speaker | `snd_beep`, `snd_pattern`, `snd_default_on` |
| `led` | an RGB LED | `led_rgb` |
| `imu` | a motion sensor | `imu_read` |
| `rtc` | a real-time clock | `tk_local`; the time survives a restart |
| `rtc_battery` | a battery of its own for the real-time clock | `tk_battery`, `tk_battery_text` |
| `psram` | external RAM beside the chip's own (PSRAM) | `heap_caps_malloc(n, MALLOC_CAP_SPIRAM)` from `esp_heap_caps.h`; `tgxs_mem()` |
| `storage` | a memory card slot | none yet: do not use |
| `battery` | a battery voltage measurement | `bat_text` |
| `di` | digital inputs | none yet: do not use |
| `do` | digital outputs | none yet: do not use |
| `can` | a CAN interface | none yet: do not use |
| `rs485` | an RS485 interface | none yet: do not use |

## 5 Boards

What an app may want to know when it is designed - never in its code. The board file says how it is held; an app never turns anything. A page does not scroll.

| id | board | panel in pixels | size | touch | chip |
|---|---|---|---|---|---|
| `cyd2usb` | Cheap Yellow Display 2.8" 2 USB | 320 x 240, landscape | 2.8 in, 143 ppi | resistive, 1 point | esp32, 4 MB flash, app up to 3 MB, no PSRAM |
| `fnk0114b` | Freenove ESP32 Display 2.8" FNK0114B | 240 x 320, portrait | 2.8 in, 143 ppi | resistive, 1 point | esp32, 4 MB flash, app up to 3 MB, no PSRAM |
| `fnk0114s` | Freenove ESP32 Display 4.0" FNK0114S | 320 x 480, portrait | 4.0 in, 144 ppi | resistive, 1 point | esp32, 4 MB flash, app up to 3 MB, no PSRAM |
| `ws28b` | Waveshare ESP32-S3-Touch-LCD-2.8B | 480 x 640, portrait | 2.8 in, 286 ppi | capacitive, 5 points | esp32s3, 16 MB flash, app up to 6 MB, 8 MB PSRAM |
| `ws43b` | Waveshare ESP32-S3-Touch-LCD-4.3B | 800 x 480, landscape | 4.3 in, 217 ppi | capacitive, 5 points | esp32s3, 16 MB flash, app up to 6 MB, 8 MB PSRAM |

What each board has (`-`: does not have it):

| id | `display` | `backlight` | `backlight_dim` | `touch` | `multitouch` | `sound` | `led` | `imu` | `rtc` | `rtc_battery` | `psram` | `battery` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `cyd2usb` | yes | yes | yes | yes | - | yes | yes | - | - | - | - | - |
| `fnk0114b` | yes | yes | yes | yes | - | yes | yes | - | - | - | - | - |
| `fnk0114s` | yes | yes | yes | yes | - | yes | yes | - | - | - | - | - |
| `ws28b` | yes | yes | yes | yes | yes | yes | - | yes | yes | yes | yes | yes |
| `ws43b` | yes | yes | - | yes | yes | - | - | - | yes | yes | yes | - |

`fnk0114b` and `fnk0114s` have 4 MB flash and no PSRAM: about 250 KB of free memory while a small LVGL app runs. Images and canvases of
the size of the screen do not fit there (240 x 320 x 2 bytes are 150 KB in one piece). An app image may have 3 MB on these two and 6 MB
on the others; an app that shall run on all of them has 3 MB. A small LVGL app with four fonts takes about 0.7 MB. Every build writes a
report of what the app takes, `<image>.size.md`: flash by part and font, fixed memory, stacks; and `<image>.cdx.json`, its SBOM, which takes the app's licence from an `SPDX-License-Identifier:` line in its sources. `tgxs_mem()` tells what is free at run time.

The main task has 7168 bytes of stack; the Smoketest uses at most 4240 of them. Keep large buffers static or on the heap. An app that needs more
asks for it in the manifest: `stack: 10240`. The log says every 5 s how much was never used.

On a board with `psram`, `malloc` still gives internal memory; ask for the large and slow one by name, inside `if (APP_FEAT_PSRAM)`.

## 6 Design and resolver

A design of kind **regions** (for `ui: lvgl`) divides the screen into named areas, in percent of width and height, once for upright panels
(`portrait`) and once for wide ones (`landscape`). An app gives both, with the same region names.

```yaml
design:
  kind: regions
  min_px: {short: 240, long: 320}         # the least resolution the design works on
  portrait:
    - {name: head, x: 4, w: 92, h: 10, show: "Alarm clock", align: center}
    - {name: time, gap: 2, x: 4, w: 92, h: rest, text: {longest: "00:00:00"}}
    - {name: ok,   x: 60, w: 36, h: 14, touch: edge, text: {longest: "Save", group: buttons}}
  landscape:
    - ...
  ergonomics: {profile: handheld, mode: report}
```

Behind the first page there may be a picture, beside `min_px`: `background: {file: silk.png, focus: [50, 50]}`. A PNG in the folder of the app, up to 2048 x 2048, at least as
large as the largest screen. It is cut around `focus` (percent of the picture), scaled for each board and shaded behind the texts as far as they need it; `shade: false` leaves it as it is. It
takes flash, 2 bytes a pixel: 750 KB on the largest screen, and no memory. State in `NOTICE.md` where it comes from.

| key of a region | meaning |
|---|---|
| `name` | `a-z 0-9 _`; becomes `APP_R_<NAME>`, `APP_F_<NAME>`, `APP_HAS_<NAME>` |
| `x`, `w`, `h` | percent of the screen; `x + w` at most 100, all heights of a page together at most 100. `h: rest` (one per page): what the others leave |
| `y`, `gap` | `y` is not needed: a region stands below the one before it, `gap` percent of the height further down. `y: same`: beside the one before it. A number fixes the place |
| `show` | a text, shown without any code; it may hold `{time}`, `{date}`, `{weekday}`, with a form after a colon: `{time:HH:MM:SS}`, `{date:DD.MM.YYYY}`, `{weekday:de}`; without a time the board shows dashes; with `align` (`left`, `center`, `right`) and `color` (`"#ffb000"`). Do not write into such a region |
| `page` | regions of one page must not overlap; those of different pages may. Default: `main`. One page is one LVGL screen or tab |
| `when` | a capability: the region is there only where the part is built in; elsewhere it is empty, 0 wide, and what the app writes into it stays invisible. Its place stays free |
| `text.longest` | the widest text the region will ever show; `{board.name}`, `{board.id}`, `{board.status}`, `{version}` (of Target-XS), `{app.name}`, `{app.version}`, `{copyright}` are filled in, here and in `show`; the resolver takes the largest font it fits in. Too short here means cut off on the board |
| `text.lines` | lines the text may be wrapped into, default 1. A `\n` in `longest` is a line break of its own |
| `text.group` | regions of one group get the same font, the smallest of theirs |
| `text.max_px` | no larger font than this |
| `text.font` | a font family of the app's own (`fonts:` in the manifest); without it the fonts of section 7 |
| `keys` | `{cols: 4, rows: 5, gap: 1}`: a field of equal keys instead of one region per key; needs `touch`. `text.longest` is then the widest label of a key; `gap` is in percent of the screen's shorter side |
| `flow` | `{chars: 24}`: running text that scrolls, instead of `text`; `chars` is what a line holds at least, also in the largest size |
| `touch` | `center`, `edge` or `corner`: a check, not a switch: a finger has to hit here, so the smaller dimension must be at least 7 mm (center), 9 mm (edge), 12 mm (corner). It changes neither the look nor what a tap does (that is code) |

A region is refused when it reaches beyond the screen, overlaps another of its page, or holds a text that does not fit even in the
smallest font. A region without `text` has a place but no font: for a list, a chart, a roller.

Regions are places on the whole screen: their parent is a screen - `lv_screen_active()`, or a further page made with `lv_obj_create(NULL)` and shown with
`lv_screen_load()` - never a padded container inside one.

What the app gets (example: `ws43b`, the app `lvgl_app` of the tests):

```c
// resolved layout (tools/resolve.py): design lvgl_app on ws43b, verdict ok (report)
#define APP_LAYOUT                   1
#define APP_LANDSCAPE                1
#define APP_F_BASE                   (&tgxs_text_24)
// each region of the design: 1 where the board shows it, its place and size in pixels, its font (tgxs_lvgl.h)
#define APP_HAS_TITLE                1
#define APP_R_TITLE                  ((tgxs_rect_t){16, 14, 768, 48})
#define APP_F_TITLE                  (&tgxs_text_32)
#define APP_HAS_VALUE                1
#define APP_R_VALUE                  ((tgxs_rect_t){16, 72, 768, 182})
#define APP_F_VALUE                  (&tgxs_num_160)
#define APP_HAS_NOTE                 1
#define APP_R_NOTE                   ((tgxs_rect_t){16, 264, 768, 48})
#define APP_F_NOTE                   (&tgxs_text_32)
#define APP_HAS_BUTTON               1
#define APP_R_BUTTON                 ((tgxs_rect_t){200, 331, 400, 87})
#define APP_F_BUTTON                 (&tgxs_text_48)
#define APP_HAS_COPYRIGHT            1
#define APP_R_COPYRIGHT              ((tgxs_rect_t){16, 446, 768, 29})
#define APP_F_COPYRIGHT              (&tgxs_text_14)
#define APP_SHOWS                    0
#define APP_LIVE                     0
#define APP_A_COPYRIGHT              LV_TEXT_ALIGN_LEFT
#define APP_AWAY                     0
#define APP_AWAY_STRIP_H             0
#define APP_AWAY_STRIP_COLOR         0
#define APP_ERGO_VERDICT             "ok"
#define APP_ERGO_APPROVED            1
#define APP_ERGO_OPEN                0
#define APP_ERGO_GOVERNANCE          "TGXS-STD-ERG (example)"
```

`APP_F_BASE` is the font of everything without a region of its own (lists, dialogs, settings): the smallest that is easy to read on that
board. The LVGL theme already uses it.

**A field of keys** gives `APP_K_<NAME>`, and `tgxs_key(APP_K_PAD, column, row, columns, rows)` is the place of one key; the last two are over 1 for a key
that covers several. Each key is judged by its smaller side: at least 7 mm (center), 9 mm (edge), 12 mm (corner). On a 2.8 inch panel that is four columns and four rows on most
of an upright screen; more keys need a second page or a decision of the owner.

**Running text** (`flow`) gives `APP_Z_<NAME>`: the sizes the text can have on this board. The smallest is still legible, the first one shown is easy
to read. `tgxs_flow(screen, APP_Z_HELP, TEXT)` makes it, `tgxs_flow_zoom(flow, +1)` and `(flow, -1)` change the size. One finger is enough: it scrolls,
and two keys do the zooming. Use it for every text that is longer than its place, instead of a smaller font.

**Approved deviations of an app.** The owner of an app can accept one finding for this app: a file in the folder `approved-deviations` beside
`requires.yaml`, with the frozen value, reason, name and date. An AI may write it only when the owner has decided it; it never approves by itself.

**The copyright line** is the one region with a name of its own: `copyright`. It is one line at the bottom left of the main page and gets micro
type by itself - the smallest font with capitals of 1.15 mm or more, so it looks equally small on every board. It needs no `text`; its width has to hold
the line (95 % of the width on an upright 2.8 inch panel, so take `x: 2, w: 96`), its height 4.6 % there. Being below the legibility minimum is approved for this line in every
app, permanently (governance, `all-copyright-micro`): it shows as *approved*, not as *fail*. Do not make it larger, do not leave it out, and use
micro type for nothing else.

**It may step aside.** With `away: {after: 10, strip: {h: 1, color: "#3A4450"}, back: [touch, imu, page, 300]}` the line slides down out of the screen after 10
seconds and leaves a strip of 1 percent; a finger at the lower edge, a movement of the board, another page or 300 seconds bring it back. `anywhere` instead of `touch`:
a finger on any place. `logo: {file: logo.png, at: center}` puts a small PNG of the app above the strip; with `wander: 40` it goes from side to side, 40 seconds one
way. `align: center` or `right` on the region itself moves the line. Its place stays free. There is nothing to do in the code. Without `away` it stays.

**The verdict.** At 300 mm viewing distance a capital letter has to reach 16 arc minutes (below: *fail*) and should reach 22
(below: *warn*). A pixel is 0.089 to 0.178 mm wide on the boards, so the same number of pixels is not the same size. The report names each
text and each touch target. A *fail* has to be designed away - larger region, shorter text, another page; a *warn* is named and left to
the owner of the app.

A design of kind **rows** (for pages drawn without LVGL) is what page 1 of the Smoketest uses: lines of text above and below one flexible area, in one bitmap
font that is scaled in whole steps. It is shown completely in `target-xs-examples.md`.

## 7 Fonts

All from one typeface, Montserrat Medium. All digits of a font have the same width: a running time does not jump. The resolver picks them; an
app names one directly only in a style without a region (`&tgxs_text_20`).

| font | capital, px | line, px | digit, px wide |
|---|---|---|---|
| `tgxs_text_9` | 7 | 11 | 6 |
| `tgxs_text_10` | 7 | 11 | 7 |
| `tgxs_text_12` | 9 | 16 | 8 |
| `tgxs_text_14` | 10 | 18 | 10 |
| `tgxs_text_16` | 12 | 21 | 11 |
| `tgxs_text_18` | 13 | 23 | 13 |
| `tgxs_text_20` | 14 | 25 | 14 |
| `tgxs_text_24` | 17 | 30 | 17 |
| `tgxs_text_28` | 20 | 35 | 19 |
| `tgxs_text_32` | 22 | 39 | 22 |
| `tgxs_text_40` | 29 | 49 | 27 |
| `tgxs_text_48` | 34 | 59 | 33 |
| `tgxs_num_56` | 39 | 55 | 38 |
| `tgxs_num_64` | 47 | 63 | 43 |
| `tgxs_num_72` | 53 | 73 | 49 |
| `tgxs_num_80` | 58 | 80 | 54 |
| `tgxs_num_96` | 69 | 94 | 65 |
| `tgxs_num_112` | 81 | 112 | 75 |
| `tgxs_num_128` | 93 | 128 | 86 |
| `tgxs_num_144` | 103 | 143 | 97 |
| `tgxs_num_160` | 115 | 160 | 108 |

`tgxs_text_*` have: ASCII, Latin-1 (so also `Ä Ö Ü ä ö ü ß é ñ °`), and `– • … €`. `tgxs_num_*` have only `%+,-./0123456789:°` and the blank: a region whose
`longest` text has only these gets a number font where it is large enough. No other characters: no arrows, no emoji, no Greek or
Cyrillic. The signs of LVGL (`LV_SYMBOL_SETTINGS`, `LV_SYMBOL_BELL`, `LV_SYMBOL_LEFT`, ...) work in every `tgxs_text_*`; in the
resolver count such a sign as `W`. Their fonts are linked only where the sources show that the app draws a sign: `LV_SYMBOL_...`, or a widget that draws some
itself (keyboard, dropdown, checkbox, message box, menu, calendar, list). If a sign comes from elsewhere, write `signs: true` in the manifest.

## 8 Interface of the board: `tgxs.h`

```c
// Target-XS - the interface for apps: everything an app may use of a board
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app includes this header (and tgxs_lvgl.h with ui: lvgl) and nothing below it: no pins, no buses, no chips.
// What a board has is decided before the build: APP_FEAT_<CAPABILITY> is 1 where the app asks for the capability
// and the board has it, else 0. An app needs no "#if" for it: the functions of a part that is not built in are here
// all the same and do nothing, at no cost. Where the app wants to say something else then, a plain "if (APP_FEAT_LED)"
// does. Whether a built-in part answers is told at run time by tgxs_part().
//
// Generated for app and board, usable by the app:
//   APP_NAME, APP_VERSION, APP_COPYRIGHT        texts from the app's manifest
//   APP_FEAT_DISPLAY, APP_FEAT_RTC, ...         0 or 1 for each capability of catalog/capabilities.yaml
//   DEV_ID, DEV_NAME, DEV_STATUS                the board, as texts
//   DEV_DISP_W, DEV_DISP_H                      the display in pixels, as the board is held
//   the layout: APP_R_<REGION>, APP_F_<REGION> (design kind regions) or APP_SCALE, APP_ROW_<ROW> (kind rows)
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "devcfg.h"
#include "devapp.h"
#include "battery.h"
#include "timekeep.h"

#ifdef __cplusplus
extern "C" {                        // app_main() in a .cpp file: extern "C" void app_main(void)
#endif

// ---- start and care -------------------------------------------------------------------------------------
// First call of app_main(). Checks that this is the board the image is built for - on a wrong one it drives nothing,
// says why on the console and does not return. Then it starts every built-in part: buses, clock service, display
// (black, backlight off), touch with its calibration. Returns the text of the board check for the screen.
const char* tgxs_start(void);

// Call at least twice a second from the app's loop (tgxs_lvgl_run() does it): measures the battery, and every 5 s
// writes the board, the state of each part and the unused stack to the console.
void tgxs_care(void);

// State of a built-in part, by its capability name: "ok", "no answer", "not readable" (driven, but nothing to read
// back), "ok, not set" (a clock without a time); "not built in" for any other name.
const char* tgxs_part(const char* name);

// Memory in bytes: free, and the largest piece in one; PSRAM is 0 on a board without. app_size: the partition for the
// app, app_used: what the image takes of it.
typedef struct { size_t free, largest, psram_free, psram_largest, app_size, app_used; } tgxs_mem_t;
tgxs_mem_t tgxs_mem(void);

// Milliseconds since the start.
int64_t tgxs_ms(void);
void tgxs_wait(int ms);

// ---- a few settings of the app, kept over a restart (up to 1900 bytes each; key: up to 15 characters) --------
// Load gives true only when a value of exactly this size is there. Save writes only a changed value - still, call it
// when the user has changed something, not in a loop.
bool tgxs_load(const char* key, void* value, size_t size);
bool tgxs_save(const char* key, const void* value, size_t size);

// ---- backlight ---------------------------------------------------------------------------------------------
void bl_set(int percent);           // 0..100; a backlight that cannot be dimmed is on for any value above 0
int bl_get(void);                   // what was set last
bool bl_dimmable(void);

// ---- sound and LED ------------------------------------------------------------------------------------------
// Sound never waits: these return at once, a task of the board plays. A step: on for on_ms, then silent for off_ms. With
// flutter_ms the sound is switched on and off in this rhythm while it is "on" (0: steady; the board has a least value).
// A pattern (up to 64 steps, copied) is not played while another one is - unless it is urgent: then it cuts in.
typedef struct { uint16_t on_ms, off_ms, flutter_ms; } snd_step_t;
#if APP_FEAT_SOUND
bool snd_pattern(const snd_step_t* steps, int n, bool urgent);     // false: not played, another pattern is running
void snd_beep(int ms);              // one steady step, not urgent
bool snd_default_on(void);          // the board file's word on whether sound is on without being asked for
#else
static inline bool snd_pattern(const snd_step_t* steps, int n, bool urgent) { (void)steps; (void)n; (void)urgent; return false; }
static inline void snd_beep(int ms) { (void)ms; }
static inline bool snd_default_on(void) { return false; }
#endif
#if APP_FEAT_LED
void led_rgb(int r, int g, int b);  // 0..255 each, in even steps for the eye. How bright 255 is: led: {max: ...} in requires.yaml
#else
static inline void led_rgb(int r, int g, int b) { (void)r; (void)g; (void)b; }
#endif
static inline void led_set(int r, int g, int b) { led_rgb(r ? 255 : 0, g ? 255 : 0, b ? 255 : 0); }    // on or off, 0 or 1 each

// ---- motion sensor: acceleration in g ------------------------------------------------------------------------
#if APP_FEAT_IMU
bool imu_read(float* x, float* y, float* z);         // false: no answer, or no sensor on this board
#else
static inline bool imu_read(float* x, float* y, float* z) { *x = *y = *z = 0; return false; }
#endif

// ---- time: timekeep.h --------------------------------------------------------------------------------------------
// tk_local(), tk_zone_time(), tk_now() work on every board; with "rtc" the time survives a restart, without it a PC
// has to send it again ("factory settime"). bat_text() (battery.h): the battery as a line, where something measures it.

// ---- drawing without LVGL (ui: draw): RGB565 colours, the panel's own orientation, an 8 x 16 font ------------------
#define RGB565(r, g, b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))
void disp_fill(int x, int y, int w, int h, uint16_t c);
void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale);
bool touch_read(int* x, int* y);    // a finger is down, at these pixels

// ---- more than one finger ------------------------------------------------------------------------------------------
// The fingers of the last reading - touch_read(), or the one LVGL makes some 30 times a second. Returns how many.
typedef struct { int x, y; } touch_point_t;
#if APP_FEAT_MULTITOUCH
int touch_points(touch_point_t* out, int max);
#else
static inline int touch_points(touch_point_t* out, int max) { (void)out; (void)max; return 0; }
#endif

#ifdef __cplusplus
}
#endif
```

Work beside the screen, `tgxs_worker.h`:

```c
// Target-XS - work beside the screen: one task on the other core, and rings to hand things over
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// For what cannot wait for the screen or would hold it up: an emulation in real time, a long calculation. The worker runs
// on the second core; the screen, LVGL and every callback stay on the first one. The rule that keeps this simple:
//   the worker calls nothing of LVGL and nothing that draws or reads touch; both sides exchange data through rings only.
// Free for the worker: tgxs_ms(), tgxs_wait(), tgxs_put(), tgxs_get(), tk_now(), tk_local(), snd_pattern(), snd_beep().
#pragma once
#include "tgxs.h"

#ifdef __cplusplus
extern "C" {
#endif

// Starts the worker, once; stack in bytes (its unused part is on the console every 5 s). fn has its own endless loop and
// has to call tgxs_wait(1) or more at least once a second; when it returns, the worker ends. false: there is one already, or
// not enough memory.
bool tgxs_worker(void (*fn)(void), int stack);

// A ring: one side only puts, the other only gets; no locks, nobody waits. TGXS_RING(keys, uint8_t, 32) makes a ring
// "keys" for up to 31 bytes; items are copied. The same ring must not have two writers or two readers.
typedef struct { uint32_t in, out, slots, item; uint8_t* data; } tgxs_ring_t;
#define TGXS_RING(name, type, n) \
    static uint8_t name##_data[(n) * sizeof(type)] __attribute__((aligned(8))); \
    static tgxs_ring_t name = {0, 0, (n), sizeof(type), name##_data}
bool tgxs_put(tgxs_ring_t* r, const void* item);        // false: full, the item was not taken
bool tgxs_get(tgxs_ring_t* r, void* item);              // false: empty

#ifdef __cplusplus
}
#endif
```

## 9 Interface to LVGL: `tgxs_lvgl.h`

```c
// Target-XS - LVGL on a board: display, touch and the loop, ready for an app's screens
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app with "ui: lvgl" in its manifest has two functions and hands them over at the end of app_main():
//   create   builds the screens, once
//   tick     brings them up to date, every tick_ms milliseconds
// Either may be NULL. Without create the page is what requires.yaml says of it: the picture behind it, the texts with show:, the
// copyright line. tick_ms 0 is a second.
// Both, and every event callback, run in one task: no locks, and nothing that waits. Work that takes long or has to keep
// its own time goes into the one worker of tgxs_worker.h.
#pragma once
#include "lvgl.h"
#include "tgxs.h"
#include "tgxs_fonts.h"
#include "app_fonts.h"          // the app's own (fonts: in its manifest)

#ifdef __cplusplus
extern "C" {
#endif

typedef struct { int x, y, w, h; } tgxs_rect_t;                 // a region of the layout: APP_R_<REGION>

typedef struct { tgxs_rect_t at; int cols, rows, gap; } tgxs_keys_t;              // a field of keys: APP_K_<REGION>
typedef struct { tgxs_rect_t at; const lv_font_t* font[16]; int n, start, pad; } tgxs_flow_t;    // running text: APP_Z_<REGION>

// Starts LVGL (dark theme, base font APP_F_BASE), calls create, shows the first picture, then turns the backlight
// on - unless create has called bl_set() itself, for a light of its own - and runs. Never returns.
void tgxs_lvgl_run(void (*create)(void), void (*tick)(void), int tick_ms) __attribute__((noreturn));

// Asked once when a finger comes down, before LVGL sees it. true: this touch, up to the lifting of the finger, is
// swallowed - for the first touch of a dark screen, which shall wake it and press nothing. NULL: no filter.
void tgxs_touch_filter(bool (*swallow)(void));

#ifndef APP_AWAY
#define APP_AWAY 0
#endif
// The copyright line that slides out of the screen after a while (away: in requires.yaml). tgxs_place() calls the first one;
// an app has nothing to do. A page drawn without LVGL hands over how it hides (true) and shows (false) its own line.
void tgxs_away(lv_obj_t* line);
void tgxs_away_drawn(lv_obj_t* screen, void (*hide)(bool away));
bool tgxs_is_away(void);

// The picture behind a page (background: in requires.yaml), on a screen of the app. The first screen has it before create is called.
void tgxs_background(lv_obj_t* screen);
// The page main as requires.yaml describes it, for a screen without code. tgxs_lvgl_run() calls it where create is NULL.
void tgxs_page(lv_obj_t* screen);

// ---- nobody is there (idle: in requires.yaml): the light goes down, the board sleeps, a touch brings it back ----
// All of it happens by itself. An app has a say where it knows better:
void tgxs_stay_awake(bool yes);     // true: no dimming and no sleep, up to false - while a timer runs, a film plays
void tgxs_wake(void);               // awake and bright, as if touched - an alarm; from the worker as well
void tgxs_wake_at(int64_t ms);      // asleep until this time at the latest (tgxs_ms()); it holds for one sleep, 0: for none

// for the loop and for the board's other parts, not for apps
#ifndef APP_IDLE
#define APP_IDLE 0
#endif
enum { TGXS_WAKE_TOUCH = 1, TGXS_WAKE_IMU = 2, TGXS_WAKE_BOOT = 4 };
void tgxs_idle(void);
bool tgxs_idle_finger(bool first);  // a finger is down; true: it only woke the board
bool tgxs_moved(float* was);        // the board was moved since the last call; was: four numbers, 0 before the first
bool touch_down(void);
bool boot_pressed(void);
void doze_begin(void);              // dark, the display asleep
bool doze(int ms, bool touch, bool boot);   // asleep for this long at most; true: a PC spoke
bool doze_end(void);                // the display is back, empty; false: it is not
void tgxs_restart(void) __attribute__((noreturn));

#ifndef APP_SHOWS
#define APP_SHOWS 0
#endif
// The texts of requires.yaml (show:) of the page that has a region at r, once per screen. tgxs_place() calls it.
void tgxs_shows(lv_obj_t* screen, tgxs_rect_t r);

// Puts an object onto its region: position and size. A region this board does not have (when:) is 0 wide: the object is
// there, but hidden - so the app needs no "#if APP_HAS_...".
static inline void tgxs_place(lv_obj_t* o, tgxs_rect_t r) {
    if (APP_SHOWS) tgxs_shows(lv_obj_get_screen(o), r);
    lv_obj_set_pos(o, r.x, r.y);
    lv_obj_set_size(o, r.w, r.h);
    if (r.w <= 0) lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);
#if APP_AWAY
    const tgxs_rect_t c = APP_R_COPYRIGHT;
    if (r.x == c.x && r.y == c.y && r.w == c.w && r.h == c.h) tgxs_away(o);
#endif
}

// A label on its region: this font, the text in the middle of the region, long text ends in dots.
static inline lv_obj_t* tgxs_label(lv_obj_t* parent, tgxs_rect_t r, const lv_font_t* font, lv_text_align_t align, const char* text) {
    lv_obj_t* box = lv_obj_create(parent);
    lv_obj_remove_style_all(box);
    lv_obj_remove_flag(box, (lv_obj_flag_t)(LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE));
    tgxs_place(box, r);
    lv_obj_t* l = lv_label_create(box);
    lv_obj_set_width(l, r.w);
    lv_obj_set_style_text_font(l, font, 0);
#ifdef APP_A_COPYRIGHT
    const tgxs_rect_t c = APP_R_COPYRIGHT;                      // the copyright line stands as requires.yaml says (align:)
    if (r.x == c.x && r.y == c.y && r.w == c.w && r.h == c.h) align = APP_A_COPYRIGHT;
#endif
    lv_obj_set_style_text_align(l, align, 0);
    lv_label_set_long_mode(l, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_set_style_max_height(l, r.h, 0);
    lv_label_set_text(l, text);
    lv_obj_align(l, LV_ALIGN_LEFT_MID, 0, 0);
    return l;
}

// The place of one key, column and row from 0; cols or rows over 1 for a key that covers several.
static inline tgxs_rect_t tgxs_key(tgxs_keys_t k, int col, int row, int cols, int rows) {
    int x = col * (k.at.w + k.gap) / k.cols, y = row * (k.at.h + k.gap) / k.rows;
    tgxs_rect_t r = {k.at.x + x, k.at.y + y, (col + cols) * (k.at.w + k.gap) / k.cols - k.gap - x, (row + rows) * (k.at.h + k.gap) / k.rows - k.gap - y};
    return r;
}

// Running text on its region: it breaks at the edge and scrolls under a finger. It starts in a size that is easy to read.
// The text is not copied: it has to stay (a string constant does).
lv_obj_t* tgxs_flow(lv_obj_t* parent, tgxs_flow_t f, const char* text);
// One step larger (+1) or smaller (-1); what is at the top of the region stays there. False at either end. The smallest step
// is still legible, so this needs no second finger: two keys are enough.
bool tgxs_flow_zoom(lv_obj_t* flow, int by);

#ifdef __cplusplus
}
#endif
```

LVGL is 9.4.0, colour depth 16 bit, memory from the system's heap, all standard widgets and layouts, the default theme (dark). Its names are
those of LVGL 9: `lv_screen_active()`, `lv_screen_load()`, `lv_button_create()`, `lv_obj_remove_flag()`, `lv_label_set_text_fmt()`,
`lv_obj_add_event_cb()`, `lv_timer_create()`, `lv_display_get_inactive_time(NULL)`. Text breaks at blanks, hyphens, `_` and `/`. `lv_qrcode` is
there. Images are C arrays in RGB565 (`lv_image_dsc_t`, `const`, so they stay in flash), made for one size and scaled into their region with
`lv_image_set_inner_align(img, LV_IMAGE_ALIGN_CONTAIN)`; state where a picture comes from in `NOTICE.md`. Not available: files and image decoders (PNG, JPEG),
further fonts, TinyTTF, external input devices. Never call `lv_init()`, `lv_timer_handler()`, `lv_tick_*` or display functions: `tgxs_lvgl_run()` does.

## 10 Time, battery, settings

The board's clock holds UTC; local time comes from the IANA zone kept on the board, daylight saving included. The app does not set the time
or the zone: a PC does, with `factory settime` or on the way while flashing. An app says plainly when there is no time - it never shows a
wrong or invented one. From `timekeep.h`:

```c
// The RTC battery, as a line for the screen: "RTC battery ok", "RTC battery missing or empty", "RTC battery not judged yet".
cell_state_t tk_battery(void);
const char* tk_battery_text(void);

// The time from the RTC once more, where there is one: after the chip has slept.
void tk_again(void);

// The RTC, read now, as a line for the screen: "2026-12-26 16:45:00 +01:00" ("... UTC" as long as no zone is
// known, "... zone?" when someone else set it), "--:--:-- factory settime" when its time is lost.
// answered: it could be read; the return value: the time can be relied on.
bool tk_rtc_text(char* out, int n, bool* answered);

// ---- for apps ----
// Local time as numbers. weekday: 0 = Sunday .. 6 = Saturday. offset_min: minutes ahead of UTC, daylight saving included.
typedef struct { int year, month, day, hour, minute, second, weekday, offset_min; } tk_time_t;
bool tk_local(tk_time_t* t);                            // in the board's zone; false: the board has no time (all 0)
bool tk_zone_time(const char* zone, tk_time_t* t);      // in any zone by its IANA name ("Asia/Tokyo"); false also for an unknown name
const char* tk_zone(void);                              // the board's zone ("Europe/Berlin"), "" as long as no PC has named one: tk_local() is UTC then

// The board's time, RTC or not: seconds since 1970, or 0 when it has none; and its local time as text.
int64_t tk_now(void);
bool tk_local_text(char* out, int n);

#ifdef __cplusplus
}
#endif
```

`tk_zone_time()` knows 598 zones (IANA 2026f). On a board without `rtc` the time is lost at every restart until a PC sends it again, so
"no time" is a normal state there, not an error. From `battery.h`:

```c
// "BAT 3.87 V discharging ~3 h", "BAT 3.87 V 64% -8.3%/h", "BAT not connected"; false: nothing measures it
bool bat_text(char* out, int n);
```

It works without `battery` in the manifest: a board without the capability can have a battery gauge its user added.

Settings: `tgxs_load()` and `tgxs_save()`. Keep them in one struct with a version field first; a struct that has changed its size is not
loaded, so the app starts with its defaults:

```c
typedef struct { int version; int brightness; bool h24; } settings_t;
static settings_t s_set = {1, 100, true};
settings_t kept;
if (tgxs_load("settings", &kept, sizeof kept) && kept.version == 1) s_set = kept;
```

## 11 A complete small app

This is the app the studio begins with when you say "new app": regions, a fixed text without code, a value that changes, a button, an optional part, the
copyright line. It is complete, builds without a warning and runs on every board of section 5. Three larger ones - the Smoketest with every part of the
interface, one with a worker in C++, one with keys, running text and a font of its own - are in a second file, `target-xs-examples.md`. You do not need
it for a usual app; ask for it when you need one of these.

`requires.yaml`

```yaml
# Hello - what the app asks of any board, and how its page is arranged
# Version: P1V1R1 | Magic: HELLO-P1V1R1-20270102 | ID: P=HELLO U=<login at runtime>
# (C) 2026 Your Name
app: hello
name: Hello
version: P1V1R1
ui: lvgl
copyright: "(C) 2026 Your Name"
requires: [display, backlight, touch]
optional: [sound, rtc]
# idle: {dim: {after: 30 s, to: 5}, sleep: {after: 10 min}, wake: [touch, boot]}    # take away the first # and it dims, then sleeps

# The page as regions, in percent of the screen. A region stands below the one before it; the font is the largest in which
# "longest" fits. Every key is explained in docs/target-xs-model.md of Target-XS, section 6.
design:
  kind: regions
  min_px: {short: 240, long: 320}
  portrait:
    - {name: title,     gap: 2, x: 4, w: 92, h: 10, show: "{app.name}", align: center, color: "#8fbcd0"}
    - {name: time,      gap: 3, x: 4, w: 92, h: 26, text: {longest: "00:00:00"}}
    - {name: said,      x: 4, w: 92, h: rest, text: {longest: "tapped 000 times"}}
    - {name: button,    x: 12, w: 76, h: 16, touch: center, text: {longest: "Tap me"}}
    - {name: copyright, gap: 4, x: 2, w: 96, h: 5}
  landscape:
    - {name: title,     gap: 2, x: 4, w: 92, h: 11, show: "{app.name}", align: center, color: "#8fbcd0"}
    - {name: time,      gap: 2, x: 4, w: 92, h: 34, text: {longest: "00:00:00"}}
    - {name: said,      x: 4, w: 92, h: rest, text: {longest: "tapped 000 times"}}
    - {name: button,    x: 28, w: 44, h: 18, touch: center, text: {longest: "Tap me"}}
    - {name: copyright, gap: 4, x: 2, w: 96, h: 6}
  ergonomics: {profile: handheld, mode: report}
```

`main/main.c`

```c
// Hello - one page: the time, a button, and how often it was tapped
// Version: P1V1R1 | Magic: HELLO-P1V1R1-20270102 | ID: P=HELLO U=<login at runtime>
// (C) 2026 Your Name
//
// Where things stand and how large the text is: requires.yaml. What happens: here.
#include "tgxs_lvgl.h"

static lv_obj_t *s_time, *s_said;
static int s_count;

static void say(void) { lv_label_set_text_fmt(s_said, "tapped %d times", s_count % 1000); }

static void tapped(lv_event_t* e) {
    (void)e;
    s_count++;
    say();
    if (snd_default_on()) snd_beep(25);         // on a board without sound this does nothing
}

// builds the screen, once
static void create(void) {
    lv_obj_t* s = lv_screen_active();
    s_time = tgxs_label(s, APP_R_TIME, APP_F_TIME, LV_TEXT_ALIGN_CENTER, "");
    s_said = tgxs_label(s, APP_R_SAID, APP_F_SAID, LV_TEXT_ALIGN_CENTER, "");
    say();
    lv_obj_t* b = lv_button_create(s);
    tgxs_place(b, APP_R_BUTTON);
    lv_obj_add_event_cb(b, tapped, LV_EVENT_CLICKED, NULL);
    lv_obj_t* l = lv_label_create(b);
    lv_obj_set_style_text_font(l, APP_F_BUTTON, 0);
    lv_label_set_text(l, "Tap me");
    lv_obj_center(l);
    tgxs_label(s, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
}

// brings it up to date, five times a second
static void tick(void) {
    static int was = -1;
    tk_time_t t;
    if (!tk_local(&t)) lv_label_set_text(s_time, "--:--:--");          // nobody has set the clock yet
    else if (t.second != was) lv_label_set_text_fmt(s_time, "%02d:%02d:%02d", t.hour, t.minute, was = t.second);
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 200);
}
```

Larger apps split `main/` into files by page and concern. A periodic change belongs into `tick`, or into an `lv_timer`; an event callback returns at once.

## 12 Building, previewing, flashing

Done by the person who has the repository, from the folder of Target-XS; the app lies beside it. An AI without these tools asks for the
output and works from it.

```
./factory.sh fits ../my-app                       which boards the app fits, its layout and the ergonomic verdict on each
./factory.sh studio ../my-app                     its files beside the app itself, running on every board: change, save, see
./factory.sh preview ../my-app                    the real app on the PC: a picture per board, all boards at true size
        --no-time                                 on a board whose clock is not set
        --tap 50,70@500 --shot settings@900       a finger at 50 % / 70 % after 500 ms, a further picture after 900 ms
./build.sh --app ../my-app ws28b                  one board
./build.sh --app ../my-app --all                  every board it fits, and the release list
factory.cmd flash --app ../my-app                 finds out the board, flashes the image for it, sets the clock (Linux: ./factory.sh)
factory.cmd log                                   what the board writes on its console
```

The preview runs `app_main()` in simulated time, with the clock at 2026-12-26 16:45:07 in Europe/Berlin, and reports labels whose text is cut
off as findings. In the studio time is real, the finger is the mouse, and the app yields where it waits: a loop that never waits stops the page, as it would stop a board. `build.sh` runs on Linux (or WSL); all of `factory`, `preview` and `studio` included, on Windows as well (`factory.cmd`).

## 13 Mistakes to avoid

- Pixel numbers, fixed font sizes or percentages computed in the code instead of regions. (Paddings and line widths of a few pixels are fine,
  derived from the font: `lv_font_get_line_height(APP_F_BASE) / 2`.)
- `#if` on `DEV_ID`, `DEV_DISP_W` or a chip. `DEV_` macros other than `DEV_ID`, `DEV_NAME` and `DEV_STATUS` as texts are not for apps.
- A `longest` text that is not the longest: dates, weekdays and months in the app's language, two-digit values, units, "no time".
- `#if APP_FEAT_...` or `#if APP_HAS_...` around code: not needed, and it hides mistakes on the boards you do not look at. Use a part and write into a
  region without asking. A plain `if (APP_FEAT_...)` only where the app shows or does something else without the part.
- A part used in the code and missing in `requires:` and `optional:`: it does nothing on any board. The build says so.
- Tasks, queues, mutexes, `vTaskDelay()` or `tgxs_wait()` in the screen's part of an app: `create`, `tick` and callbacks run in one task and return at
  once. The one task an app may have besides is `tgxs_worker()`, and it touches neither LVGL nor the display.
- A worker without `tgxs_wait()`: the watchdog reports it. A worker where an `lv_timer` would do: leave it out.
- The copyright region with a name other than `copyright`, or with a `text` of its own.
- Setting a label's text in every `tick` although it has not changed: it is drawn again each time. Compare first.
- One region per key of a keypad, or key sizes calculated in the code, instead of `keys`.
- Long text in a label that is cut off, or in a font below the minimum, instead of `flow`.
- `tgxs_save()` in `tick`: flash wears out. Save when the user has changed something.
- Showing 00:00 or 1970 when `tk_local()` returns false.
- A stand-in for a part that is missing ("sound: not available"). What is not there is not mentioned.
- `snprintf` into a buffer that could be too short: the compiler counts and stops the build. Size buffers generously.
- CMakeLists.txt, sdkconfig.defaults, Arduino code (`setup()`, `loop()`), other display libraries.

## 14 What there is no interface for

In this release Target-XS gives apps no Wi-Fi, no Bluetooth, no network time, no memory card, no audio but a buzzer switched on and off, no camera, no screen
rotation, no sleep but that of `idle:` (section 3), no moving pictures, and nothing for the capabilities marked "none yet" in section 4. An app must not require or promise them. If an app
needs one, say so before writing code: it is an extension of Target-XS, not of the app.

## 15 Before you deliver

The rules once more, as questions to your own code. Answer each by looking at the line, not from memory.

- Is every function and macro you call in section 6, 8, 9 or 10, with these arguments?
- Does each `APP_R_` and `APP_F_` name a region that stands in **both** layouts?
- Does each region that is written to have `text.longest`, or `show` and no code?
- Is every part you use under `requires:` or `optional:`?
- Is there an `#if`, a board's name, a pixel number, a `vTaskDelay`? Then it is wrong.
- What does the screen show without a time, at the first start, when a part does not answer?
- Is `copyright` there, at the bottom of the main page, in both layouts?

Then let the tools decide: `factory studio <app>` builds it for every board and says in plain words what does not go together. Send its messages back
to the AI, word for word.

Trademarks: Waveshare, Freenove, Espressif, ESP32 and Adafruit are trademarks of their owners; LVGL is a project of LVGL Kft. This project is not
affiliated with any of them.

(C) 2026 Thomas Walloschke, secon trust consult
