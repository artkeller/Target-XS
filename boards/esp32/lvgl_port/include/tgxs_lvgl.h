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
