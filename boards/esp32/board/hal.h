// Target-XS - board: inside the board layer - buses, expander, starting the parts (apps use tgxs.h)
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include "tgxs.h"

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

void snd_stack_log(const char* tag);     // how much of the sound task's stack was never used

// The static decision is tgxs's (the app's requires.yaml against the board file). These only make sure
// a hand-made or stale devapp.h cannot build a feature the board does not have.
#if !APP_FEAT_DISPLAY || !APP_FEAT_BACKLIGHT || !APP_FEAT_TOUCH
#error "an app on this layer requires display, backlight and touch in its requires.yaml"
#endif
#if !DEV_TOUCH_GT911 && !DEV_TOUCH_XPT2046
#error "touch is built in, but the board names no touch controller there is a driver for"
#endif
#if APP_FEAT_MULTITOUCH && !DEV_TOUCH_GT911
#error "multitouch built in for a board whose touch driver gives one point"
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

// ---- starting the parts; what apps use of them is in tgxs.h ----
bool disp_init(void);
void disp_blit(int x, int y, int w, int h, const uint16_t* px);     // RGB565 in the chip's byte order, for LVGL
void disp_sleep(void);                // the panel uses as little as it can and shows nothing
bool disp_wake(void);                 // it takes pictures again; what it showed is gone on some
void bl_init(void);
extern bool bl_touched;               // the app has set the backlight itself
#if APP_FEAT_SOUND
void snd_init(void);
#endif
#if APP_FEAT_LED
void led_init(void);
#endif
#if APP_FEAT_IMU
bool imu_init(void);
#endif
#if APP_FEAT_RTC
// the PCF85063's registers, for the clock service (boards/esp32/timekeep)
bool rtc_regs_read(uint8_t reg, uint8_t* buf, int n);
bool rtc_regs_write(const uint8_t* buf, int n);
#endif

// ---- touch (touch.c): coordinates in display pixels ----
bool touch_init(void);
bool touch_down(void);                // a finger is there now, wherever; for a board that sleeps
bool boot_pressed(void);              // the BOOT key; false while its pin has other work (doze.c)
void doze_begin(void);
bool doze(int ms, bool touch, bool boot);
bool doze_end(void);
void touch_stats(char* out, int n);   // counters for the log
#if DEV_TOUCH_CALIBRATE
bool touch_raw(int* rx, int* ry);     // resistive panels: raw values for the calibration
void touch_set_cal(const int32_t cal[6]);
void touch_calibrate(void);           // touch_cal.c: from NVS, or by tapping the four corners

// ---- the calibration's pictures (cal_screen.c), also drawn by the PC preview ----
#define CAL_BG RGB565(24, 28, 36)
#define CAL_MARK RGB565(255, 128, 0)
#define CAL_TAKEN RGB565(80, 220, 120)
void cal_screen(void);
void cal_corner(int x, int y, uint16_t c);
void cal_words(int line, const char* s);        // line 0: "again" (blank when empty), 1: the corner's name
#endif
