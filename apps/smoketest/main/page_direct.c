// Target-XS - Smoketest, page 1: drawn directly, from the resolved layout (devapp.h)
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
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
