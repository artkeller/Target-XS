// Target-XS - board: touch, GT911 (I2C, capacitive) or XPT2046-type (SPI, resistive)
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"

static const char* TAG = "touch";
static bool s_ok;


#if DEV_TOUCH_GT911
// ---- GT911 ----------------------------------------------------------------------------------------
static uint8_t s_addr;
static bool s_swap;

static bool gt_read(uint16_t reg, uint8_t* b, int n) { return hal_i2c_read16(s_addr, reg, b, n); }

bool touch_init(void) {
    // Goodix reset: INT low while reset rises (address 0x5D), then INT released as input
    gpio_config_t io = {.pin_bit_mask = 1ULL << DEV_TOUCH_INT, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&io);
    gpio_set_level(DEV_TOUCH_INT, 0);
    hal_exp_set(DEV_TOUCH_RST_EXP_BIT, false);
    vTaskDelay(pdMS_TO_TICKS(10));
    hal_exp_set(DEV_TOUCH_RST_EXP_BIT, true);
    vTaskDelay(pdMS_TO_TICKS(50));
    io.mode = GPIO_MODE_INPUT;
    gpio_config(&io);
    vTaskDelay(pdMS_TO_TICKS(100));
    static const uint8_t addrs[] = DEV_TOUCH_ADDRS;
    for (unsigned i = 0; i < sizeof addrs; i++) {
        if (!hal_i2c_probe(addrs[i])) continue;
        s_addr = addrs[i];
        uint8_t cfg[5] = {0};
        if (!gt_read(0x8047, cfg, 5)) continue;
        int xm = cfg[1] | cfg[2] << 8, ym = cfg[3] | cfg[4] << 8;
        uint8_t pid[5] = {0};
        gt_read(0x8140, pid, 4);
        // the controller's axes as configured; swapped if they do not match the panel's orientation
        s_swap = (xm > ym) != (DEV_DISP_W > DEV_DISP_H);
        ESP_LOGI(TAG, "GT911 at 0x%02X, product id '%s', config version 0x%02X, %d x %d%s", s_addr, (char*)pid, cfg[0], xm, ym,
                 s_swap ? ", axes swapped" : "");
        s_ok = true;
        return true;
    }
    ESP_LOGW(TAG, "no GT911 answered");
    return false;
}

static int s_reads, s_errors, s_ready, s_changes;
static uint8_t s_last = 0xFF;

void touch_stats(char* out, int n) {
    snprintf(out, n, "touch reads %d, errors %d, ready %d, last status 0x%02X", s_reads, s_errors, s_ready, s_last);
}

#define POINTS 5
static struct { int x, y; } s_pt[POINTS];
static int s_n;

bool touch_read(int* x, int* y) {
    if (!s_ok) return false;
    uint8_t st = 0;
    s_reads++;
    if (!gt_read(0x814E, &st, 1)) {
        if (s_errors++ < 5) ESP_LOGW(TAG, "GT911 status read failed");
        return false;
    }
    if (st != s_last && s_changes++ < 20) ESP_LOGI(TAG, "GT911 status 0x%02X", st);
    s_last = st;
    if (!(st & 0x80)) return false;             // no new reading: the points of the last one stay
    s_ready++;
    int n = st & 0x0F;
    if (n > POINTS) n = POINTS;
    uint8_t p[8 * POINTS];
    if (n > 0 && !gt_read(0x814F, p, 8 * n)) n = 0;
    for (int i = 0; i < n; i++) {               // 8 bytes a point: its number, x, y, size, one unused
        const uint8_t* q = p + 8 * i;
        int rx = q[1] | q[2] << 8, ry = q[3] | q[4] << 8;
        if (s_swap) { int t = rx; rx = ry; ry = t; }
        s_pt[i].x = rx < DEV_DISP_W ? rx : DEV_DISP_W - 1;
        s_pt[i].y = ry < DEV_DISP_H ? ry : DEV_DISP_H - 1;
    }
    s_n = n;
    uint8_t clr[3] = {0x81, 0x4E, 0};
    hal_i2c_write(s_addr, clr, 3);
    if (!n) return false;
    *x = s_pt[0].x;
    *y = s_pt[0].y;
    return true;
}

bool touch_down(void) {
    int x, y;
    return touch_read(&x, &y);
}

#if APP_FEAT_MULTITOUCH
int touch_points(touch_point_t* out, int max) {
    int n = s_n < max ? s_n : max;
    for (int i = 0; i < n; i++) out[i] = (touch_point_t){s_pt[i].x, s_pt[i].y};
    return n;
}
#endif

#elif DEV_TOUCH_XPT2046
// ---- XPT2046-type resistive controller ------------------------------------------------------------
// Commands (12-bit, differential, power-down between conversions): 0xD0 X, 0x90 Y, 0xB0 Z1, 0xC0 Z2.
static int32_t s_cal[6];               // raw x at screen 0, raw x at screen W, raw y at 0, raw y at H, swap, valid

#if DEV_TOUCH_BUS_SPI_BITBANG
static void tp_init_io(void) {
#if DEV_TOUCH_INT >= 0
    gpio_config_t q = {.pin_bit_mask = 1ULL << DEV_TOUCH_INT, .mode = GPIO_MODE_INPUT};      // low while a finger is down: wakes the chip (doze.c)
    gpio_config(&q);
#endif
    gpio_config_t o = {.pin_bit_mask = (1ULL << DEV_TOUCH_CLK) | (1ULL << DEV_TOUCH_DIN) | (1ULL << DEV_TOUCH_CS),
                       .mode = GPIO_MODE_OUTPUT};
    gpio_config(&o);
    gpio_config_t i = {.pin_bit_mask = 1ULL << DEV_TOUCH_DOUT, .mode = GPIO_MODE_INPUT};
    gpio_config(&i);
    gpio_set_level(DEV_TOUCH_CS, 1);
    gpio_set_level(DEV_TOUCH_CLK, 0);
}

static int tp_cmd(uint8_t c) {
    gpio_set_level(DEV_TOUCH_CS, 0);
    for (int i = 7; i >= 0; i--) {
        gpio_set_level(DEV_TOUCH_DIN, (c >> i) & 1);
        esp_rom_delay_us(1);
        gpio_set_level(DEV_TOUCH_CLK, 1);
        esp_rom_delay_us(1);
        gpio_set_level(DEV_TOUCH_CLK, 0);
    }
    gpio_set_level(DEV_TOUCH_DIN, 0);
    int v = 0;
    for (int i = 0; i < 16; i++) {
        esp_rom_delay_us(1);
        gpio_set_level(DEV_TOUCH_CLK, 1);
        esp_rom_delay_us(1);
        v = v << 1 | gpio_get_level(DEV_TOUCH_DOUT);
        gpio_set_level(DEV_TOUCH_CLK, 0);
    }
    gpio_set_level(DEV_TOUCH_CS, 1);
    return (v >> 3) & 0x0FFF;
}
#else
// on the display's SPI bus, own chip select, slow clock
static spi_device_handle_t s_tp;
static void tp_init_io(void) {
    spi_device_interface_config_t dc = {.clock_speed_hz = DEV_TOUCH_HZ, .mode = 0, .spics_io_num = DEV_TOUCH_CS, .queue_size = 1};
    spi_bus_add_device(DEV_SPI_HOST, &dc, &s_tp);
}

static int tp_cmd(uint8_t c) {
    uint8_t tx[3] = {c, 0, 0}, rx[3] = {0};
    spi_transaction_t t = {.length = 24, .tx_buffer = tx, .rx_buffer = rx};
    if (!s_tp || spi_device_polling_transmit(s_tp, &t) != ESP_OK) return 0;
    return ((rx[1] << 8 | rx[2]) >> 3) & 0x0FFF;
}
#endif

bool touch_init(void) {
    tp_init_io();
    tp_cmd(0x80);                      // power down between conversions, pen interrupt on
    s_ok = true;
    ESP_LOGI(TAG, "resistive touch on CS %d", DEV_TOUCH_CS);
    return true;
}

void touch_set_cal(const int32_t cal[6]) { memcpy(s_cal, cal, sizeof s_cal); }

// Reading a resistive controller the way that is known to work on these boards (the vendor's sketches
// use TFT_eSPI, which reads like this): power-down mode between conversions (commands 0xB0 Z1, 0xC0 Z2,
// 0xD0 X, 0x90 Y), each channel converted several times and only the last kept (the first conversions
// after switching the channel have not settled), pressure z = 4095 + Z1 - Z2 above 350, and two readings in
// a row that agree within 20 raw units. Keeping the ADC on between conversions (0xB1 ...), taking the first
// conversions and refusing only by spread was tried first: on our FNK0114S the dot then jumped between left
// and right and calibration taps were taken without a touch.
#define TP_PRESSED 350
#define TP_AGREE 20
static int s_reads, s_presses, s_refused, s_lx, s_ly, s_lz;

static int tp_last(uint8_t cmd, int times) {
    int v = 0;
    for (int i = 0; i < times; i++) v = tp_cmd(cmd);
    return v;
}

static int tp_pressure(void) {
    int z1 = tp_last(0xB0, 2), z2 = tp_last(0xC0, 2);
    return 4095 + z1 - z2;
}

static void tp_xy(int* x, int* y) {
    *x = tp_last(0xD0, 4);
    *y = tp_last(0x90, 4);
}

void touch_stats(char* out, int n) {
    snprintf(out, n, "touch reads %d, presses %d, refused %d, last raw x %d y %d z %d", s_reads, s_presses, s_refused,
             s_lx, s_ly, s_lz);
}

bool touch_down(void) {
    bool down = s_ok && tp_pressure() >= TP_PRESSED;
    tp_cmd(0x90);                      // power-down, pen interrupt on
    return down;
}

bool touch_raw(int* rx, int* ry) {
    s_reads++;
    int z = tp_pressure();
    if (z < TP_PRESSED) return false;
    int x1, y1, x2, y2;
    tp_xy(&x1, &y1);
    tp_xy(&x2, &y2);
    int z_end = tp_pressure();
    tp_cmd(0x90);                      // leave the controller in power-down with the pen interrupt on
    if (z_end < TP_PRESSED) return false;   // lifted meanwhile
    if (abs(x1 - x2) > TP_AGREE || abs(y1 - y2) > TP_AGREE || x1 < 40 || x1 > 4055 || y1 < 40 || y1 > 4055) {
        s_refused++;
        return false;
    }
    *rx = (x1 + x2) / 2;
    *ry = (y1 + y2) / 2;
    s_presses++;
    s_lx = *rx;
    s_ly = *ry;
    s_lz = (z + z_end) / 2;
    return true;
}

// A point is reported only when two readings in a row lie within 30 raw units of each other: the first
// contact and the moment of lifting give single stray values, most often at the edges of the glass.
static int s_prev_x = -1, s_prev_y = -1;

bool touch_read(int* x, int* y) {
    int rx, ry;
    if (!s_cal[5] || !touch_raw(&rx, &ry)) {
        s_prev_x = -1;
        return false;
    }
    bool steady = s_prev_x >= 0 && abs(rx - s_prev_x) <= 30 && abs(ry - s_prev_y) <= 30;
    s_prev_x = rx;
    s_prev_y = ry;
    if (!steady) return false;
    if (s_cal[4]) { int t = rx; rx = ry; ry = t; }
    int sx = (int)((int64_t)(rx - s_cal[0]) * (DEV_DISP_W - 1) / (s_cal[1] - s_cal[0]));
    int sy = (int)((int64_t)(ry - s_cal[2]) * (DEV_DISP_H - 1) / (s_cal[3] - s_cal[2]));
    *x = sx < 0 ? 0 : sx >= DEV_DISP_W ? DEV_DISP_W - 1 : sx;
    *y = sy < 0 ? 0 : sy >= DEV_DISP_H ? DEV_DISP_H - 1 : sy;
    return true;
}

#endif
