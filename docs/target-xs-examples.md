# Target-XS: complete examples

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

Three apps that belong to the tests of Target-XS P1V1R20, complete and as they are, and the Smoketest. For most apps `target-xs-model.md` is enough; its
section 11 has a small complete app. Take from here what your app has in common with one of these, and leave the rest: everything they use is explained
in the model. Made by `tools/mkmodel.py`.

Contents: 1 The Smoketest, explained - 2 A setting that is kept, an optional part - 3 A worker, in C++ - 4 Keys, running text, a font of its own

## 1 The Smoketest, explained

The first app of Target-XS: it shows that a board is what its file says and that each part moves. It uses every part of the interface, and it
has two pages with the same content: page 1 drawn directly in blocks, page 2 with LVGL. A tap on the top changes the page. Your app needs only the way of
page 2; page 1 is there to compare, and for boards on which LVGL itself is in doubt. These are all of its files.

| step | where | what to learn from it |
|---|---|---|
| say what is needed | `requires.yaml` | three requirements, five options; `design` in regions for page 2, `design_rows` for page 1 |
| start | `tgxs_start()`, `tgxs_lvgl_run()` | board check, buses, clock, display, touch and its calibration; it returns only on the right board |
| build a page | `smooth_screen()` | every place and font is a macro the resolver wrote: `APP_R_NAME`, `APP_F_NAME` |
| the copyright line | `APP_R_COPYRIGHT`, `APP_F_COPYRIGHT` | bottom left, micro type, `APP_COPYRIGHT` as the text |
| optional parts | `snd_pattern()`, `led_rgb()`, `imu_read()`; `if (APP_FEAT_IMU)` | used without asking, a missing part does nothing; a plain `if` only where the content differs. No `#if` anywhere |
| a part that does not answer | `tgxs_part("touch")`, `imu_read()` | said on the screen; the app goes on |
| no time | `line_rtc()` | orange, with the remedy, never a wrong time |
| what changes | `tick()`, `line()` in page_smooth.c | nothing blocks; a label is set only when its text has changed |
| two pages | `change_page()` | one LVGL screen each, `lv_screen_load()` |

`apps/smoketest/requires.yaml`

```yaml
# Target-XS - Smoketest: what the app asks of any board, and how its pages are arranged
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: smoketest
name: smoke test app
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
optional: [sound, led, imu, rtc, battery]
led: {max: 40}                          # how bright the LED gets at most, in percent as the eye sees it; the board file has a limit of its own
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
#   {board.name}, {board.id}, {board.status}, {version}, {app.name}, {app.version}, {copyright}: filled in for each board
#   away        the copyright line slides down out of the screen: after so many seconds. strip: what stays there, height in percent.
#               logo: a small PNG above the strip - at: left, center or right, or it wanders: seconds from side to side (page 2)
#               back: what brings it back - touch at the lower edge (anywhere: on the whole screen), imu: the board is moved,
#               page: another page is shown, 300: every 300 seconds. Without away: the line stays
#   align       left, center or right: of the text in show, and of the copyright line
design:
  kind: regions
  min_px: {short: 240, long: 320}       # the least screen; short is the shorter side, whichever way the board stands
  portrait:
    - {name: name,      gap: 0.5, x: 4, w: 92, h: 12.5, touch: center, text: {longest: "{board.name}", lines: 2}}   # h: 7 mm for a finger on the smallest board; x: clear of the corner marks
    - {name: version,   x: 3, w: 94, h: 5.8, text: {longest: "Target-XS {version} {board.status}  2/2", group: head}}                                  # 3 % free at the left and the right
    - {name: check,     x: 3, w: 94, h: 5.8, text: {longest: "board check passed: {board.id}", group: head}}
    - {name: bars,      gap: 0.4, x: 0, w: 100, h: rest, touch: center}
    - {name: touch,     gap: 1, x: 3, w: 94, h: 6.6, text: {longest: "touch the bars - top: page 1", group: lines}}
    - {name: out,       x: 3, w: 94, h: 6.6, text: {longest: "BL ramp  LED cycle  sound off", group: lines}}
    - {name: imu,       x: 3, w: 94, h: 6.6, when: imu, text: {longest: "IMU +0.03 -0.45 -0.94 g", group: lines}}
    - {name: rtc,       x: 3, w: 94, h: 6.6, when: rtc, text: {longest: "RTC 2026-12-26 03:40:00 +01:00", group: lines}}
    - {name: copyright, gap: 1, x: 2, w: 96, h: 4.6,
       away: &away {after: 10, strip: {h: 1, color: "#3A4450"}, logo: {file: logo.png, wander: 40},
               back: [touch, imu, page, 300]}}
  landscape:
    - {name: name,      gap: 0.5, x: 3, w: 94, h: 16.8, touch: center, text: {longest: "{board.name}"}}             # h: 7 mm for a finger on the smallest board
    - {name: version,   x: 3, w: 94, h: 7.2, text: {longest: "Target-XS {version} {board.status}  2/2", group: head}}
    - {name: check,     x: 3, w: 94, h: 7.2, text: {longest: "board check passed: {board.id}", group: head}}
    - {name: bars,      gap: 1.1, x: 0, w: 100, h: rest, touch: center}
    - {name: touch,     gap: 1, x: 2, w: 96, h: 8, text: {longest: "touch the bars - top: page 1", group: lines}}
    - {name: out,       x: 2, w: 96, h: 8, text: {longest: "BL ramp  LED cycle  sound off", group: lines}}
    - {name: rtc,       x: 2, w: 96, h: 8, when: rtc, text: {longest: "RTC 2026-12-26 03:40:00 +01:00", group: lines}}
    - {name: imu,       x: 2, w: 96, h: 8, when: imu, text: {longest: "IMU +0.03 -0.45 -0.94 g", group: lines}}
    - {name: copyright, gap: 0.4, x: 2, w: 96, h: 5.6, away: *away}         # as above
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
    static const uint8_t LED[4][3] = {{0, 0, 0}, {255, 0, 0}, {0, 255, 0}, {0, 0, 255}};      // how bright 255 is: led: in requires.yaml
    static int led;
    led = (led + 1) % 4;
    led_rgb(LED[led][0], LED[led][1], LED[led][2]);
}

void app_main(void) {
    s_check = tgxs_start();                 // does not return on a board this image is not for
    tgxs_lvgl_run(create, tick, 500);
}
```

`apps/smoketest/main/pages.h`

```c
// Target-XS - Smoketest: the two pages with the same content - one drawn directly, one with LVGL
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Every size and position comes from devapp.h, which tools/resolve.py wrote from the design in rows (requires.yaml,
// design_rows) and the board: scale, line height, the colour bars (the flexible area), the row of each line from the
// bottom. Nothing here decides a layout.
#include <stdio.h>
#include <string.h>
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

// The copyright line, or what stays in its place while it is away: LVGL does not know this page, so it is told how (away: in requires.yaml).
static void copyright(bool away) {
    int y = H - APP_COPYRIGHT_LINES * LH - 2;
    static const char* const LINE[] = {APP_COPYRIGHT, APP_COPYRIGHT_1, APP_COPYRIGHT_2};      // on one row, or on two
    if (away) {
        disp_fill(0, y, W, H - y, C_BG);
        if (APP_AWAY_STRIP_H) disp_fill(APP_R_COPYRIGHT.x, H - APP_AWAY_STRIP_H, APP_R_COPYRIGHT.w, APP_AWAY_STRIP_H, lv_color_to_u16(lv_color_hex(APP_AWAY_STRIP_COLOR)));
    } else for (int i = 0; i < APP_COPYRIGHT_LINES; i++) {
        const char* s = LINE[APP_COPYRIGHT_LINES == 1 ? 0 : i + 1];
        int left = W / (8 * S) - (int)strlen(s);                                              // blanks beside it: align: in requires.yaml
        char b[128];
        snprintf(b, sizeof b, "%*s%s", APP_A_COPYRIGHT == LV_TEXT_ALIGN_RIGHT ? left : APP_A_COPYRIGHT == LV_TEXT_ALIGN_CENTER ? left / 2 : 0, "", s);
        row(APP_ROW_COPYRIGHT + APP_COPYRIGHT_LINES - 1 - i, b, C_DIM);
    }
    corners();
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
    copyright(tgxs_is_away());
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
    tgxs_away_drawn(s, copyright);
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
#define APP_R_COPYRIGHT              ((tgxs_rect_t){10, 611, 460, 29})
#define APP_F_COPYRIGHT              (&tgxs_text_18)
#define APP_SHOWS                    0
#define APP_LIVE                     0
#define APP_A_COPYRIGHT              LV_TEXT_ALIGN_LEFT
#define APP_AWAY_LOGO                1
#define APP_AWAY_LOGO_AT             0
#define APP_AWAY_WANDER_MS           40000
#define APP_AWAY                     1
#define APP_AWAY_AFTER_MS            10000
#define APP_AWAY_EVERY_MS            300000
#define APP_AWAY_BACK                13
#define APP_AWAY_STRIP_H             6
#define APP_AWAY_STRIP_COLOR         0x3A4450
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

## 2 A setting that is kept, an optional part

The pattern for `ui: lvgl`: regions, a value that changes, a button, a setting that is kept, an optional part. Built and run for all boards in the
tests of this release.

`requires.yaml`

```yaml
# Target-XS - test app with ui: lvgl: what the emulator, the preview and the build are tried with
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "tgxs_lvgl.h"

static lv_obj_t *s_value, *s_note, *s_taps;
static int s_count;

static void tapped(lv_event_t* e) {
    s_count++;
    lv_label_set_text_fmt(s_taps, "taps: %d", s_count);
    tgxs_save("taps", &s_count, sizeof s_count);
    if (snd_default_on()) snd_beep(25);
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

## 3 A worker, in C++

For an app whose heart runs in real time or calculates for long: the core has no idea of board or screen and lies outside
`main/`, the worker drives it, rings connect it with the screen. The example also has a QR code, an image and a sound pattern. Files: `app/requires.yaml`,
`app/main/app.cpp`, `app/main/picture.c`, `core/counter.h`, `core/counter.cpp`.

`app/requires.yaml`

```yaml
# Target-XS - test app in C++: a shared core outside main/, a worker, a ring, sound patterns, a QR code, an image
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

#define O 0xFC00
#define B 0x18E4
static const uint16_t PX[64] = {B, B, O, O, O, O, B, B, B, O, O, O, O, O, O, B, O, O, B, O, O, B, O, O, O, O, O, O, O, O, O, O,
                                O, O, B, O, O, B, O, O, O, O, O, B, B, O, O, O, B, O, O, O, O, O, O, B, B, B, O, O, O, O, B, B};
const lv_image_dsc_t picture = {.header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_RGB565, .w = 8, .h = 8, .stride = 16},
                                .data_size = sizeof PX, .data = (const uint8_t*)PX};
```

## 4 Keys, running text, a font of its own

`fonts/` was made with `tools/mkuifont.py --own`; `approved-deviations/` holds the owner's decision
on the size of the keys on the 2.8 inch boards.

`requires.yaml`

```yaml
# Target-XS - test app: a field of keys, running text with zoom steps, a font and an approved deviation of its own
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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

(C) 2026 Thomas Walloschke, secon trust consult
