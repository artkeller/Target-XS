// Target-XS - Smoketest: the screen, drawn from the resolved layout (devapp.h)
// Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include "hal.h"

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
void screen_corner_mark(int x, int y, uint16_t c);
