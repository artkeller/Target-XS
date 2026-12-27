// Target-XS - LVGL on a board: display, touch and the loop, ready for an app's screens
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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

#ifdef __cplusplus
extern "C" {
#endif

typedef struct { int x, y, w, h; } tgxs_rect_t;                 // a region of the layout: APP_R_<REGION>

// Starts LVGL (dark theme, base font APP_F_BASE), calls create, shows the first picture, then turns the backlight
// on - unless create has called bl_set() itself, for a light of its own - and runs. Never returns.
void tgxs_lvgl_run(void (*create)(void), void (*tick)(void), int tick_ms) __attribute__((noreturn));

// Asked once when a finger comes down, before LVGL sees it. true: this touch, up to the lifting of the finger, is
// swallowed - for the first touch of a dark screen, which shall wake it and press nothing. NULL: no filter.
void tgxs_touch_filter(bool (*swallow)(void));

// Puts an object onto its region: position and size.
static inline void tgxs_place(lv_obj_t* o, tgxs_rect_t r) {
    lv_obj_set_pos(o, r.x, r.y);
    lv_obj_set_size(o, r.w, r.h);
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

#ifdef __cplusplus
}
#endif
