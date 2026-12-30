# The Target-XS model

<!-- {{HEADER}} -->

**What this file is.** The complete description of Target-XS {{VERSION}} for someone - a person or an AI - who writes an app for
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
LVGL {{LVGL}} for apps with `ui: lvgl`. Every file starts with name and purpose, version, IDs and copyright, as the files below do. The code is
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
{{CAPS}}

## 5 Boards

What an app may want to know when it is designed - never in its code. The panel is used in its natural orientation, nothing is rotated.

{{BOARDS}}

What each board has (`-`: does not have it):

{{BOARDCAPS}}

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
| `touch` | `center`, `edge` or `corner`: a check, not a switch: a finger has to hit here, so the smaller dimension must be at least {{TOUCH}}. It changes neither the look nor what a tap does (that is code) |

A region is refused when it reaches beyond the screen, overlaps another of its page, or holds a text that does not fit even in the
smallest font. A region without `text` has a place but no font: for a list, a chart, a roller.

Regions are places on the whole screen: their parent is a screen - `lv_screen_active()`, or a further page made with `lv_obj_create(NULL)` and shown with
`lv_screen_load()` - never a padded container inside one.

What the app gets (example: `ws43b`, the app of section 12):

```c
{{REGIONMACROS}}
```

`APP_F_BASE` is the font of everything without a region of its own (lists, dialogs, settings): the smallest that is easy to read on that
board. The LVGL theme already uses it.

**A field of keys** gives `APP_K_<NAME>`, and `tgxs_key(APP_K_PAD, column, row, columns, rows)` is the place of one key; the last two are over 1 for a key
that covers several. Each key is judged by its smaller side: at least {{TOUCH}}. On a 2.8 inch panel that is four columns and four rows on most
of an upright screen; more keys need a second page or a decision of the owner.

**Running text** (`flow`) gives `APP_Z_<NAME>`: the sizes the text can have on this board. The smallest is still legible, the first one shown is easy
to read. `tgxs_flow(screen, APP_Z_HELP, TEXT)` makes it, `tgxs_flow_zoom(flow, +1)` and `(flow, -1)` change the size. One finger is enough: it scrolls,
and two keys do the zooming. Use it for every text that is longer than its place, instead of a smaller font.

**Approved deviations of an app.** The owner of an app can accept one finding for this app: a file in the folder `approved-deviations` beside
`requires.yaml`, with the frozen value, reason, name and date. An AI may write it only when the owner has decided it; it never approves by itself.

**The copyright line** is the one region with a name of its own: `copyright`. It is one line at the bottom left of the main page and gets micro
type by itself - the smallest font with capitals of {{MICRO}} mm or more, so it looks equally small on every board. It needs no `text`; its width has to hold
the line (95 % of the width on an upright 2.8 inch panel), its height 4.4 % there. Being below the legibility minimum is approved for this line in every
app, permanently (governance, `all-copyright-micro`): it shows as *approved*, not as *fail*. Do not make it larger, do not leave it out, and use
micro type for nothing else.

**The verdict.** At {{VIEW}} mm viewing distance a capital letter has to reach {{MIN}} arc minutes (below: *fail*) and should reach {{REC}}
(below: *warn*). A pixel is {{PITCH}} mm wide on the boards, so the same number of pixels is not the same size. The report names each
text and each touch target. A *fail* has to be designed away - larger region, shorter text, another page; a *warn* is named and left to
the owner of the app.

A design of kind **rows** (for pages drawn without LVGL) is what page 1 of the Smoketest uses: lines of text above and below one flexible area, in one bitmap
font that is scaled in whole steps. It is shown completely in section 11.

## 7 Fonts

All from one typeface, Montserrat Medium. All digits of a font have the same width: a running time does not jump. The resolver picks them; an
app names one directly only in a style without a region (`&tgxs_text_20`).

{{FONTS}}

`tgxs_text_*` have: ASCII, Latin-1 (so also `Ä Ö Ü ä ö ü ß é ñ °`), and `– • … €`. `tgxs_num_*` have only `{{NUMCHARS}}` and the blank: a region whose
`longest` text has only these gets a number font where it is large enough. No other characters: no arrows, no emoji, no Greek or
Cyrillic. The signs of LVGL (`LV_SYMBOL_SETTINGS`, `LV_SYMBOL_BELL`, `LV_SYMBOL_LEFT`, ...) work in every `tgxs_text_*`; in the
resolver count such a sign as `W`. Their fonts are linked only where the sources show that the app draws a sign: `LV_SYMBOL_...`, or a widget that draws some
itself (keyboard, dropdown, checkbox, message box, menu, calendar, list). If a sign comes from elsewhere, write `signs: true` in the manifest.

## 8 Interface of the board: `tgxs.h`

```c
{{TGXS_H}}
```

Work beside the screen, `tgxs_worker.h`:

```c
{{WORKER_H}}
```

## 9 Interface to LVGL: `tgxs_lvgl.h`

```c
{{LVGL_H}}
```

LVGL is {{LVGL}}, colour depth 16 bit, memory from the system's heap, all standard widgets and layouts, the default theme (dark). Its names are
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
{{TIMEKEEP}}
```

`tk_zone_time()` knows {{ZONES}} zones (IANA {{IANA}}). On a board without `rtc` the time is lost at every restart until a PC sends it again, so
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
{{SMOKE_REQ}}
```

`apps/smoketest/main/main.c`

```c
{{SMOKE_MAIN}}
```

`apps/smoketest/main/pages.h`

```c
{{SMOKE_PAGES_H}}
```

`apps/smoketest/main/page_smooth.c`

```c
{{SMOKE_SMOOTH}}
```

`apps/smoketest/main/page_direct.c`

```c
{{SMOKE_DIRECT}}
```

What the resolver made of both designs for `ws28b` (from `devapp.h`; on another board the same names have other values):

```c
{{SMOKE_MACROS}}
```

## 12 A complete small LVGL app

The pattern for `ui: lvgl`: regions, a value that changes, a button, a setting that is kept, an optional part. Built and run for all boards in the
tests of this release.

`requires.yaml`

```yaml
{{LV_REQ}}
```

`main/main.c`

```c
{{LV_MAIN}}
```

**With a worker, in C++.** For an app whose heart runs in real time or calculates for long: the core has no idea of board or screen and lies outside
`main/`, the worker drives it, rings connect it with the screen. The example also has a QR code, an image and a sound pattern. Files: `app/requires.yaml`,
`app/main/app.cpp`, `app/main/picture.c`, `core/counter.h`, `core/counter.cpp`.

`app/requires.yaml`

```yaml
{{CPP_REQ}}
```

`core/counter.h`

```cpp
{{CPP_CORE}}
```

`app/main/app.cpp`

```cpp
{{CPP_MAIN}}
```

`app/main/picture.c`

```c
{{CPP_PIC}}
```

Larger apps split `main/` into files by page and concern. A periodic change belongs into `tick`, or into an `lv_timer`; an event callback
returns at once.

**With keys, running text and a font of its own.** `fonts/` was made with `tools/mkuifont.py --own`; `approved-deviations/` holds the owner's decision
on the size of the keys on the 2.8 inch boards.

`requires.yaml`

```yaml
{{KEYS_REQ}}
```

`main/main.c`

```c
{{KEYS_MAIN}}
```

`approved-deviations/keys_app-2in8-pad.md`

```
{{KEYS_DEV}}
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
