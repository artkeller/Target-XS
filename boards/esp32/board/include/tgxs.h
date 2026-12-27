// Target-XS - the interface for apps: everything an app may use of a board
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app includes this header (and tgxs_lvgl.h with ui: lvgl) and nothing below it: no pins, no buses, no chips.
// What a board has is decided before the build: APP_FEAT_<CAPABILITY> is 1 where the app asks for the capability
// and the board has it, else 0 - and then the functions of that part do not exist. So every use of an optional
// part stands inside "#if APP_FEAT_...". Whether a built-in part answers is told at run time by tgxs_part().
//
// Generated for app and board, usable by the app:
//   APP_NAME, APP_VERSION, APP_COPYRIGHT        texts from the app's manifest
//   APP_FEAT_DISPLAY, APP_FEAT_RTC, ...         0 or 1 for each capability of catalog/capabilities.yaml
//   DEV_ID, DEV_NAME, DEV_STATUS                the board, as texts
//   DEV_DISP_W, DEV_DISP_H                      the panel in pixels (its natural orientation)
//   the layout: APP_R_<REGION>, APP_F_<REGION> (design kind regions) or APP_SCALE, APP_ROW_<ROW> (kind rows)
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "devcfg.h"
#include "devapp.h"
#include "battery.h"
#include "timekeep.h"

// ---- start and care -------------------------------------------------------------------------------------
// First call of app_main(). Checks that this is the board the image is built for - on a wrong one it drives nothing,
// says why on the console and does not return. Then it starts every built-in part: buses, clock service, display
// (black, backlight off), touch with its calibration. Returns the text of the board check for the screen.
const char* tgxs_start(void);

// Call at least twice a second from the app's loop (tgxs_lvgl_run() does it): measures the battery, and every 5 s
// writes the board, the state of each part and the unused stack to the console.
void tgxs_care(void);

// State of a built-in part, by its capability name: "ok", "no answer", "not readable" (driven, but nothing to read
// back), "ok, not set" (a clock without a time); "not built in" for any other name.
const char* tgxs_part(const char* name);

// Milliseconds since the start.
int64_t tgxs_ms(void);
void tgxs_wait(int ms);

// ---- a few settings of the app, kept over a restart (up to 1900 bytes each; key: up to 15 characters) --------
// Load gives true only when a value of exactly this size is there. Save writes only a changed value - still, call it
// when the user has changed something, not in a loop.
bool tgxs_load(const char* key, void* value, size_t size);
bool tgxs_save(const char* key, const void* value, size_t size);

// ---- backlight ---------------------------------------------------------------------------------------------
void bl_set(int percent);           // 0..100; a backlight that cannot be dimmed is on for any value above 0
bool bl_dimmable(void);

// ---- sound and LED ------------------------------------------------------------------------------------------
#if APP_FEAT_SOUND
void snd_beep(int ms);              // returns after the beep: keep it short (25..80 ms)
bool snd_default_on(void);          // the board file's word on whether sound is on without being asked for
#endif
#if APP_FEAT_LED
void led_set(int r, int g, int b);  // 0 or 1 each
#endif

// ---- motion sensor: acceleration in g ------------------------------------------------------------------------
#if APP_FEAT_IMU
bool imu_read(float* x, float* y, float* z);
#endif

// ---- time: timekeep.h --------------------------------------------------------------------------------------------
// tk_local(), tk_zone_time(), tk_now() work on every board; with "rtc" the time survives a restart, without it a PC
// has to send it again ("factory settime"). bat_text() (battery.h): the battery as a line, where something measures it.

// ---- drawing without LVGL (ui: draw): RGB565 colours, the panel's own orientation, an 8 x 16 font ------------------
#define RGB565(r, g, b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))
void disp_fill(int x, int y, int w, int h, uint16_t c);
void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale);
bool touch_read(int* x, int* y);    // a finger is down, at these pixels
