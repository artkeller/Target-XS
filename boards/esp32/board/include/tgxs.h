// Target-XS - the interface for apps: everything an app may use of a board
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// An app includes this header (and tgxs_lvgl.h with ui: lvgl) and nothing below it: no pins, no buses, no chips.
// What a board has is decided before the build: APP_FEAT_<CAPABILITY> is 1 where the app asks for the capability
// and the board has it, else 0. An app needs no "#if" for it: the functions of a part that is not built in are here
// all the same and do nothing, at no cost. Where the app wants to say something else then, a plain "if (APP_FEAT_LED)"
// does. Whether a built-in part answers is told at run time by tgxs_part().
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

#ifdef __cplusplus
extern "C" {                        // app_main() in a .cpp file: extern "C" void app_main(void)
#endif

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

// Memory in bytes: free, and the largest piece in one; PSRAM is 0 on a board without. app_size: the partition for the
// app, app_used: what the image takes of it.
typedef struct { size_t free, largest, psram_free, psram_largest, app_size, app_used; } tgxs_mem_t;
tgxs_mem_t tgxs_mem(void);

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
int bl_get(void);                   // what was set last
bool bl_dimmable(void);

// ---- sound and LED ------------------------------------------------------------------------------------------
// Sound never waits: these return at once, a task of the board plays. A step: on for on_ms, then silent for off_ms. With
// flutter_ms the sound is switched on and off in this rhythm while it is "on" (0: steady; the board has a least value).
// A pattern (up to 64 steps, copied) is not played while another one is - unless it is urgent: then it cuts in.
typedef struct { uint16_t on_ms, off_ms, flutter_ms; } snd_step_t;
#if APP_FEAT_SOUND
bool snd_pattern(const snd_step_t* steps, int n, bool urgent);     // false: not played, another pattern is running
void snd_beep(int ms);              // one steady step, not urgent
bool snd_default_on(void);          // the board file's word on whether sound is on without being asked for
#else
static inline bool snd_pattern(const snd_step_t* steps, int n, bool urgent) { (void)steps; (void)n; (void)urgent; return false; }
static inline void snd_beep(int ms) { (void)ms; }
static inline bool snd_default_on(void) { return false; }
#endif
#if APP_FEAT_LED
void led_rgb(int r, int g, int b);  // 0..255 each, in even steps for the eye. How bright 255 is: led: {max: ...} in requires.yaml
#else
static inline void led_rgb(int r, int g, int b) { (void)r; (void)g; (void)b; }
#endif
static inline void led_set(int r, int g, int b) { led_rgb(r ? 255 : 0, g ? 255 : 0, b ? 255 : 0); }    // on or off, 0 or 1 each

// ---- motion sensor: acceleration in g ------------------------------------------------------------------------
#if APP_FEAT_IMU
bool imu_read(float* x, float* y, float* z);         // false: no answer, or no sensor on this board
#else
static inline bool imu_read(float* x, float* y, float* z) { *x = *y = *z = 0; return false; }
#endif

// ---- time: timekeep.h --------------------------------------------------------------------------------------------
// tk_local(), tk_zone_time(), tk_now() work on every board; with "rtc" the time survives a restart, without it a PC
// has to send it again ("factory settime"). bat_text() (battery.h): the battery as a line, where something measures it.

// ---- drawing without LVGL (ui: draw): RGB565 colours, the panel's own orientation, an 8 x 16 font ------------------
#define RGB565(r, g, b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))
void disp_fill(int x, int y, int w, int h, uint16_t c);
void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale);
bool touch_read(int* x, int* y);    // a finger is down, at these pixels

// ---- more than one finger ------------------------------------------------------------------------------------------
// The fingers of the last reading - touch_read(), or the one LVGL makes some 30 times a second. Returns how many.
typedef struct { int x, y; } touch_point_t;
#if APP_FEAT_MULTITOUCH
int touch_points(touch_point_t* out, int max);
#else
static inline int touch_points(touch_point_t* out, int max) { (void)out; (void)max; return 0; }
#endif

#ifdef __cplusplus
}
#endif
