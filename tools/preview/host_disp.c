// Target-XS - PC preview: the display calls of the apps, drawn into a picture instead of a panel
// Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// disp_fill and disp_text as the board's disp.c does them (same clipping, same glyph scaling), into an
// RGB565 frame of the panel's size. preview_save writes it as raw little-endian RGB565.
#include <stdio.h>
#include <stdlib.h>
#include "hal.h"

extern const uint8_t font8x16[95][16];
static uint16_t fb[DEV_DISP_W * DEV_DISP_H];

void disp_fill(int x, int y, int w, int h, uint16_t c) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > DEV_DISP_W) w = DEV_DISP_W - x;
    if (y + h > DEV_DISP_H) h = DEV_DISP_H - y;
    if (w <= 0 || h <= 0) return;
    for (int r = y; r < y + h; r++)
        for (int q = x; q < x + w; q++) fb[r * DEV_DISP_W + q] = c;
}

static void glyph_put(int x, int y, const uint8_t* g, uint16_t fg, uint16_t bg, int s) {
    int w = 8 * s, h = 16 * s;
    if (x < 0 || y < 0 || x + w > DEV_DISP_W || y + h > DEV_DISP_H) return;   // as on the board: whole or not at all
    for (int row = 0; row < h; row++) {
        uint8_t bits = g[row / s];
        for (int col = 0; col < w; col++) fb[(y + row) * DEV_DISP_W + x + col] = (bits & (0x80 >> (col / s))) ? fg : bg;
    }
}

void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale) {
    for (; *s; s++, x += 8 * scale) {
        unsigned char ch = (unsigned char)*s;
        if (ch < 32 || ch > 126) ch = '?';
        glyph_put(x, y, font8x16[ch - 32], fg, bg, scale);
    }
}

int preview_save(const char* path) {
    FILE* f = fopen(path, "wb");
    if (!f) return 1;
    fwrite(fb, sizeof fb[0], (size_t)DEV_DISP_W * DEV_DISP_H, f);
    return fclose(f) != 0;
}
