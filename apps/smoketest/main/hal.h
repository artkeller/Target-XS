// Target-XS - Smoketest app: the small hardware layer, driven by the generated devcfg.h
// Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "devcfg.h"
#include "devapp.h"     // the features this app is built with on this board (static decision by tgxs)

// Flags the generator writes only where they apply; everything not written is 0.
#ifndef DEV_I2C
#define DEV_I2C 0
#endif
#ifndef DEV_SOUND_NONE
#define DEV_SOUND_NONE 0
#endif
#ifndef DEV_SOUND_DAC
#define DEV_SOUND_DAC 0
#endif
#ifndef DEV_SOUND_BUZZER_EXPANDER
#define DEV_SOUND_BUZZER_EXPANDER 0
#endif
#ifndef DEV_LED_RGB_GPIO
#define DEV_LED_RGB_GPIO 0
#endif
#ifndef DEV_BL_GPIO_PWM
#define DEV_BL_GPIO_PWM 0
#endif
#ifndef DEV_HAS_QMI8658
#define DEV_HAS_QMI8658 0
#endif
#ifndef DEV_HAS_PCF85063
#define DEV_HAS_PCF85063 0
#endif
#ifndef DEV_TARGET_ESP32S3
#define DEV_TARGET_ESP32S3 0
#endif
#ifndef DEV_TOUCH_GT911
#define DEV_TOUCH_GT911 0
#endif
#ifndef DEV_TOUCH_XPT2046
#define DEV_TOUCH_XPT2046 0
#endif

// The static decision is tgxs's (apps/smoketest/requires.yaml against the device file). These only make sure
// a hand-made or stale devapp.h cannot build a feature the board does not have.
#if !APP_FEAT_DISPLAY || !APP_FEAT_BACKLIGHT || !APP_FEAT_TOUCH
#error "Smoketest requires display, backlight and touch: tgxs should have skipped this board"
#endif
#if !DEV_TOUCH_GT911 && !DEV_TOUCH_XPT2046
#error "touch is built in, but the board names no touch controller this app drives"
#endif
#if APP_FEAT_SOUND && DEV_SOUND_NONE
#error "sound built in for a board without sound"
#endif
#if APP_FEAT_LED && !DEV_LED_RGB_GPIO
#error "LED built in for a board without one"
#endif
#if APP_FEAT_IMU && !DEV_HAS_QMI8658
#error "motion sensor built in for a board without one"
#endif
#if APP_FEAT_RTC && !DEV_HAS_PCF85063
#error "RTC built in for a board without one"
#endif

// ---- board check (guard.c): decides before any display, backlight or sound line is driven ----
typedef struct {
    bool ok;
    char reason[112];         // why not, or what was found
} guard_result_t;
guard_result_t guard_run(void);
const char* guard_diag(void);     // what the panel answered, when its identity was read

// ---- shared buses and the expander (hal.c) ----
bool hal_i2c_init(void);
bool hal_i2c_probe(uint8_t addr);
bool hal_i2c_read(uint8_t addr, uint8_t reg, uint8_t* buf, int n);
bool hal_i2c_write(uint8_t addr, const uint8_t* buf, int n);
bool hal_i2c_word(uint8_t addr, uint8_t reg, uint16_t* v);     // 16-bit value, high byte first; false when nobody answers
bool hal_i2c_read16(uint8_t addr, uint16_t reg, uint8_t* buf, int n);   // 16-bit register address
bool hal_exp_init(void);
#if DEV_EXP_TCA9554
bool hal_exp_cold(void);      // before hal_exp_init(): the expander has its power-on values, so the board was without power
#endif
bool hal_spi_bus(int max_transfer);   // the display's SPI bus, started once
void hal_exp_set(int bit, bool high);

// ---- display (disp.c): drawing in the panel's own orientation, RGB565 colours ----
bool disp_init(void);
int disp_w(void);
int disp_h(void);
void disp_fill(int x, int y, int w, int h, uint16_t c);
void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale);
#define RGB565(r, g, b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))

// ---- backlight, sound, LED (hal.c); sound and LED exist only where they are built in ----
void bl_init(void);
void bl_set(int percent);          // 0..100; an on/off backlight is on for any value above 0
bool bl_dimmable(void);
#if APP_FEAT_SOUND
void snd_init(void);
void snd_beep(int ms);
#endif
#if APP_FEAT_LED
void led_init(void);
void led_set(int r, int g, int b);   // 0/1 each
#endif

// ---- touch (touch.c): coordinates in display pixels ----
bool touch_init(void);
bool touch_read(int* x, int* y);
bool touch_raw(int* rx, int* ry);    // resistive panels: raw values for the calibration
void touch_set_cal(const int32_t cal[6]);
void touch_stats(char* out, int n);   // counters for the log

// ---- sensors (hal.c); only where they are built in ----
#if APP_FEAT_IMU
bool imu_init(void);
bool imu_read(float* x, float* y, float* z);
#endif
#if APP_FEAT_RTC
// the PCF85063's registers, for the clock service (boards/esp32/timekeep)
bool rtc_regs_read(uint8_t reg, uint8_t* buf, int n);
bool rtc_regs_write(const uint8_t* buf, int n);
#endif
