// Target-XS - board: the calibration's pictures; the PC preview draws with the same file
// Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "hal.h"

#if DEV_TOUCH_CALIBRATE
#define W DEV_DISP_W
#define H DEV_DISP_H
#define SHORT (W < H ? W : H)
#define S (SHORT / 240 > 0 ? SHORT / 240 : 1)       // the 8 x 16 font on a base of 240 pixels
#define FG RGB565(230, 230, 230)
#define DIM RGB565(140, 150, 160)

void cal_screen(void) {
    disp_fill(0, 0, W, H, CAL_BG);
    disp_text(8, H / 2 - 8 * S, "tap the corner", FG, CAL_BG, S);
    disp_text(8, H / 2 + 12 * S, "(stylus, right into it)", DIM, CAL_BG, S);
}

void cal_words(int line, const char* s) {
    char b[24];
    snprintf(b, sizeof b, "%-20s", s);
    disp_text(8, H / 2 + (line ? 60 : 36) * S, b, FG, CAL_BG, S);
}

// a mark in a corner: an L of two bars, 20 pixels long and 4 wide, into the corner
void cal_corner(int x, int y, uint16_t c) {
    int L = 20, t = 4;
    int x0 = x == 0 ? 0 : W - L, y0 = y == 0 ? 0 : H - L;
    disp_fill(x0, y == 0 ? 0 : H - t, L, t, c);
    disp_fill(x == 0 ? 0 : W - t, y0, t, L, c);
}
#endif
