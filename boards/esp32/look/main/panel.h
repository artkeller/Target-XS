// Target-XS - the look program: a display on SPI, set up as the PC says, and the pictures to look at
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20261231 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct { int mosi, miso, sclk, cs, dc, rst; } panel_pins_t;
typedef struct { int mode, khz, madctl, invert, w, h; } panel_set_t;

const char* panel_start(const panel_pins_t* p, const panel_set_t* s);   // NULL: done; else why not
const char* panel_reg(uint8_t cmd, const uint8_t* d, int n);            // one register, only those that change the look and are forgotten at the next reset
const char* panel_show(const char* name, int a, int b);                 // the pictures; a, b: the cross, in thousandths
void panel_flip(void);                                                  // the red picture again, its bytes the other way round for an ST7789
void panel_bus_free(void);                                              // the touch panel is on the same lines on some boards
const char* panel_bus_back(void);
