// Target-XS - Smoketest: the two pages with the same content - one drawn directly, one with LVGL
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
