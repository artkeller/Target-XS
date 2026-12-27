# The Target-XS model

<!-- Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

**What this file is.** The complete description of Target-XS P1V1R9 for someone - a person or an AI - who writes an app for
it without having the repository at hand. It is made by `tools/mkmodel.py` from the sources of this release: the interfaces, the
tables and the example below are the real files, not a retelling. Where this file and your general knowledge of ESP32 boards
disagree, this file is right. What is not in it does not exist: do not invent functions, macros, fonts or capabilities.

Contents: 1 The idea - 2 What an app consists of - 3 The manifest - 4 Capabilities - 5 Boards - 6 Design and resolver -
7 Fonts - 8 Interface of the board - 9 Interface to LVGL - 10 Time, battery, settings - 11 The complete Smoketest, explained -
12 A complete small LVGL app - 13 Building, previewing, flashing - 14 Mistakes to avoid - 15 What there is no interface for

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
  main/                 the C sources: every .c in here is compiled; headers beside them
  sdkconfig.app         only if ESP-IDF settings differ from the common ones; usually not there
  README.md, VERSION.md, NOTICE.md, LICENSE
```

**There are no build files**: no CMakeLists.txt, no partition table, no idf_component.yml. Target-XS brings the project around the app.
`out/`, `firmware/` and `preview/` are made by the tools. The language is C (C17, GNU extensions), the framework ESP-IDF 5.5.6, with
LVGL 9.4.0 for apps with `ui: lvgl`. Every file starts with name and purpose, version, IDs and copyright, as the files below do. The code is
compiled with `-Wall -Wextra`; it has to be free of warnings.

## 3 The manifest

`requires.yaml` is checked strictly: an unknown key is an error.

| key | needed | meaning |
|---|---|---|
| `app` | yes | short name: `a-z 0-9 _`, 2 to 24 characters; names the images and the app's settings |
| `name` | yes | the name for people |
| `version` | yes | `P<phase>V<version>R<release>`, e.g. `P1V1R1` |
| `ui` | for LVGL | `lvgl`, or `draw` (the default: `disp_fill` and `disp_text`, as the Smoketest) |
| `copyright` | for LVGL | the line the app shows at the bottom left, as `APP_COPYRIGHT` |
| `requires` | yes | capabilities without which the app makes no sense; always at least `[display, backlight, touch]` |
| `optional` | no | capabilities the app uses where they are; each one inside `#if APP_FEAT_<NAME>` in the code |
| `note` | no | text |
| `design` | for LVGL | the basic design, section 6 |

Put into `requires` only what the app is pointless without: each entry costs boards. A clock without an RTC is still a clock, so `rtc`
belongs into `optional`.

## 4 Capabilities

| name | what | interface for apps |
|---|---|---|
| `display` | a display | LVGL, or `disp_fill`, `disp_text` |
| `backlight` | a backlight that can be switched | `bl_set` |
| `backlight_dim` | a dimmable backlight | `bl_set` with values between; `bl_dimmable()` |
| `touch` | a touch controller | LVGL's events, or `touch_read` |
| `sound` | a buzzer or a speaker | `snd_beep`, `snd_default_on` |
| `led` | an RGB LED | `led_set` |
| `imu` | a motion sensor | `imu_read` |
| `rtc` | a real-time clock | `tk_local`; the time survives a restart |
| `rtc_battery` | a battery of its own for the real-time clock | `tk_battery`, `tk_battery_text` |
| `psram` | external RAM beside the chip's own (PSRAM) | nothing to call: more memory for `malloc` |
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
| `fnk0114b` | Freenove ESP32 Display 2.8" FNK0114B | 240 x 320, portrait | 2.8 in, 143 ppi | resistive, 1 point | esp32, 4 MB flash, no PSRAM |
| `fnk0114s` | Freenove ESP32 Display 4.0" FNK0114S | 320 x 480, portrait | 4.0 in, 144 ppi | resistive, 1 point | esp32, 4 MB flash, no PSRAM |
| `ws28b` | Waveshare ESP32-S3-Touch-LCD-2.8B | 480 x 640, portrait | 2.8 in, 286 ppi | capacitive, 5 points | esp32s3, 16 MB flash, 8 MB PSRAM |
| `ws43b` | Waveshare ESP32-S3-Touch-LCD-4.3B | 800 x 480, landscape | 4.3 in, 217 ppi | capacitive, 5 points | esp32s3, 16 MB flash, 8 MB PSRAM |

What each board has (`-`: does not have it):

| id | `display` | `backlight` | `backlight_dim` | `touch` | `sound` | `led` | `imu` | `rtc` | `rtc_battery` | `psram` | `battery` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `fnk0114b` | yes | yes | yes | yes | yes | yes | - | - | - | - | - |
| `fnk0114s` | yes | yes | yes | yes | yes | yes | - | - | - | - | - |
| `ws28b` | yes | yes | yes | yes | yes | - | yes | yes | yes | yes | yes |
| `ws43b` | yes | yes | - | yes | - | - | - | yes | yes | yes | - |

`fnk0114b` and `fnk0114s` have 4 MB flash and no PSRAM: about 250 KB of free memory while a small LVGL app runs. Images and canvases of
the size of the screen do not fit there (240 x 320 x 2 bytes are 150 KB in one piece). An app image may have 1.5 MB on every board; a
small LVGL app with four fonts takes about 1 MB.

## 6 Design and resolver

A design of kind **regions** (for `ui: lvgl`) divides the screen into named areas, in percent of width and height, once for upright panels
(`portrait`) and once for wide ones (`landscape`). An app gives both, with the same region names.

```yaml
design:
  kind: regions
  min_px: {short: 240, long: 320}         # the least resolution the design works on
  portrait:
    - {name: time, x: 4, y: 12, w: 92, h: 30, text: {longest: "00:00:00"}}
    - {name: ok,   x: 60, y: 70, w: 36, h: 14, touch: edge, text: {longest: "Save", group: buttons}}
  landscape:
    - ...
  ergonomics: {profile: handheld, mode: report}
```

| key of a region | meaning |
|---|---|
| `name` | `a-z 0-9 _`; becomes `APP_R_<NAME>`, `APP_F_<NAME>`, `APP_HAS_<NAME>` |
| `x`, `y`, `w`, `h` | percent of the screen; `x + w` and `y + h` at most 100 |
| `page` | regions of one page must not overlap; those of different pages may. Default: `main`. One page is one LVGL screen or tab |
| `when` | a capability: the region exists only where it is built in, else `APP_HAS_<NAME>` is 0 and its other macros do not exist |
| `text.longest` | the widest text the region will ever show; the resolver takes the largest font it fits in. Too short here means cut off on the board |
| `text.lines` | lines of text in the region, default 1 |
| `text.group` | regions of one group get the same font, the smallest of theirs |
| `text.max_px` | no larger font than this |
| `touch` | `center`, `edge` or `corner`: a touch target and where it lies; at least 7 mm (center), 9 mm (edge), 12 mm (corner) in its smaller dimension |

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
#define APP_R_COPYRIGHT              ((tgxs_rect_t){8, 437, 784, 38})
#define APP_F_COPYRIGHT              (&tgxs_text_28)
#define APP_ERGO_VERDICT             "ok"
#define APP_ERGO_APPROVED            0
#define APP_ERGO_OPEN                0
#define APP_ERGO_GOVERNANCE          "TGXS-STD-ERG (example)"
```

`APP_F_BASE` is the font of everything without a region of its own (lists, dialogs, settings): the smallest that is easy to read on that
board. The LVGL theme already uses it.

**The verdict.** At 300 mm viewing distance a capital letter has to reach 16 arc minutes (below: *fail*) and should reach 22
(below: *warn*). A pixel is 0.089 to 0.178 mm wide on the boards, so the same number of pixels is not the same size. The report names each
text and each touch target. A *fail* has to be designed away - larger region, shorter text, another page; a *warn* is named and left to
the owner of the app.

A design of kind **rows** (for `ui: draw`) is what the Smoketest uses: lines of text above and below one flexible area, in one bitmap
font that is scaled in whole steps. It is shown completely in section 11.

## 7 Fonts

All from one typeface, Montserrat Medium. All digits of a font have the same width: a running time does not jump. The resolver picks them; an
app names one directly only in a style without a region (`&tgxs_text_20`).

| font | capital, px | line, px | digit, px wide |
|---|---|---|---|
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
resolver count such a sign as `W`.

## 8 Interface of the board: `tgxs.h`

```c
// Target-XS - the interface for apps: everything an app may use of a board
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app includes this header (and tgxs_lvgl.h with ui: lvgl) and nothing below it: no pins, no buses, no chips.
// What a board has is decided before the build: APP_FEAT_<CAPABILITY> is 1 where the app asks for the capability
// and the board has it, else 0 - and then the functions of that part do not exist. So every use of an optional
// part stands inside "#if APP_FEAT_...". Whether a built-in part answers is told at run time by tgxs_part().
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
#if APP_FEAT_SOUND
void snd_beep(int ms);              // returns after the beep: keep it short (25..80 ms)
bool snd_default_on(void);          // the board file's word on whether sound is on without being asked for
#endif
#if APP_FEAT_LED
void led_set(int r, int g, int b);  // 0 or 1 each
#endif

// ---- motion sensor: acceleration in g ------------------------------------------------------------------------
#if APP_FEAT_IMU
bool imu_read(float* x, float* y, float* z);
#endif

// ---- time: timekeep.h --------------------------------------------------------------------------------------------
// tk_local(), tk_zone_time(), tk_now() work on every board; with "rtc" the time survives a restart, without it a PC
// has to send it again ("factory settime"). bat_text() (battery.h): the battery as a line, where something measures it.

// ---- drawing without LVGL (ui: draw): RGB565 colours, the panel's own orientation, an 8 x 16 font ------------------
#define RGB565(r, g, b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))
void disp_fill(int x, int y, int w, int h, uint16_t c);
void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale);
bool touch_read(int* x, int* y);    // a finger is down, at these pixels
```

## 9 Interface to LVGL: `tgxs_lvgl.h`

```c
// Target-XS - LVGL on a board: display, touch and the loop, ready for an app's screens
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app with "ui: lvgl" in its manifest has two functions and hands them over at the end of app_main():
//   create   builds the screens, once
//   tick     brings them up to date, every tick_ms milliseconds
// Both, and every event callback, run in one task: no locks, no tasks of the app's own, and nothing that waits.
#pragma once
#include "lvgl.h"
#include "tgxs.h"
#include "tgxs_fonts.h"

typedef struct { int x, y, w, h; } tgxs_rect_t;                 // a region of the layout: APP_R_<REGION>

// Starts LVGL (dark theme, base font APP_F_BASE), calls create, shows the first picture, then turns the backlight
// on and runs. Never returns.
void tgxs_lvgl_run(void (*create)(void), void (*tick)(void), int tick_ms) __attribute__((noreturn));

// Puts an object onto its region: position and size.
static inline void tgxs_place(lv_obj_t* o, tgxs_rect_t r) {
    lv_obj_set_pos(o, r.x, r.y);
    lv_obj_set_size(o, r.w, r.h);
}

// A label on its region: this font, the text in the middle of the region, long text ends in dots.
static inline lv_obj_t* tgxs_label(lv_obj_t* parent, tgxs_rect_t r, const lv_font_t* font, lv_text_align_t align, const char* text) {
    lv_obj_t* box = lv_obj_create(parent);
    lv_obj_remove_style_all(box);
    lv_obj_remove_flag(box, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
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
```

LVGL is 9.4.0, colour depth 16 bit, memory from the system's heap, all standard widgets and layouts, the default theme (dark). Its names are
those of LVGL 9: `lv_screen_active()`, `lv_screen_load()`, `lv_button_create()`, `lv_obj_remove_flag()`, `lv_label_set_text_fmt()`,
`lv_obj_add_event_cb()`, `lv_timer_create()`, `lv_display_get_inactive_time(NULL)`. Not available: files and image decoders, further fonts,
TinyTTF, external input devices. Never call `lv_init()`, `lv_timer_handler()`, `lv_tick_*` or display functions: `tgxs_lvgl_run()` does.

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
```

`tk_zone_time()` knows 598 zones (IANA 2026f). On a board without `rtc` the time is lost at every restart until a PC sends it again, so
"no time" is a normal state there, not an error. From `battery.h`:

```c
// "BAT 3.87 V discharging ~3 h", "BAT 3.87 V 64% -8.3%/h", "BAT not connected"; false: nothing measures it
bool bat_text(char* out, int n);
```

It may stand outside `#if APP_FEAT_BATTERY`: a board without the capability can have a battery gauge its user added.

Settings: `tgxs_load()` and `tgxs_save()`. Keep them in one struct with a version field first; a struct that has changed its size is not
loaded, so the app starts with its defaults:

```c
typedef struct { int version; int brightness; bool h24; } settings_t;
static settings_t s_set = {1, 100, true};
settings_t kept;
if (tgxs_load("settings", &kept, sizeof kept) && kept.version == 1) s_set = kept;
```

## 11 The complete Smoketest, explained

The first app of Target-XS: it shows that a board is what its file says and that each part moves. It draws without LVGL and uses every part of
the interface. These are all of its files.

| step | where | what to learn from it |
|---|---|---|
| say what is needed | `requires.yaml` | three requirements, five options; the design in rows on an abstract screen of 240 x 320 |
| start | `tgxs_start()` | one call: board check, buses, clock, display, touch and its calibration; it returns only on the right board |
| draw the static part | `screen_draw_static()` | every size and position is a macro the resolver wrote: `APP_SCALE`, `APP_LINE_H`, `APP_FLEX_Y0`, `APP_ROW_...` |
| optional parts | `#if APP_FEAT_SOUND`, `_LED`, `_IMU`, `_RTC` | around the function, its call and its line on the screen alike |
| a part that does not answer | `tgxs_part("touch")`, `imu_read()` | said on the screen; the app goes on |
| no time | `rtc_line()` | orange, with the remedy, never a wrong time |
| the loop | `touch_read()`, `tgxs_care()`, `tgxs_wait()` | one task, nothing blocks for long, `tgxs_care()` in every round |

`apps/smoketest/requires.yaml`

```yaml
# Target-XS - what the smoke test app needs from a board, and its basic design
# Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: smoketest
name: smoke test app
requires: [display, backlight, touch]
optional: [sound, led, imu, rtc, battery]
note: >
  A board without touch is not a board for this app: it is skipped at build time, with the reason, and has
  no image in the release. A battery gauge a user added (catalog/options) is used when the board's profile names it. Sound, LED, motion sensor and RTC are built in only where the board has them.

# The basic design, on an abstract screen of 240 x 320: the app knows its proportions and the least
# resolution it needs, not the size of the real panel. tools/resolve.py maps it to each board and judges the
# result by the internal standard of governance/ (standards/ergonomics/), with its approved deviations.
design:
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
    - {name: touch, rows: 1, chars: 31} # "touch: put a finger on the bars"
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
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One program for every board, and the example of how an app uses Target-XS. It knows no pin, no chip and no size:
//   - what it needs and can use is in requires.yaml. Display, backlight and touch are required; sound, LED, motion
//     sensor, RTC and battery voltage are built in only where the board has them (#if APP_FEAT_...);
//   - its layout is not decided here: tools/resolve.py maps the design in requires.yaml to the board and writes it
//     into devapp.h; screen.c draws from it;
//   - tgxs_start() checks the board, starts every part and returns only when the app may go on; tgxs_care() reports.
// What it shows: colour bars with names, board name, version and test status, a marker in each corner; a dot that
// follows the finger, with its coordinates; a backlight ramp at start, the RGB LED cycling, a beep at start and on
// each touch; one line each for the motion sensor and the RTC. The RTC line is local time; the app says itself when
// its clock must be set, whether the RTC battery holds, and how the lithium battery is doing.
#include <stdio.h>
#include "screen.h"
#include "tgxs.h"

// the colour bars with a dot on them that follows the finger
static void dot(int x, int y) {
    static int dx = -1, dy;
    const int size = 12 * S;
    int cx = x - size / 2, cy = y - size / 2;
    if (cy < BAR_Y0) cy = BAR_Y0;
    if (cy + size > BAR_Y1) cy = BAR_Y1 - size;
    if (cx < 0) cx = 0;
    if (cx + size > W) cx = W - size;
    if (cx == dx && cy == dy) return;
    if (dx >= 0) screen_bars_repaint(dx, dy, size, size);
    disp_fill(cx, cy, size, size, C_DOT);
    dx = cx;
    dy = cy;
}

#if APP_FEAT_IMU
static void imu_line(void) {
    char b[48];
    float x, y, z;
    if (imu_read(&x, &y, &z)) snprintf(b, sizeof b, "IMU %+.2f %+.2f %+.2f g", x, y, z);
    else snprintf(b, sizeof b, "IMU: no answer");
    screen_line(APP_ROW_IMU, b, C_FG);
    static int n;
    if (n++ % 10 == 0) printf("%s\n", b);      // every 5 s on the console as well
}
#endif

#if APP_FEAT_RTC
// One line in turns of eight seconds: the time, read from the RTC and orange when it cannot be relied on; two seconds
// whether the RTC battery holds, as soon as that is known; two seconds the lithium battery, where something measures it.
static void rtc_line(void) {
    char b[64], t[48];
    int turn = (int)(tgxs_ms() / 1000 % 8);
    bool answered, good = tk_rtc_text(t, sizeof t, &answered);
    if (turn >= 6 && bat_text(b, sizeof b)) screen_line(APP_ROW_RTC, b, C_FG);
    else if (turn >= 4 && turn < 6 && answered && tk_battery() != CELL_UNKNOWN)
        screen_line(APP_ROW_RTC, tk_battery_text(), tk_battery() == CELL_OK ? C_OK : C_DOT);
    else {
        snprintf(b, sizeof b, "RTC%s %s", answered ? "" : ":", answered ? t : "no answer");
        screen_line(APP_ROW_RTC, b, good ? C_FG : C_DOT);
    }
}
#endif

void app_main(void) {
    const char* check = tgxs_start();           // does not return on a board this image is not for
    screen_draw_static(check);

    // backlight ramp, or blinking where it cannot be dimmed
    if (bl_dimmable())
        for (int p = 0; p <= 100; p += 2) { bl_set(p); tgxs_wait(30); }
    else
        for (int i = 0; i < 3; i++) { bl_set(100); tgxs_wait(300); bl_set(0); tgxs_wait(200); }
    bl_set(100);

    char b[96];
    int n = snprintf(b, sizeof b, "BL %s", bl_dimmable() ? "ramp" : "on/off");
#if APP_FEAT_LED
    n += snprintf(b + n, sizeof b - n, "  LED cycle");
#endif
#if APP_FEAT_SOUND
    bool beep = snd_default_on();
    if (beep) snd_beep(80);
    n += snprintf(b + n, sizeof b - n, "  sound %s", beep ? "on" : "off");
#endif
    (void)n;
    screen_line(APP_ROW_OUT, b, C_FG);
    bool touch = tgxs_part("touch")[0] == 'o';  // "ok" or "no answer"
    screen_line(APP_ROW_TOUCH, touch ? "touch: put a finger on the bars" : "touch: no answer", C_FG);

    bool was_down = false;
    int64_t next = 0;
    for (;;) {
        int x, y;
        bool down = touch && touch_read(&x, &y);
        if (down) {
            dot(x, y);
            snprintf(b, sizeof b, "touch x %d y %d", x, y);
            screen_line(APP_ROW_TOUCH, b, C_FG);
            if (!was_down) printf("%s\n", b);
#if APP_FEAT_SOUND
            if (beep && !was_down) snd_beep(25);
#endif
        }
        was_down = down;
        if (tgxs_ms() >= next) {                // twice a second
            next = tgxs_ms() + 500;
#if APP_FEAT_LED
            static int led;
            led = (led + 1) % 4;
            led_set(led == 1, led == 2, led == 3);
#endif
#if APP_FEAT_IMU
            imu_line();
#endif
#if APP_FEAT_RTC
            rtc_line();
#endif
        }
        tgxs_care();
        tgxs_wait(15);
    }
}
```

`apps/smoketest/main/screen.h`

```c
// Target-XS - Smoketest: the screen, drawn from the resolved layout (devapp.h)
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include "tgxs.h"

#define W DEV_DISP_W
#define H DEV_DISP_H
#define S APP_SCALE                 // text scale, from the resolver
#define LH APP_LINE_H               // line height
#define BAR_Y0 APP_FLEX_Y0          // the colour bars: the flexible area, where the dot moves
#define BAR_Y1 APP_FLEX_Y1

#define C_BG RGB565(24, 28, 36)
#define C_FG RGB565(230, 230, 230)
#define C_DIM RGB565(140, 150, 160)
#define C_OK RGB565(80, 220, 120)
#define C_DOT RGB565(255, 128, 0)

void screen_draw_static(const char* reason);
void screen_bars_repaint(int x, int y, int w, int h);
void screen_line(int row_from_bottom, const char* s, uint16_t fg);   // a row below -1: not shown
```

`apps/smoketest/main/screen.c`

```c
// Target-XS - Smoketest: the screen, drawn from the resolved layout (devapp.h); shared with the PC preview
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Every size and position comes from devapp.h, which tools/resolve.py wrote from the app's basic design
// (apps/smoketest/requires.yaml, design:) and the board: scale, line height, the colour bars (the flexible
// area), the row of each line from the bottom. Nothing here decides a layout. The same file is built for
// the board and for tools/preview.py, which draws into a picture instead of a panel.
#include <stdio.h>
#include <string.h>
#include "screen.h"

#if !APP_LAYOUT
#error "no resolved layout in devapp.h: the app's design: block is missing or tgxs gen ran without --app"
#endif

static const uint16_t BAR_C[8] = {RGB565(255, 255, 255), RGB565(255, 255, 0), RGB565(0, 255, 255), RGB565(0, 255, 0),
                                  RGB565(255, 0, 255), RGB565(255, 0, 0), RGB565(0, 0, 255), RGB565(0, 0, 0)};
static const char* BAR_N[8] = {"W", "Y", "C", "G", "M", "R", "B", "K"};

static int bar_x(int i) { return i * W / 8; }

// Repaint the bar area inside a rectangle (to take the dot away again), labels included.
void screen_bars_repaint(int x, int y, int w, int h) {
    if (y < BAR_Y0) { h -= BAR_Y0 - y; y = BAR_Y0; }
    if (y + h > BAR_Y1) h = BAR_Y1 - y;
    if (h <= 0) return;
    for (int i = 0; i < 8; i++) {
        int a = bar_x(i), b = bar_x(i + 1);
        int l = x > a ? x : a, r = x + w < b ? x + w : b;
        if (r > l) disp_fill(l, y, r - l, h, BAR_C[i]);
    }
    if (y < BAR_Y0 + 4 + LH)
        for (int i = 0; i < 8; i++) {
            uint16_t fg = i < 4 ? RGB565(0, 0, 0) : RGB565(255, 255, 255);
            disp_text(bar_x(i) + (bar_x(i + 1) - bar_x(i) - 8 * S) / 2, BAR_Y0 + 4, BAR_N[i], fg, BAR_C[i], S);
        }
}

void screen_line(int row_from_bottom, const char* s, uint16_t fg) {
    if (row_from_bottom < 0) return;                     // a row the resolver left out
    int y = H - (row_from_bottom + 1) * LH - 2;
    char buf[128];
    int cols = W / (8 * S);
    snprintf(buf, sizeof buf, "%-*.*s", cols, cols, s);
    disp_text(0, y, buf, fg, C_BG, S);
}

static void corners(void) {
    int L = 14 * S, t = 2 * S;
    disp_fill(0, 0, L, t, RGB565(255, 0, 0));           disp_fill(0, 0, t, L, RGB565(255, 0, 0));
    disp_fill(W - L, 0, L, t, RGB565(0, 255, 0));       disp_fill(W - t, 0, t, L, RGB565(0, 255, 0));
    disp_fill(0, H - t, L, t, RGB565(0, 128, 255));     disp_fill(0, H - L, t, L, RGB565(0, 128, 255));
    disp_fill(W - L, H - t, L, t, RGB565(255, 255, 255)); disp_fill(W - t, H - L, t, L, RGB565(255, 255, 255));
}

void screen_draw_static(const char* reason) {
    disp_fill(0, 0, W, H, C_BG);
    char b[96];
    int cols = W / (8 * S);
    snprintf(b, sizeof b, "%.*s", cols - 2, DEV_NAME);
    disp_text(8 * S, 2, b, C_FG, C_BG, S);
    snprintf(b, sizeof b, "Target-XS %s  %s", TGXS_VERSION, DEV_STATUS);
    disp_text(8 * S, 2 + LH, b, C_DIM, C_BG, S);
    snprintf(b, sizeof b, "%.*s", cols - 2, reason);
    disp_text(8 * S, 2 + 2 * LH, b, C_OK, C_BG, S);
    screen_bars_repaint(0, BAR_Y0, W, BAR_Y1 - BAR_Y0);
    if (APP_COPYRIGHT_LINES == 1) screen_line(APP_ROW_COPYRIGHT, APP_COPYRIGHT, C_DIM);
    else { screen_line(APP_ROW_COPYRIGHT + 1, APP_COPYRIGHT_1, C_DIM); screen_line(APP_ROW_COPYRIGHT, APP_COPYRIGHT_2, C_DIM); }
    corners();
}
```

What the resolver made of the design for `ws28b` (from `devapp.h`; on another board the same names have other values):

```c
// resolved layout (tools/resolve.py): design smoketest on ws28b, verdict warn (report)
#define APP_LAYOUT                   1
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
#define APP_ERGO_VERDICT             "warn"
#define APP_ERGO_APPROVED            1
#define APP_ERGO_OPEN                2
#define APP_ERGO_GOVERNANCE          "TGXS-STD-ERG (example)"
#define APP_COPYRIGHT                "(C) 2026 Thomas Walloschke, secon trust consult"
#define APP_COPYRIGHT_1              "(C) 2026 Thomas Walloschke,"
#define APP_COPYRIGHT_2              "secon trust consult"
```

## 12 A complete small LVGL app

The pattern for `ui: lvgl`: regions, a value that changes, a button, a setting that is kept, an optional part. Built and run for all boards in the
tests of this release.

`requires.yaml`

```yaml
# Target-XS - test app with ui: lvgl: what the emulator, the preview and the build are tried with
# Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
    - {name: copyright, x: 1,  y: 88, w: 98, h: 11, text: {longest: "(C) 2026 Thomas Walloschke, secon trust consult", lines: 2}}
  landscape:
    - {name: title,     x: 2,  y: 3,  w: 96, h: 10, text: {longest: "Freenove ESP32 Display", group: words}}
    - {name: value,     x: 2,  y: 15, w: 96, h: 38, text: {longest: "00:00:00"}}
    - {name: note,      x: 2,  y: 55, w: 96, h: 10, text: {longest: "Saturday, 26 September", group: words}}
    - {name: button,    x: 25, y: 69, w: 50, h: 18, touch: center, text: {longest: "taps: 000"}}
    - {name: copyright, x: 1,  y: 91, w: 98, h: 8,  text: {longest: "(C) 2026 Thomas Walloschke, secon trust consult"}}
  ergonomics: {profile: handheld, mode: report}
```

`main/main.c`

```c
// Target-XS - test app with ui: lvgl: a value that changes, a button that counts, both kept over a restart
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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

Larger apps split `main/` into files by page and concern. A periodic change belongs into `tick`, or into an `lv_timer`; an event callback
returns at once.

## 13 Building, previewing, flashing

Done by the person who has the repository, from the folder of Target-XS; the app lies beside it. An AI without these tools asks for the
output and works from it.

```
./factory.sh fits ../my-app                       which boards the app fits, its layout and the ergonomic verdict on each
./factory.sh preview ../my-app                    the real app on the PC: a picture per board, all boards at true size
        --no-time                                 on a board whose clock is not set
        --tap 50,70@500 --shot settings@900       a finger at 50 % / 70 % after 500 ms, a further picture after 900 ms
./build.sh --app ../my-app ws28b                  one board
./build.sh --app ../my-app --all                  every board it fits, and the release list
factory.cmd flash --app ../my-app                 finds out the board, flashes the image for it, sets the clock (Linux: ./factory.sh)
factory.cmd log                                   what the board writes on its console
```

The preview runs `app_main()` in simulated time, with the clock at 2026-12-26 16:45:07 in Europe/Berlin, and reports labels whose text is cut
off as findings. `preview` and `build.sh` run on Linux (or WSL); the rest of `factory` on Windows as well (`factory.cmd`).

## 14 Mistakes to avoid

- Pixel numbers, fixed font sizes or percentages computed in the code instead of regions. (Paddings and line widths of a few pixels are fine,
  derived from the font: `lv_font_get_line_height(APP_F_BASE) / 2`.)
- `#if` on `DEV_ID`, `DEV_DISP_W` or a chip. `DEV_` macros other than `DEV_ID`, `DEV_NAME` and `DEV_STATUS` as texts are not for apps.
- A `longest` text that is not the longest: dates, weekdays and months in the app's language, two-digit values, units, "no time".
- An optional part used without `#if APP_FEAT_...`: it does not link on a board without it.
- Tasks, queues, mutexes, `vTaskDelay()` or `tgxs_wait()` in an LVGL app: `create`, `tick` and callbacks run in one task and return at once.
- Setting a label's text in every `tick` although it has not changed: it is drawn again each time. Compare first.
- `tgxs_save()` in `tick`: flash wears out. Save when the user has changed something.
- Showing 00:00 or 1970 when `tk_local()` returns false.
- A stand-in for a part that is missing ("sound: not available"). What is not there is not mentioned.
- `snprintf` into a buffer that could be too short: the compiler counts and stops the build. Size buffers generously.
- CMakeLists.txt, sdkconfig.defaults, Arduino code (`setup()`, `loop()`), other display libraries.

## 15 What there is no interface for

In this release Target-XS gives apps no Wi-Fi, no Bluetooth, no network time, no memory card, no audio but the beep, no camera, no screen
rotation, no sleep modes, and nothing for the capabilities marked "none yet" in section 4. An app must not require or promise them. If an app
needs one, say so before writing code: it is an extension of Target-XS, not of the app.

Trademarks: Waveshare, Freenove, Espressif, ESP32 and Adafruit are trademarks of their owners; LVGL is a project of LVGL Kft. This project is not
affiliated with any of them.

(C) 2026 Thomas Walloschke, secon trust consult
