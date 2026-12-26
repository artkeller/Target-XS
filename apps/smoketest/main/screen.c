// Target-XS - Smoketest: the screen, drawn from the resolved layout (devapp.h); shared with the PC preview
// Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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

// a mark in a corner for the touch calibration: an L of two bars, 20 pixels long and 4 wide, into the corner
void screen_corner_mark(int x, int y, uint16_t c) {
    int L = 20, t = 4;
    int x0 = x == 0 ? 0 : W - L, y0 = y == 0 ? 0 : H - L;
    disp_fill(x0, y == 0 ? 0 : H - t, L, t, c);
    disp_fill(x == 0 ? 0 : W - t, y0, t, L, c);
}
