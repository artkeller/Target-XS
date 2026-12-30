# The Target-XS model

<!-- Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

**What this file is.** The complete description of Target-XS P1V1R17 for someone - a person or an AI - who writes an app for
it without having the repository at hand. It is made by `tools/mkmodel.py` from the sources of this release: the interfaces, the
tables and the example below are the real files, not a retelling. Where this file and your general knowledge of ESP32 boards
disagree, this file is right. What is not in it does not exist: do not invent functions, macros, fonts or capabilities.

Contents: 1 The idea - 2 What an app consists of - 3 The manifest - 4 Capabilities - 5 Boards - 6 Design and resolver -
7 Fonts - 8 Interface of the board - 9 Interface to LVGL - 10 Time, battery, settings - 11 The complete Smoketest, explained -
12 A complete small LVGL app, and one with a worker in C++ - 13 Building, previewing, flashing - 14 Mistakes to avoid - 15 What there is no interface for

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
| `led` | an RGB LED | `led_set` |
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

What an app may want to know when it is designed - never in its code. The panel is used in its natural orientation, nothing is rotated.

| id | board | panel in pixels | size | touch | chip |
|---|---|---|---|---|---|
| `fnk0114b` | Freenove ESP32 Display 2.8" FNK0114B | 240 x 320, portrait | 2.8 in, 143 ppi | resistive, 1 point | esp32, 4 MB flash, app up to 3 MB, no PSRAM |
| `fnk0114s` | Freenove ESP32 Display 4.0" FNK0114S | 320 x 480, portrait | 4.0 in, 144 ppi | resistive, 1 point | esp32, 4 MB flash, app up to 3 MB, no PSRAM |
| `ws28b` | Waveshare ESP32-S3-Touch-LCD-2.8B | 480 x 640, portrait | 2.8 in, 286 ppi | capacitive, 5 points | esp32s3, 16 MB flash, app up to 6 MB, 8 MB PSRAM |
| `ws43b` | Waveshare ESP32-S3-Touch-LCD-4.3B | 800 x 480, landscape | 4.3 in, 217 ppi | capacitive, 5 points | esp32s3, 16 MB flash, app up to 6 MB, 8 MB PSRAM |

What each board has (`-`: does not have it):

| id | `display` | `backlight` | `backlight_dim` | `touch` | `multitouch` | `sound` | `led` | `imu` | `rtc` | `rtc_battery` | `psram` | `battery` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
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

| key of a region | meaning |
|---|---|
| `name` | `a-z 0-9 _`; becomes `APP_R_<NAME>`, `APP_F_<NAME>`, `APP_HAS_<NAME>` |
| `x`, `w`, `h` | percent of the screen; `x + w` at most 100, all heights of a page together at most 100. `h: rest` (one per page): what the others leave |
| `y`, `gap` | `y` is not needed: a region stands below the one before it, `gap` percent of the height further down. `y: same`: beside the one before it. A number fixes the place |
| `show` | a fixed text, shown without any code; with `align` (`left`, `center`, `right`) and `color` (`"#ffb000"`). Do not write into such a region |
| `page` | regions of one page must not overlap; those of different pages may. Default: `main`. One page is one LVGL screen or tab |
| `when` | a capability: the region is there only where the part is built in; elsewhere it is empty, 0 wide, and what the app writes into it stays invisible. Its place stays free |
| `text.longest` | the widest text the region will ever show; the resolver takes the largest font it fits in. Too short here means cut off on the board |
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

What the app gets (example: `ws43b`, the app of section 12):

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
the line (95 % of the width on an upright 2.8 inch panel), its height 4.4 % there. Being below the legibility minimum is approved for this line in every
app, permanently (governance, `all-copyright-micro`): it shows as *approved*, not as *fail*. Do not make it larger, do not leave it out, and use
micro type for nothing else.

**The verdict.** At 300 mm viewing distance a capital letter has to reach 16 arc minutes (below: *fail*) and should reach 22
(below: *warn*). A pixel is 0.089 to 0.178 mm wide on the boards, so the same number of pixels is not the same size. The report names each
text and each touch target. A *fail* has to be designed away - larger region, shorter text, another page; a *warn* is named and left to
the owner of the app.

A design of kind **rows** (for pages drawn without LVGL) is what page 1 of the Smoketest uses: lines of text above and below one flexible area, in one bitmap
font that is scaled in whole steps. It is shown completely in section 11.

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
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
//   DEV_DISP_W, DEV_DISP_H                      the panel in pixels (its natural orientation)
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
void led_set(int r, int g, int b);  // 0 or 1 each
#else
static inline void led_set(int r, int g, int b) { (void)r; (void)g; (void)b; }
#endif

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
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app with "ui: lvgl" in its manifest has two functions and hands them over at the end of app_main():
//   create   builds the screens, once
//   tick     brings them up to date, every tick_ms milliseconds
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

#ifndef APP_SHOWS
#define APP_SHOWS 0
#endif
// The fixed texts of requires.yaml (show:) of the page that has a region at r, once per screen. tgxs_place() calls it.
void tgxs_shows(lv_obj_t* screen, tgxs_rect_t r);

// Puts an object onto its region: position and size. A region this board does not have (when:) is 0 wide: the object is
// there, but hidden - so the app needs no "#if APP_HAS_...".
static inline void tgxs_place(lv_obj_t* o, tgxs_rect_t r) {
    if (APP_SHOWS) tgxs_shows(lv_obj_get_screen(o), r);
    lv_obj_set_pos(o, r.x, r.y);
    lv_obj_set_size(o, r.w, r.h);
    if (r.w <= 0) lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);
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

## 11 The complete Smoketest, explained

The first app of Target-XS: it shows that a board is what its file says and that each part moves. It uses every part of the interface, and it
has two pages with the same content: page 1 drawn directly in blocks, page 2 with LVGL. A tap on the top changes the page. Your app needs only the way of
page 2; page 1 is there to compare, and for boards on which LVGL itself is in doubt. These are all of its files.

| step | where | what to learn from it |
|---|---|---|
| say what is needed | `requires.yaml` | three requirements, five options; `design` in regions for page 2, `design_rows` for page 1 |
| start | `tgxs_start()`, `tgxs_lvgl_run()` | board check, buses, clock, display, touch and its calibration; it returns only on the right board |
| build a page | `smooth_screen()` | every place and font is a macro the resolver wrote: `APP_R_NAME`, `APP_F_NAME` |
| the copyright line | `APP_R_COPYRIGHT`, `APP_F_COPYRIGHT` | bottom left, micro type, `APP_COPYRIGHT` as the text |
| optional parts | `snd_pattern()`, `led_set()`, `imu_read()`; `if (APP_FEAT_IMU)` | used without asking, a missing part does nothing; a plain `if` only where the content differs. No `#if` anywhere |
| a part that does not answer | `tgxs_part("touch")`, `imu_read()` | said on the screen; the app goes on |
| no time | `line_rtc()` | orange, with the remedy, never a wrong time |
| what changes | `tick()`, `line()` in page_smooth.c | nothing blocks; a label is set only when its text has changed |
| two pages | `change_page()` | one LVGL screen each, `lv_screen_load()` |

`apps/smoketest/requires.yaml`

```yaml
# Target-XS - what the smoke test app needs from a board, and its basic design
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: smoketest
name: smoke test app
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
optional: [sound, led, imu, rtc, battery]
note: >
  Two pages with the same content: page 1 drawn directly, page 2 with LVGL; a tap on the top changes the page.
  A board without touch is not a board for this app: it is skipped at build time, with the reason, and has
  no image in the release. A battery gauge a user added (catalog/options) is used when the board's profile names it. Sound, LED, motion sensor and RTC are built in only where the board has them.

# Page 2, with LVGL: the same content as regions, in percent of the screen (x and w of its width, h and gap of its height).
# This is the place to change the page: move, resize, take away, bind to a part of the board. The code need not know.
#   h, w        the resolver takes the largest font in which "longest" fits; a font size stands nowhere
#   y           not needed: a region stands below the one before it. gap: space above. y: same: beside the one before it
#   h: rest     takes what the others leave
#   when: imu   only on boards with this part; its place stays free on the others
#   group       these regions get one font: the smallest any of them needs
#   touch       a check, not a switch: is the region large enough for a finger? center asks for 7 mm, edge for 9, corner for 12.
#               The picture stays the same, the verdict under the board changes. What a tap does is in the code
#   show: "..." a fixed text, without code; with align: and color: if wanted
design:
  kind: regions
  min_px: {short: 240, long: 320}       # the least screen; short is the shorter side, whichever way the board stands
  portrait:
    - {name: name,      gap: 0.5, x: 4, w: 92, h: 12.5, touch: center, text: {longest: "Freenove ESP32 Display 2.8\" FNK0114B", lines: 2}}   # h: 7 mm for a finger on the smallest board; x: clear of the corner marks
    - {name: version,   x: 3, w: 94, h: 5.8, text: {longest: "Target-XS P1V1R17 tested  2/2", group: head}}                                  # 3 % free at the left and the right
    - {name: check,     x: 3, w: 94, h: 5.8, text: {longest: "board check passed: fnk0114b", group: head}}
    - {name: bars,      gap: 0.4, x: 0, w: 100, h: rest, touch: center}
    - {name: touch,     gap: 1, x: 3, w: 94, h: 6.6, text: {longest: "touch the bars - top: page 1", group: lines}}
    - {name: out,       x: 3, w: 94, h: 6.6, text: {longest: "BL ramp  LED cycle  sound off", group: lines}}
    - {name: imu,       x: 3, w: 94, h: 6.6, when: imu, text: {longest: "IMU +0.03 -0.45 -0.94 g", group: lines}}
    - {name: rtc,       x: 3, w: 94, h: 6.6, when: rtc, text: {longest: "RTC 2026-12-26 03:40:00 +01:00", group: lines}}
    - {name: copyright, gap: 1, x: 3, w: 95.5, h: 4.6}                    # w: the line is 229 px wide in the smallest font, and 240 px have to do
  landscape:
    - {name: name,      gap: 0.5, x: 3, w: 94, h: 12.6, touch: center, text: {longest: "Freenove ESP32 Display 2.8\" FNK0114B"}}             # h: 7 mm for a finger
    - {name: version,   x: 3, w: 94, h: 6.4, text: {longest: "Target-XS P1V1R17 tested  2/2", group: head}}
    - {name: check,     x: 3, w: 94, h: 6.4, text: {longest: "board check passed: fnk0114b", group: head}}
    - {name: bars,      gap: 1.1, x: 0, w: 100, h: rest, touch: center}
    - {name: touch,     gap: 1, x: 2, w: 48, h: 8, text: {longest: "touch the bars - top: page 1", group: lines}}
    - {name: imu,       y: same, x: 50, w: 48, h: 8, when: imu, text: {longest: "IMU +0.03 -0.45 -0.94 g", group: lines}}
    - {name: out,       x: 2, w: 96, h: 8, text: {longest: "BL ramp  LED cycle  sound off", group: lines}}
    - {name: rtc,       x: 2, w: 96, h: 8, when: rtc, text: {longest: "RTC 2026-12-26 03:40:00 +01:00", group: lines}}
    - {name: copyright, gap: 0.4, x: 2, w: 96, h: 5.6}
  ergonomics: {profile: handheld, mode: report}

# Page 1, drawn directly with an 8 x 16 font. Its basic design, on an abstract screen of 240 x 320: the app knows its proportions and the least
# resolution it needs, not the size of the real panel. tools/resolve.py maps it to each board and judges the
# result by the internal standard of governance/ (standards/ergonomics/), with its approved deviations.
design_rows:
  orientation: natural                  # drawn in the panel's own orientation
  grid: {short: 240, long: 320}         # the abstract screen; the scale is how often it fits, in whole steps
  aspect: {min: 0.50, max: 0.80}        # shorter side / longer side the design accepts
  scale: {kind: integer, min: 1}        # the 8x16 font is scaled in whole steps only
  font: {name: font8x16, cell_px: [8, 16], cap_px: 10, file: boards/esp32/board/font8x16.c}
  line_gap_px: 2                        # a text line is 16 x scale + 2 pixels high
  margin_px: 6                          # between the text blocks and the colour bars
  top:
    - {name: header, rows: 3, from_board: name}   # board name (indented by one character), version and status, board check
  flex: {name: bars, min_share: 0.40, greedy: true, note: "provisional: at least 40 % of the height; takes all that is left"}
  bottom:                               # from the bottom edge up
    - {name: copyright, rows: auto, text: "(C) 2026 Thomas Walloschke, secon trust consult", wrap: ["(C) 2026 Thomas Walloschke,", "secon trust consult"]}
    - {name: out, rows: 1, chars: 29}   # backlight, LED, sound: "BL ramp  LED cycle  sound off"
    - {name: touch, rows: 1, chars: 28} # "touch the bars - top: page 2"
    - {name: imu, rows: 1, when: imu, rank: 2, chars: 23}   # "IMU +0.03 -0.45 -0.94 g"
    - {name: rtc, rows: 1, when: rtc, rank: 1, chars: 30}   # "RTC 2026-12-26 03:40:00 +01:00"
  on_short: drop_rank                   # bars below their share: the row with the lowest rank yields first
  touch_targets:
    - {name: bars, region: bars, place: center}                              # "put a finger on the bars"
    - {name: calibration_corner, size_px: 20, place: corner, when_board: touch.calibrate}   # the L mark of the corner calibration
  ergonomics: {profile: handheld, mode: report, note: "report: the layout is built as designed and judged; enforce is not chosen yet"}
```

`apps/smoketest/main/main.c`

```c
// Target-XS - Smoketest app: shows that a board is what its board file says, and that each part moves
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One program for every board, and the example of how an app uses Target-XS. It knows no pin, no chip and no size:
//   - what it needs and can use is in requires.yaml. Display, backlight and touch are required; sound, LED, motion
//     sensor, RTC and battery voltage are built in only where the board has them. The code does not ask for that: what a
//     board lacks does nothing. Where a line shall read differently then, a plain if (APP_FEAT_...) says so;
//   - its layout is not decided here: tools/resolve.py maps the designs in requires.yaml to the board and writes them
//     into devapp.h; the pages draw from it;
//   - tgxs_start() checks the board, starts every part and returns only when the app may go on; tgxs_lvgl_run() runs it.
// Two pages show the same: page 1 is drawn directly in blocks (page_direct.c), page 2 with LVGL (page_smooth.c). A tap on
// the top changes the page. Colour bars with names, board name, version and test status, a marker in each corner; a dot
// that follows the finger, with its coordinates; a backlight ramp at start, the RGB LED cycling, a beep on each touch; one
// line each for the motion sensor and the RTC. The RTC line is local time; the app says itself when its clock must be
// set, whether the RTC battery holds, and how the lithium battery is doing.
#include <stdio.h>
#include "pages.h"

static const char* s_check;                 // the text of the board check
static const page_t* s_page = &DIRECT;
static lv_obj_t *s_direct, *s_smooth;       // the screens of the two pages
static bool s_fresh = true;                 // the page has just been put on the screen
static char s_touch[40];

static void say_touch(void) {
    const char* other = s_page == &DIRECT ? "2" : "1";
    if (tgxs_part("touch")[0] == 'o') snprintf(s_touch, sizeof s_touch, "touch the bars - top: page %s", other);       // "ok"
    else snprintf(s_touch, sizeof s_touch, "touch: no answer");
}

static void line_out(void) {
    char b[48];
    int n = snprintf(b, sizeof b, "BL %s", bl_dimmable() ? "ramp" : "on/off");
    if (APP_FEAT_LED) n += snprintf(b + n, sizeof b - n, "  LED cycle");
    if (APP_FEAT_SOUND) n += snprintf(b + n, sizeof b - n, "  sound %s", snd_default_on() ? "on" : "off");
    (void)n;
    s_page->line(LINE_OUT, b, NORMAL);
}

static void line_imu(void) {
    char b[48];
    float x, y, z;
    static int n;
    if (imu_read(&x, &y, &z)) snprintf(b, sizeof b, "IMU %+.2f %+.2f %+.2f g", x, y, z);
    else snprintf(b, sizeof b, "IMU: no answer");
    s_page->line(LINE_IMU, b, NORMAL);
    if (n++ % 10 == 0) printf("%s\n", b);       // every 5 s on the console as well
}

// One line in turns of eight seconds: the time, read from the RTC and orange when it cannot be relied on; two seconds
// whether the RTC battery holds, as soon as that is known; two seconds the lithium battery, where something measures it.
static void line_rtc(void) {
    char b[64], t[48];
    int turn = (int)(tgxs_ms() / 1000 % 8);
    bool answered, good = tk_rtc_text(t, sizeof t, &answered);
    if (turn >= 6 && bat_text(b, sizeof b)) s_page->line(LINE_RTC, b, NORMAL);
    else if (turn >= 4 && turn < 6 && answered && tk_battery() != CELL_UNKNOWN)
        s_page->line(LINE_RTC, tk_battery_text(), tk_battery() == CELL_OK ? GOOD : BAD);
    else {
        snprintf(b, sizeof b, "RTC%s %s", answered ? "" : ":", answered ? t : "no answer");
        s_page->line(LINE_RTC, b, good ? NORMAL : BAD);
    }
}

static void lines(void) {
    line_out();
    s_page->line(LINE_TOUCH, s_touch, NORMAL);
    if (APP_FEAT_IMU) line_imu();
    if (APP_FEAT_RTC) line_rtc();
}

// LVGL has finished a picture. The direct page draws over the empty one LVGL has just put there; from then on nothing on
// that screen changes for LVGL, so it stays out of the way.
static void drawn(lv_event_t* e) {
    if (!s_fresh) return;
    s_fresh = false;
    s_page->draw(s_check);
    lines();
}

static void change_page(void) {
    s_page = s_page == &DIRECT ? &SMOOTH : &DIRECT;
    s_fresh = true;
    say_touch();
    lv_screen_load(s_page == &DIRECT ? s_direct : s_smooth);
}

// where the bars of the page on the screen begin; what is above them is the top. Each page has a place of its own for them.
static int bars_y(void) { return s_page == &DIRECT ? APP_FLEX_Y0 : APP_R_BARS.y; }

// a finger on either screen: on the top it changes the page when it is lifted, elsewhere the dot follows it
static void finger(lv_event_t* e) {
    static bool top;
    lv_point_t p;
    lv_indev_get_point(lv_indev_active(), &p);
    if (lv_event_get_code(e) == LV_EVENT_PRESSED) {
        top = p.y < bars_y();
        printf("touch x %d y %d\n", (int)p.x, (int)p.y);
        if (snd_default_on()) snd_beep(25);
    }
    if (lv_event_get_code(e) == LV_EVENT_RELEASED) {
        if (top && p.y < bars_y()) change_page();
    } else if (!top) {
        s_page->dot(p.x, p.y);
        snprintf(s_touch, sizeof s_touch, "touch x %d y %d", (int)p.x, (int)p.y);
        s_page->line(LINE_TOUCH, s_touch, NORMAL);
    }
}

// the backlight at start: a ramp, or three times on and off where it cannot be dimmed
static void light(lv_timer_t* t) {
    static int n;
    n++;
    if (bl_dimmable()) bl_set(n * 2);
    else bl_set(n / 10 % 2 ? 100 : 0);
    if (n >= 50) {
        bl_set(100);
        lv_timer_delete(t);
    }
}

static void create(void) {
    s_direct = direct_screen();
    s_smooth = smooth_screen();
    lv_obj_t* both[] = {s_direct, s_smooth};
    for (int i = 0; i < 2; i++) {
        lv_obj_add_event_cb(both[i], finger, LV_EVENT_PRESSED, NULL);
        lv_obj_add_event_cb(both[i], finger, LV_EVENT_PRESSING, NULL);
        lv_obj_add_event_cb(both[i], finger, LV_EVENT_RELEASED, NULL);
    }
    lv_display_add_event_cb(lv_display_get_default(), drawn, LV_EVENT_REFR_READY, NULL);
    lv_screen_load(s_direct);
    say_touch();
    bl_set(0);
    lv_timer_create(light, 30, NULL);
}

static void tick(void) {
    if (!s_fresh) lines();
    static int led;
    led = (led + 1) % 4;
    led_set(led == 1, led == 2, led == 3);
}

void app_main(void) {
    s_check = tgxs_start();                 // does not return on a board this image is not for
    tgxs_lvgl_run(create, tick, 500);
}
```

`apps/smoketest/main/pages.h`

```c
// Target-XS - Smoketest: the two pages with the same content - one drawn directly, one with LVGL
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include "tgxs_lvgl.h"

typedef enum { LINE_RTC, LINE_IMU, LINE_TOUCH, LINE_OUT, LINES } line_t;    // the lines below the bars
typedef enum { NORMAL, GOOD, BAD } tone_t;

#define C_BG RGB565(24, 28, 36)
#define C_FG RGB565(230, 230, 230)
#define C_DIM RGB565(140, 150, 160)
#define C_OK RGB565(80, 220, 120)
#define C_DOT RGB565(255, 128, 0)

// a page: how it shows what main.c knows
typedef struct {
    void (*draw)(const char* check);                            // everything that does not change
    void (*line)(line_t l, const char* text, tone_t tone);      // a line this board does not have is left out
    void (*dot)(int x, int y);                                  // a dot on the bars, under the finger
} page_t;

extern const page_t DIRECT;         // page_direct.c: disp_fill() and disp_text(), an 8 x 16 font in whole steps
extern const page_t SMOOTH;         // page_smooth.c: LVGL

// the two screens of LVGL; that of the direct page is empty and only takes the touch
lv_obj_t* direct_screen(void);
lv_obj_t* smooth_screen(void);
```

`apps/smoketest/main/page_smooth.c`

```c
// Target-XS - Smoketest, page 2: the same content with LVGL
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Places and fonts are the regions of requires.yaml: APP_R_... and APP_F_... Nothing here decides a layout. A region a board does
// not have (when: imu) is written like any other: it is empty there and stays hidden.
#include <string.h>
#include "pages.h"

static lv_obj_t *s_screen, *s_check, *s_line[LINES], *s_bars, *s_dot;

static lv_color_t rgb(uint16_t c) { return lv_color_make((c >> 11) << 3, (c >> 5 & 0x3F) << 2, (c & 0x1F) << 3); }

static lv_obj_t* box(lv_obj_t* parent, int x, int y, int w, int h, uint32_t color) {
    lv_obj_t* o = lv_obj_create(parent);
    lv_obj_remove_style_all(o);
    lv_obj_remove_flag(o, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_pos(o, x, y);
    lv_obj_set_size(o, w, h);
    lv_obj_set_style_bg_color(o, lv_color_hex(color), 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
    return o;
}

static lv_obj_t* text(tgxs_rect_t at, const lv_font_t* font, lv_text_align_t align, uint16_t color, const char* t) {
    lv_obj_t* l = tgxs_label(s_screen, at, font, align, t);
    lv_obj_set_style_text_color(l, rgb(color), 0);
    return l;
}

static void bars(void) {
    static const struct { uint32_t c; const char* name; } BAR[8] = {{0xFFFFFF, "W"}, {0xFFFF00, "Y"}, {0x00FFFF, "C"}, {0x00FF00, "G"},
                                                                    {0xFF00FF, "M"}, {0xFF0000, "R"}, {0x0000FF, "B"}, {0x000000, "K"}};
    const tgxs_rect_t r = APP_R_BARS;
    s_bars = box(s_screen, r.x, r.y, r.w, r.h, 0);
    for (int i = 0; i < 8; i++) {
        int a = i * r.w / 8;
        lv_obj_t* l = lv_label_create(box(s_bars, a, 0, (i + 1) * r.w / 8 - a, r.h, BAR[i].c));
        lv_obj_set_style_text_color(l, i < 4 ? lv_color_black() : lv_color_white(), 0);
        lv_label_set_text(l, BAR[i].name);
        lv_obj_align(l, LV_ALIGN_TOP_MID, 0, lv_font_get_line_height(APP_F_BASE) / 4);
    }
    int size = lv_font_get_line_height(APP_F_BASE);
    s_dot = box(s_bars, 0, 0, size, size, 0);
    lv_obj_set_style_bg_color(s_dot, rgb(C_DOT), 0);
    lv_obj_set_style_radius(s_dot, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_border_color(s_dot, lv_color_white(), 0);
    lv_obj_set_style_border_width(s_dot, size / 10, 0);
    lv_obj_add_flag(s_dot, LV_OBJ_FLAG_HIDDEN);
}

// a corner of the panel, as an angle in its colour
static void corner(lv_align_t where, uint32_t color, lv_border_side_t sides) {
    int size = lv_font_get_line_height(APP_F_BASE) / 2;
    lv_obj_t* o = box(s_screen, 0, 0, size, size, 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(o, size / 5, 0);
    lv_obj_set_style_border_color(o, lv_color_hex(color), 0);
    lv_obj_set_style_border_side(o, sides, 0);
    lv_obj_align(o, where, 0, 0);
}

lv_obj_t* smooth_screen(void) {
    s_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(s_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(s_screen, rgb(C_BG), 0);
    text(APP_R_NAME, APP_F_NAME, LV_TEXT_ALIGN_CENTER, C_FG, DEV_NAME);
    text(APP_R_VERSION, APP_F_VERSION, LV_TEXT_ALIGN_CENTER, C_DIM, "Target-XS " TGXS_VERSION " " DEV_STATUS "  2/2");
    s_check = text(APP_R_CHECK, APP_F_CHECK, LV_TEXT_ALIGN_CENTER, C_OK, "");
    bars();
    s_line[LINE_RTC] = text(APP_R_RTC, APP_F_RTC, LV_TEXT_ALIGN_LEFT, C_FG, "");
    s_line[LINE_IMU] = text(APP_R_IMU, APP_F_IMU, LV_TEXT_ALIGN_LEFT, C_FG, "");
    s_line[LINE_TOUCH] = text(APP_R_TOUCH, APP_F_TOUCH, LV_TEXT_ALIGN_LEFT, C_FG, "");
    s_line[LINE_OUT] = text(APP_R_OUT, APP_F_OUT, LV_TEXT_ALIGN_LEFT, C_FG, "");
    text(APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, C_DIM, APP_COPYRIGHT);
    corner(LV_ALIGN_TOP_LEFT, 0xFF0000, LV_BORDER_SIDE_TOP | LV_BORDER_SIDE_LEFT);
    corner(LV_ALIGN_TOP_RIGHT, 0x00FF00, LV_BORDER_SIDE_TOP | LV_BORDER_SIDE_RIGHT);
    corner(LV_ALIGN_BOTTOM_LEFT, 0x0080FF, LV_BORDER_SIDE_BOTTOM | LV_BORDER_SIDE_LEFT);
    corner(LV_ALIGN_BOTTOM_RIGHT, 0xFFFFFF, LV_BORDER_SIDE_BOTTOM | LV_BORDER_SIDE_RIGHT);
    return s_screen;
}

static void draw(const char* check) { lv_label_set_text(s_check, check); }

static void line(line_t l, const char* text, tone_t tone) {
    if (!s_line[l]) return;
    if (strcmp(lv_label_get_text(s_line[l]), text) != 0) lv_label_set_text(s_line[l], text);
    lv_obj_set_style_text_color(s_line[l], rgb(tone == GOOD ? C_OK : tone == BAD ? C_DOT : C_FG), 0);
}

static void dot(int x, int y) {
    const tgxs_rect_t r = APP_R_BARS;
    int size = lv_obj_get_style_width(s_dot, 0);
    lv_obj_set_pos(s_dot, LV_CLAMP(0, x - r.x - size / 2, r.w - size), LV_CLAMP(0, y - r.y - size / 2, r.h - size));
    lv_obj_remove_flag(s_dot, LV_OBJ_FLAG_HIDDEN);
}

const page_t SMOOTH = {draw, line, dot};
```

`apps/smoketest/main/page_direct.c`

```c
// Target-XS - Smoketest, page 1: drawn directly, from the resolved layout (devapp.h)
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Every size and position comes from devapp.h, which tools/resolve.py wrote from the design in rows (requires.yaml,
// design_rows) and the board: scale, line height, the colour bars (the flexible area), the row of each line from the
// bottom. Nothing here decides a layout.
#include <stdio.h>
#include "pages.h"

#define W DEV_DISP_W
#define H DEV_DISP_H
#define S APP_SCALE                 // text scale, from the resolver
#define LH APP_LINE_H               // line height
#define BAR_Y0 APP_FLEX_Y0          // the colour bars: the flexible area, where the dot moves
#define BAR_Y1 APP_FLEX_Y1

static const uint16_t BAR_C[8] = {RGB565(255, 255, 255), RGB565(255, 255, 0), RGB565(0, 255, 255), RGB565(0, 255, 0),
                                  RGB565(255, 0, 255), RGB565(255, 0, 0), RGB565(0, 0, 255), RGB565(0, 0, 0)};
static const char* const BAR_N[8] = {"W", "Y", "C", "G", "M", "R", "B", "K"};

static int bar_x(int i) { return i * W / 8; }

// Repaint the bar area inside a rectangle (to take the dot away again), labels included.
static void bars(int x, int y, int w, int h) {
    if (y < BAR_Y0) { h -= BAR_Y0 - y; y = BAR_Y0; }
    if (y + h > BAR_Y1) h = BAR_Y1 - y;
    if (h <= 0) return;
    for (int i = 0; i < 8; i++) {
        int a = bar_x(i), b = bar_x(i + 1);
        int l = x > a ? x : a, r = x + w < b ? x + w : b;
        if (r > l) disp_fill(l, y, r - l, h, BAR_C[i]);
    }
    if (y < BAR_Y0 + 4 + LH)
        for (int i = 0; i < 8; i++)
            disp_text(bar_x(i) + (bar_x(i + 1) - bar_x(i) - 8 * S) / 2, BAR_Y0 + 4, BAR_N[i], i < 4 ? RGB565(0, 0, 0) : RGB565(255, 255, 255), BAR_C[i], S);
}

static void row(int from_bottom, const char* s, uint16_t fg) {
    if (from_bottom < 0) return;                         // a row the resolver left out
    char buf[128];
    int cols = W / (8 * S);
    snprintf(buf, sizeof buf, "%-*.*s", cols, cols, s);
    disp_text(0, H - (from_bottom + 1) * LH - 2, buf, fg, C_BG, S);
}

static void corners(void) {
    int L = 14 * S, t = 2 * S;
    disp_fill(0, 0, L, t, RGB565(255, 0, 0));           disp_fill(0, 0, t, L, RGB565(255, 0, 0));
    disp_fill(W - L, 0, L, t, RGB565(0, 255, 0));       disp_fill(W - t, 0, t, L, RGB565(0, 255, 0));
    disp_fill(0, H - t, L, t, RGB565(0, 128, 255));     disp_fill(0, H - L, t, L, RGB565(0, 128, 255));
    disp_fill(W - L, H - t, L, t, RGB565(255, 255, 255)); disp_fill(W - t, H - L, t, L, RGB565(255, 255, 255));
}

static int s_dx, s_dy;              // where the dot is; -1: nowhere

static void draw(const char* check) {
    char b[96];
    int cols = W / (8 * S);
    s_dx = -1;
    disp_fill(0, 0, W, H, C_BG);
    snprintf(b, sizeof b, "%.*s", cols - 2, DEV_NAME);
    disp_text(8 * S, 2, b, C_FG, C_BG, S);
    disp_text(8 * S, 2 + LH, "Target-XS " TGXS_VERSION " " DEV_STATUS, C_DIM, C_BG, S);
    disp_text((cols - 4) * 8 * S, 2 + LH, "1/2", C_DOT, C_BG, S);
    snprintf(b, sizeof b, "%.*s", cols - 2, check);
    disp_text(8 * S, 2 + 2 * LH, b, C_OK, C_BG, S);
    bars(0, BAR_Y0, W, BAR_Y1 - BAR_Y0);
    if (APP_COPYRIGHT_LINES == 1) row(APP_ROW_COPYRIGHT, APP_COPYRIGHT, C_DIM);
    else { row(APP_ROW_COPYRIGHT + 1, APP_COPYRIGHT_1, C_DIM); row(APP_ROW_COPYRIGHT, APP_COPYRIGHT_2, C_DIM); }
    corners();
}

static void line(line_t l, const char* text, tone_t tone) {
    static const int ROW[LINES] = {APP_ROW_RTC, APP_ROW_IMU, APP_ROW_TOUCH, APP_ROW_OUT};
    row(ROW[l], text, tone == GOOD ? C_OK : tone == BAD ? C_DOT : C_FG);
}

static void dot(int x, int y) {
    const int size = 12 * S;
    x = LV_CLAMP(0, x - size / 2, W - size);
    y = LV_CLAMP(BAR_Y0, y - size / 2, BAR_Y1 - size);
    if (x == s_dx && y == s_dy) return;
    if (s_dx >= 0) bars(s_dx, s_dy, size, size);
    disp_fill(x, y, size, size, C_DOT);
    s_dx = x;
    s_dy = y;
}

const page_t DIRECT = {draw, line, dot};

lv_obj_t* direct_screen(void) {
    lv_obj_t* s = lv_obj_create(NULL);
    lv_obj_remove_flag(s, LV_OBJ_FLAG_SCROLLABLE);
    return s;
}
```

What the resolver made of both designs for `ws28b` (from `devapp.h`; on another board the same names have other values):

```c
// resolved layout (tools/resolve.py): design smoketest on ws28b, verdict warn (report)
#define APP_LAYOUT                   1
#define APP_LANDSCAPE                0
#define APP_F_BASE                   (&tgxs_text_32)
// each region of the design: 1 where the board shows it, its place and size in pixels, its font (tgxs_lvgl.h)
#define APP_HAS_NAME                 1
#define APP_R_NAME                   ((tgxs_rect_t){19, 3, 442, 80})
#define APP_F_NAME                   (&tgxs_text_32)
#define APP_HAS_VERSION              1
#define APP_R_VERSION                ((tgxs_rect_t){14, 83, 452, 37})
#define APP_F_VERSION                (&tgxs_text_28)
#define APP_HAS_CHECK                1
#define APP_R_CHECK                  ((tgxs_rect_t){14, 120, 452, 37})
#define APP_F_CHECK                  (&tgxs_text_28)
#define APP_HAS_BARS                 1
#define APP_R_BARS                   ((tgxs_rect_t){0, 160, 480, 269})
#define APP_F_BARS                   APP_F_BASE
#define APP_HAS_TOUCH                1
#define APP_R_TOUCH                  ((tgxs_rect_t){14, 435, 452, 42})
#define APP_F_TOUCH                  (&tgxs_text_24)
#define APP_HAS_OUT                  1
#define APP_R_OUT                    ((tgxs_rect_t){14, 477, 452, 43})
#define APP_F_OUT                    (&tgxs_text_24)
#define APP_HAS_IMU                  1
#define APP_R_IMU                    ((tgxs_rect_t){14, 520, 452, 42})
#define APP_F_IMU                    (&tgxs_text_24)
#define APP_HAS_RTC                  1
#define APP_R_RTC                    ((tgxs_rect_t){14, 562, 452, 42})
#define APP_F_RTC                    (&tgxs_text_24)
#define APP_HAS_COPYRIGHT            1
#define APP_R_COPYRIGHT              ((tgxs_rect_t){14, 611, 459, 29})
#define APP_F_COPYRIGHT              (&tgxs_text_18)
#define APP_SHOWS                    0
// the page drawn directly (design_rows)
#define APP_SCALE                    2
#define APP_LINE_H                   34
#define APP_FLEX_Y0                  108
#define APP_FLEX_Y1                  430
#define APP_COPYRIGHT_LINES          2
#define APP_ROW_COPYRIGHT            0
#define APP_ROW_IMU                  4
#define APP_ROW_OUT                  2
#define APP_ROW_RTC                  5
#define APP_ROW_TOUCH                3
#define APP_COPYRIGHT_1              "(C) 2026 Thomas Walloschke,"
#define APP_COPYRIGHT_2              "secon trust consult"
#define APP_ERGO_VERDICT             "warn"
#define APP_ERGO_APPROVED            2
#define APP_ERGO_OPEN                7
#define APP_ERGO_GOVERNANCE          "TGXS-STD-ERG (example)"
```

## 12 A complete small LVGL app

The pattern for `ui: lvgl`: regions, a value that changes, a button, a setting that is kept, an optional part. Built and run for all boards in the
tests of this release.

`requires.yaml`

```yaml
# Target-XS - test app with ui: lvgl: what the emulator, the preview and the build are tried with
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: lvgl_app
name: LVGL test app
version: P1V1R1
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
optional: [backlight_dim, sound, rtc, battery]
design:
  kind: regions
  min_px: {short: 240, long: 320}
  portrait:
    - {name: title,     x: 3,  y: 2,  w: 94, h: 9,  text: {longest: "Freenove ESP32 Display", group: words}}
    - {name: value,     x: 3,  y: 14, w: 94, h: 26, text: {longest: "00:00:00"}}
    - {name: note,      x: 3,  y: 42, w: 94, h: 10, text: {longest: "Saturday, 26 September", group: words}}
    - {name: button,    x: 10, y: 60, w: 80, h: 20, touch: center, text: {longest: "taps: 000"}}
    - {name: copyright, x: 3,  y: 94, w: 95.5, h: 5}
  landscape:
    - {name: title,     x: 2,  y: 3,  w: 96, h: 10, text: {longest: "Freenove ESP32 Display", group: words}}
    - {name: value,     x: 2,  y: 15, w: 96, h: 38, text: {longest: "00:00:00"}}
    - {name: note,      x: 2,  y: 55, w: 96, h: 10, text: {longest: "Saturday, 26 September", group: words}}
    - {name: button,    x: 25, y: 69, w: 50, h: 18, touch: center, text: {longest: "taps: 000"}}
    - {name: copyright, x: 2,  y: 93, w: 96, h: 6}
  ergonomics: {profile: handheld, mode: report}
```

`main/main.c`

```c
// Target-XS - test app with ui: lvgl: a value that changes, a button that counts, both kept over a restart
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "tgxs_lvgl.h"

static lv_obj_t *s_value, *s_note, *s_taps;
static int s_count;

static void tapped(lv_event_t* e) {
    s_count++;
    lv_label_set_text_fmt(s_taps, "taps: %d", s_count);
    tgxs_save("taps", &s_count, sizeof s_count);
#if APP_FEAT_SOUND
    if (snd_default_on()) snd_beep(25);
#endif
}

static void create(void) {
    lv_obj_t* s = lv_screen_active();
    tgxs_load("taps", &s_count, sizeof s_count);
    lv_obj_set_style_text_color(tgxs_label(s, APP_R_TITLE, APP_F_TITLE, LV_TEXT_ALIGN_CENTER, DEV_ID), lv_palette_main(LV_PALETTE_GREY), 0);
    s_value = tgxs_label(s, APP_R_VALUE, APP_F_VALUE, LV_TEXT_ALIGN_CENTER, "");
    s_note = tgxs_label(s, APP_R_NOTE, APP_F_NOTE, LV_TEXT_ALIGN_CENTER, "");
    lv_obj_t* b = lv_button_create(s);
    tgxs_place(b, APP_R_BUTTON);
    lv_obj_add_event_cb(b, tapped, LV_EVENT_CLICKED, NULL);
    s_taps = lv_label_create(b);
    lv_obj_set_style_text_font(s_taps, APP_F_BUTTON, 0);
    lv_label_set_text_fmt(s_taps, "taps: %d", s_count);
    lv_obj_center(s_taps);
    tgxs_label(s, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
}

static void tick(void) {
    char b[48];
    int s = (int)(tgxs_ms() / 1000);
    lv_label_set_text_fmt(s_value, "%02d:%02d:%02d", s / 3600 % 100, s / 60 % 60, s % 60);
    if (!bat_text(b, sizeof b)) snprintf(b, sizeof b, "running since the start");
    lv_label_set_text(s_note, b);
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 200);
}
```

**With a worker, in C++.** For an app whose heart runs in real time or calculates for long: the core has no idea of board or screen and lies outside
`main/`, the worker drives it, rings connect it with the screen. The example also has a QR code, an image and a sound pattern. Files: `app/requires.yaml`,
`app/main/app.cpp`, `app/main/picture.c`, `core/counter.h`, `core/counter.cpp`.

`app/requires.yaml`

```yaml
# Target-XS - test app in C++: a shared core outside main/, a worker, a ring, sound patterns, a QR code, an image
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: cpp_app
name: C++ test app
version: P1V1R1
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
optional: [psram, multitouch, sound]
sources: [../core]
design:
  kind: regions
  min_px: {short: 240, long: 320}
  portrait:
    - {name: count,     x: 3,  y: 3,  w: 94, h: 18, text: {longest: "00000000"}}
    - {name: note,      x: 3,  y: 23, w: 94, h: 10, text: {longest: "worker 0000 ms behind"}}
    - {name: qr,        x: 10, y: 38, w: 50, h: 36}
    - {name: picture,   x: 66, y: 38, w: 30, h: 36}
    - {name: send,      x: 10, y: 78, w: 80, h: 13, touch: center, text: {longest: "sent 000"}}
    - {name: copyright, x: 3,  y: 94, w: 95.5, h: 5}
  landscape:
    - {name: count,     x: 2,  y: 3,  w: 60, h: 30, text: {longest: "00000000"}}
    - {name: note,      x: 2,  y: 36, w: 60, h: 12, text: {longest: "worker 0000 ms behind"}}
    - {name: qr,        x: 65, y: 5,  w: 33, h: 55}
    - {name: picture,   x: 2,  y: 52, w: 20, h: 36}
    - {name: send,      x: 25, y: 65, w: 45, h: 20, touch: center, text: {longest: "sent 000"}}
    - {name: copyright, x: 2,  y: 93, w: 96, h: 6}
  ergonomics: {profile: handheld, mode: report}
```

`core/counter.h`

```cpp
// Target-XS - C++ test app: the shared core, without any board or screen in it
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include <cstdint>

class Counter {
  public:
    void add(uint8_t n);
    uint32_t value() const { return value_; }

  private:
    uint32_t value_ = 0;
};
```

`app/main/app.cpp`

```cpp
// Target-XS - C++ test app: a worker counts every millisecond on the other core; the screen shows it
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <cstdio>
#include "counter.h"
#include "tgxs_lvgl.h"
#include "tgxs_worker.h"

LV_IMAGE_DECLARE(picture);

TGXS_RING(s_in, uint8_t, 8);            // screen -> worker: a number to add
TGXS_RING(s_out, uint32_t, 4);          // worker -> screen: the count

static lv_obj_t *s_count, *s_note, *s_send;
static uint32_t s_value;
static int s_sent;

static void work() {
    static Counter counter;
    int64_t next = tgxs_ms();
    for (uint32_t n = 0;; n++) {
        uint8_t add;
        while (tgxs_get(&s_in, &add)) counter.add(add);
        counter.add(1);
        uint32_t v = counter.value();
        if (n % 50 == 0) tgxs_put(&s_out, &v);
        next++;
        int64_t left = next - tgxs_ms();
        if (left > 0) tgxs_wait((int)left);
        else if (n % 100 == 0) tgxs_wait(1);
    }
}

static void send(lv_event_t*) {
    uint8_t n = 100;
    if (tgxs_put(&s_in, &n)) lv_label_set_text_fmt(s_send, "sent %d", ++s_sent);
    static const snd_step_t hello[] = {{40, 30, 0}, {120, 0, 4}};
    snd_pattern(hello, 2, true);
}

static bool swallow() { return s_value < 200; }       // the first moment after the start takes no touch

static void create() {
    lv_obj_t* s = lv_screen_active();
    s_count = tgxs_label(s, APP_R_COUNT, APP_F_COUNT, LV_TEXT_ALIGN_CENTER, "");
    s_note = tgxs_label(s, APP_R_NOTE, APP_F_NOTE, LV_TEXT_ALIGN_CENTER, "");
    lv_obj_t* qr = lv_qrcode_create(s);
    const tgxs_rect_t r = APP_R_QR;
    lv_qrcode_set_size(qr, LV_MIN(r.w, r.h));
    lv_qrcode_update(qr, "Target-XS", 9);
    lv_obj_set_pos(qr, r.x, r.y);
    lv_obj_t* p = lv_image_create(s);
    lv_image_set_src(p, &picture);
    tgxs_place(p, APP_R_PICTURE);
    lv_image_set_inner_align(p, LV_IMAGE_ALIGN_CONTAIN);
    lv_obj_t* b = lv_button_create(s);
    tgxs_place(b, APP_R_SEND);
    lv_obj_add_event_cb(b, send, LV_EVENT_CLICKED, nullptr);
    s_send = lv_label_create(b);
    lv_obj_set_style_text_font(s_send, APP_F_SEND, 0);
    lv_label_set_text(s_send, "sent 0");
    lv_obj_center(s_send);
    tgxs_label(s, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
    tgxs_touch_filter(swallow);
    if (!tgxs_worker(work, 3072)) printf("no worker\n");
    if (tgxs_worker(work, 3072)) printf("two workers\n");
}

static void tick() {
    static int64_t start = tgxs_ms();
    while (tgxs_get(&s_out, &s_value)) {}
    lv_label_set_text_fmt(s_count, "%u", (unsigned)s_value);
    int behind = (int)(tgxs_ms() - start) - (int)(s_value - s_sent * 100);
    lv_label_set_text_fmt(s_note, "worker %d ms behind", behind);
    static int n;
    if (n++ % 20 == 0) printf("count %u, behind %d ms; partition %u KB\n", (unsigned)s_value, behind, (unsigned)(tgxs_mem().app_size / 1024));
    touch_point_t t[5];
    if (touch_points(t, 5) > 1) printf("two fingers\n");
}

extern "C" void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 100);
}
```

`app/main/picture.c`

```c
// Target-XS - C++ test app: a picture as an array in the flash, 8 x 8 points in RGB565
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

#define O 0xFC00
#define B 0x18E4
static const uint16_t PX[64] = {B, B, O, O, O, O, B, B, B, O, O, O, O, O, O, B, O, O, B, O, O, B, O, O, O, O, O, O, O, O, O, O,
                                O, O, B, O, O, B, O, O, O, O, O, B, B, O, O, O, B, O, O, O, O, O, O, B, B, B, O, O, O, O, B, B};
const lv_image_dsc_t picture = {.header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_RGB565, .w = 8, .h = 8, .stride = 16},
                                .data_size = sizeof PX, .data = (const uint8_t*)PX};
```

Larger apps split `main/` into files by page and concern. A periodic change belongs into `tick`, or into an `lv_timer`; an event callback
returns at once.

**With keys, running text and a font of its own.** `fonts/` was made with `tools/mkuifont.py --own`; `approved-deviations/` holds the owner's decision
on the size of the keys on the 2.8 inch boards.

`requires.yaml`

```yaml
# Target-XS - test app: a field of keys, running text with zoom steps, a font and an approved deviation of its own
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: keys_app
name: Keys and running text
version: P1V1R1
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
fonts: fonts
design:
  kind: regions
  min_px: {short: 240, long: 320}
  portrait:
    - {name: value,     x: 3, y: 2,  w: 94, h: 15, text: {longest: "00000000", font: hex}}
    - {name: pad,       x: 3, y: 19, w: 94, h: 60.5, touch: center, keys: {cols: 4, rows: 5, gap: 1.5}, text: {longest: "CLR"}}
    - {name: help,      x: 3, y: 81, w: 94, h: 13, touch: center, text: {longest: "How it works"}}
    - {name: copyright, x: 3, y: 95, w: 95.5, h: 4.4}
    - {name: about,     x: 3, y: 2,  w: 94, h: 76, page: help, flow: {chars: 20}}
    - {name: zoom,      x: 3, y: 82, w: 94, h: 14, page: help, touch: center, keys: {cols: 3, rows: 1, gap: 2}, text: {longest: "back"}}
  landscape:
    - {name: value,     x: 2,  y: 4,  w: 46, h: 20, text: {longest: "00000000", font: hex}}
    - {name: help,      x: 2,  y: 70, w: 46, h: 18, touch: center, text: {longest: "How it works"}}
    - {name: pad,       x: 50, y: 4,  w: 48, h: 88, touch: center, keys: {cols: 4, rows: 5, gap: 1.5}, text: {longest: "CLR"}}
    - {name: copyright, x: 2,  y: 94.4, w: 96, h: 5}
    - {name: about,     x: 2,  y: 3,  w: 96, h: 74, page: help, flow: {chars: 30}}
    - {name: zoom,      x: 2,  y: 80, w: 96, h: 17, page: help, touch: center, keys: {cols: 3, rows: 1, gap: 2}, text: {longest: "back"}}
  ergonomics: {profile: handheld, mode: report}
```

`main/main.c`

```c
// Target-XS - test app: hexadecimal keys, and a page of running text in several sizes
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "tgxs_lvgl.h"

static const char* const KEYS[] = {"C", "D", "E", "F", "8", "9", "A", "B", "4", "5", "6", "7", "0", "1", "2", "3", "CLR"};
static const char ABOUT[] =
    "This page shows running text. Drag it up and down with one finger.\n\n"
    "The keys below change the size of the letters. The smallest size is still easy enough to read, so no second finger is "
    "needed to enlarge anything: a panel that feels one finger only can do all of it.\n\n"
    "After a change of the size the line that was at the top is still at the top. The text breaks anew at the edge, and there is "
    "nothing to push from left to right.\n\n"
    "The other page is a field of keys. All of them have the same size, and the last row has one key that covers all columns.";

static lv_obj_t *s_main, *s_help, *s_value, *s_flow;
static uint32_t s_hex;

static lv_obj_t* key(lv_obj_t* parent, tgxs_rect_t at, const lv_font_t* font, const char* text, lv_event_cb_t cb, intptr_t arg) {
    lv_obj_t* b = lv_button_create(parent);
    tgxs_place(b, at);
    lv_obj_set_style_pad_all(b, 0, 0);
    lv_obj_set_style_shadow_width(b, 0, 0);
    lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, (void*)arg);
    lv_obj_t* l = lv_label_create(b);
    lv_obj_set_style_text_font(l, font, 0);
    lv_label_set_text_static(l, text);
    lv_obj_center(l);
    return b;
}

static void pressed(lv_event_t* e) {
    intptr_t k = (intptr_t)lv_event_get_user_data(e);
    s_hex = k == 16 ? 0 : s_hex << 4 | (uint32_t)(k < 4 ? 12 + k : k < 8 ? 4 + k : k < 12 ? k - 4 : k - 12);
    lv_label_set_text_fmt(s_value, "%08X", (unsigned)s_hex);
}

static void show(lv_event_t* e) { lv_screen_load(lv_event_get_user_data(e)); }
static void zoom(lv_event_t* e) { tgxs_flow_zoom(s_flow, (int)(intptr_t)lv_event_get_user_data(e)); }

static void create(void) {
    s_main = lv_screen_active();
    s_help = lv_obj_create(NULL);
    lv_obj_remove_flag(s_main, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_remove_flag(s_help, LV_OBJ_FLAG_SCROLLABLE);
    s_value = tgxs_label(s_main, APP_R_VALUE, APP_F_VALUE, LV_TEXT_ALIGN_RIGHT, "00000000");
    for (int i = 0; i < 17; i++) key(s_main, tgxs_key(APP_K_PAD, i % 4, i / 4, i == 16 ? 4 : 1, 1), APP_F_PAD, KEYS[i], pressed, i);
    key(s_main, APP_R_HELP, APP_F_HELP, "How it works", show, (intptr_t)s_help);
    tgxs_label(s_main, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
    s_flow = tgxs_flow(s_help, APP_Z_ABOUT, ABOUT);
    key(s_help, tgxs_key(APP_K_ZOOM, 0, 0, 1, 1), APP_F_ZOOM, "A-", zoom, -1);
    key(s_help, tgxs_key(APP_K_ZOOM, 1, 0, 1, 1), APP_F_ZOOM, "A+", zoom, 1);
    key(s_help, tgxs_key(APP_K_ZOOM, 2, 0, 1, 1), APP_F_ZOOM, "back", show, (intptr_t)s_main);
}

static void tick(void) {
    static int n;
    if (n++ % 20 == 0) printf("keys: %08X\n", (unsigned)s_hex);
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 100);
}
```

`approved-deviations/keys_app-2in8-pad.md`

```
---
kind: approved-deviation
id: keys_app-2in8-pad
app: keys_app
boards: [ws28b, fnk0114b]
element: touch-pad
decision: accepted below the minimum
accepted: {mm: 6.2}
reason: "twenty keys on one page of a 2.8 inch panel; a second page would be worse to use"
by: the test
date: 2026-12-27
---

# Keys below 7 mm on the 2.8 inch boards

An app carries the deviations that concern only itself in the folder `approved-deviations` beside its `requires.yaml`. This one is
an example for the tests. It is frozen at 6.2 mm: a smaller key makes it lapse.

(C) 2026 Thomas Walloschke, secon trust consult
```

## 13 Building, previewing, flashing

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

## 14 Mistakes to avoid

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

## 15 What there is no interface for

In this release Target-XS gives apps no Wi-Fi, no Bluetooth, no network time, no memory card, no audio but a buzzer switched on and off, no camera, no screen
rotation, no sleep modes, and nothing for the capabilities marked "none yet" in section 4. An app must not require or promise them. If an app
needs one, say so before writing code: it is an extension of Target-XS, not of the app.

Trademarks: Waveshare, Freenove, Espressif, ESP32 and Adafruit are trademarks of their owners; LVGL is a project of LVGL Kft. This project is not
affiliated with any of them.

(C) 2026 Thomas Walloschke, secon trust consult
