// Target-XS - devguard: recognise a board from its device-file guard, before anything is driven
// Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "devguard.h"
#include "rtc_zone.h"
#include <stdio.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "esp_chip_info.h"
#include "esp_flash.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "panel_match.h"
#if CONFIG_SPIRAM
#include "esp_psram.h"
#endif

static const char* TAG = "devguard";

// read with the internal pull-down on: an external pull-up still holds the line high
static int pulled_up(int pin) {
    gpio_config_t c = {.pin_bit_mask = 1ULL << pin, .mode = GPIO_MODE_INPUT, .pull_up_en = 0, .pull_down_en = 1};
    gpio_config(&c);
    vTaskDelay(pdMS_TO_TICKS(2));
    int v = gpio_get_level(pin);
    gpio_reset_pin(pin);
    return v;
}

// ---- I2C on the board's own pins, opened and closed here --------------------------------------------
typedef struct {
    i2c_master_bus_handle_t bus;
} dg_i2c_t;

static bool i2c_open(const dg_board_t* b, dg_i2c_t* h) {
    i2c_master_bus_config_t bc = {.i2c_port = -1, .sda_io_num = b->i2c_sda, .scl_io_num = b->i2c_scl,
                                  .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
                                  .flags.enable_internal_pullup = false};
    return i2c_new_master_bus(&bc, &h->bus) == ESP_OK;
}

static bool i2c_rw(const dg_board_t* b, dg_i2c_t* h, uint8_t addr, const uint8_t* w, int nw, uint8_t* r, int nr) {
    i2c_device_config_t dc = {.dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = addr, .scl_speed_hz = b->i2c_hz};
    i2c_master_dev_handle_t d;
    if (i2c_master_bus_add_device(h->bus, &dc, &d) != ESP_OK) return false;
    esp_err_t e = nr ? i2c_master_transmit_receive(d, w, nw, r, nr, 100) : i2c_master_transmit(d, w, nw, 100);
    i2c_master_bus_rm_device(d);
    return e == ESP_OK;
}

static void i2c_close(dg_i2c_t* h) {
    i2c_del_master_bus(h->bus);
    h->bus = NULL;
}

// ---- the panel's identity, on the display's own pins --------------------------------------------------
// Command with D/C low, then the reply with D/C high, chip select held. The controllers put one dummy bit
// (ST7789 RDDID) or one dummy byte (ST7796 ID4) before the answer, so a few more bytes are read and the
// expected ones are looked for at every bit offset (panel_match.h).
static bool panel_read(const dg_board_t* b, uint8_t cmd, uint8_t* rx, int nrx, int hz, int mode) {
    spi_device_interface_config_t dc = {.clock_speed_hz = hz, .mode = mode, .spics_io_num = b->cs, .queue_size = 1,
                                        .flags = SPI_DEVICE_HALFDUPLEX};
    spi_device_handle_t dev;
    if (spi_bus_add_device(b->spi_host, &dc, &dev) != ESP_OK) return false;
    gpio_config_t g = {.pin_bit_mask = 1ULL << b->dc, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&g);
    // the driver writes whole 32-bit words: an aligned buffer of its own, then copy what was asked
    static uint8_t buf[16] __attribute__((aligned(4)));
    memset(buf, 0, sizeof buf);
    if (nrx > (int)sizeof buf) nrx = sizeof buf;
    spi_device_acquire_bus(dev, portMAX_DELAY);
    gpio_set_level(b->dc, 0);
    spi_transaction_t t1 = {.length = 8, .tx_buffer = &cmd, .flags = SPI_TRANS_CS_KEEP_ACTIVE};
    spi_device_polling_transmit(dev, &t1);
    gpio_set_level(b->dc, 1);
    spi_transaction_t t2 = {.rxlength = 8 * nrx, .rx_buffer = buf};
    spi_device_polling_transmit(dev, &t2);
    spi_device_release_bus(dev);
    spi_bus_remove_device(dev);
    memcpy(rx, buf, nrx);
    return true;
}

static void diag_add(dg_result_t* r, const char* line) {
    size_t n = strlen(r->diag);
    if (n + strlen(line) + 3 < sizeof r->diag) {
        if (n) strcat(r->diag, " | ");
        strcat(r->diag, line);
    }
}

// The identity at 1 MHz and 4 MHz in SPI modes 0 and 3, twice each; any read with the expected identity
// (or one of the alternatives) passes. On a failure the one-byte ID registers 0xDA-0xDC follow for the log.
static bool panel_check(const dg_board_t* b, dg_result_t* r, uint8_t* first) {
    spi_bus_config_t bc = {.mosi_io_num = b->mosi, .miso_io_num = b->miso, .sclk_io_num = b->sclk,
                           .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = 64};
    if (spi_bus_initialize(b->spi_host, &bc, SPI_DMA_CH_AUTO) != ESP_OK) {
        snprintf(r->reason, sizeof r->reason, "SPI bus did not start");
        return false;
    }
    static const int hz[2] = {1000000, 4000000}, modes[2] = {0, 3};
    uint8_t rx[6];
    int nrx = b->n + 2;
    bool ok = false;
    for (int h = 0; h < 2; h++)
        for (int m = 0; m < 2; m++)
            for (int k = 0; k < 2; k++) {
                panel_read(b, b->cmd, rx, nrx, hz[h], modes[m]);
                if (h == 0 && m == 0 && k == 0) memcpy(first, rx, 5);
                bool hit = panel_match(rx, nrx, b->expect, b->n);
                for (int a = 0; a < b->n_alt && !hit; a++) hit = panel_match(rx, nrx, b->alt[a], b->n);
                char line[64];
                snprintf(line, sizeof line, "%02X@%dM/m%d: %02X %02X %02X %02X %02X%s", b->cmd, hz[h] / 1000000, modes[m], rx[0],
                         rx[1], rx[2], rx[3], rx[4], hit ? " ok" : "");
                diag_add(r, line);
                ok = ok || hit;
            }
    if (!ok)
        for (uint8_t c = 0xDA; c <= 0xDC; c++) {
            uint8_t one[3];
            panel_read(b, c, one, sizeof one, 1000000, 0);
            char line[40];
            snprintf(line, sizeof line, "%02X@1M/m0: %02X %02X %02X", c, one[0], one[1], one[2]);
            diag_add(r, line);
        }
    spi_bus_free(b->spi_host);
    gpio_reset_pin(b->mosi);
    gpio_reset_pin(b->sclk);
    gpio_reset_pin(b->cs);
    gpio_reset_pin(b->dc);
    return ok;
}

bool dg_check(const dg_board_t* b, dg_result_t* r) {
    memset(r, 0, sizeof *r);
    esp_chip_info_t ci;
    esp_chip_info(&ci);
    if (b->target_s3 ? ci.model != CHIP_ESP32S3 : ci.model != CHIP_ESP32) {
        snprintf(r->reason, sizeof r->reason, "not an %s", b->target_s3 ? "ESP32-S3" : "ESP32");
        return false;
    }
    // the chip's real size from its JEDEC ID: esp_flash_get_size() gives the size in the image header,
    // which is 4 MB in the analyzer for every board (P1V2R0 refused both 16 MB Waveshare boards for it)
    uint32_t flash = 0;
    if (esp_flash_get_physical_size(NULL, &flash) != ESP_OK) esp_flash_get_size(NULL, &flash);
    if (flash < (uint32_t)b->min_flash_mb * 1024 * 1024) {
        snprintf(r->reason, sizeof r->reason, "flash %lu MB, need %d", (unsigned long)(flash >> 20), b->min_flash_mb);
        return false;
    }
    if (b->min_psram_mb > 0) {
#if CONFIG_SPIRAM
        size_t ps = esp_psram_is_initialized() ? esp_psram_get_size() : 0;
#else
        size_t ps = 0;
#endif
        if (ps < (size_t)b->min_psram_mb * 1024 * 1024) {
            snprintf(r->reason, sizeof r->reason, "PSRAM %u MB, need %d", (unsigned)(ps >> 20), b->min_psram_mb);
            return false;
        }
    }
    for (int i = 0; i < b->n_up; i++)
        if (!pulled_up(b->up[i])) {
            snprintf(r->reason, sizeof r->reason, "GPIO %d not pulled up (no bus there)", b->up[i]);
            return false;
        }
    for (int i = 0; i < b->n_down; i++)
        if (pulled_up(b->down[i])) {
            snprintf(r->reason, sizeof r->reason, "GPIO %d pulled up (another board)", b->down[i]);
            return false;
        }
    if (b->n_ids > 0) {
        dg_i2c_t h;
        if (!i2c_open(b, &h)) {
            snprintf(r->reason, sizeof r->reason, "I2C bus did not start");
            return false;
        }
        for (int gi = 0; gi < b->n_groups; gi++) {
            bool found = false;
            const char* what = "?";
            for (int i = 0; i < b->n_ids && !found; i++) {
                const dg_i2c_id_t* x = &b->ids[i];
                if (x->group != gi) continue;
                what = x->what;
                if (i2c_master_probe(h.bus, x->addr, 50) != ESP_OK) continue;
                if (x->reg < 0) { found = true; break; }
                uint8_t reg = (uint8_t)x->reg, v = 0;
                if (i2c_rw(b, &h, x->addr, &reg, 1, &v, 1) && v == x->value) found = true;
            }
            if (!found) {
                i2c_close(&h);
                snprintf(r->reason, sizeof r->reason, "%s not found on I2C", what);
                return false;
            }
        }
        i2c_close(&h);
    }
    if (b->panel) {
        uint8_t first[5] = {0};
        if (!panel_check(b, r, first)) {
            if (!r->reason[0])
                snprintf(r->reason, sizeof r->reason, "%s reads %02X %02X %02X %02X %02X, expected %02X %02X %02X", b->what, first[0],
                         first[1], first[2], first[3], first[4], b->expect[0], b->expect[1], b->n > 2 ? b->expect[2] : 0);
            return false;
        }
    }
    r->ok = true;
    snprintf(r->reason, sizeof r->reason, "board check passed: %s", b->id);
    return true;
}

static uint8_t bcd(int v) { return (uint8_t)(((v / 10) << 4) | (v % 10)); }
static int unbcd(uint8_t v) { return (v >> 4) * 10 + (v & 0x0F); }

bool dg_rtc_set(const dg_board_t* b, time_t utc, bool as_utc, int offset_min, char* out, int n) {
    if (!b->rtc_pcf85063) return false;
    dg_i2c_t h;
    if (!i2c_open(b, &h)) return false;
    time_t wall = as_utc ? utc : utc + (time_t)offset_min * 60;
    struct tm t;
    gmtime_r(&wall, &t);
    // PCF85063: register 0x03 the free RAM byte (here: which time the clock holds, see rtc_zone.h),
    // 0x04-0x0A seconds .. years, BCD; bit 7 of the seconds (OS, "clock was stopped") is cleared by writing
    // it as 0. Only these registers are written.
    uint8_t w[9] = {RTC_ZONE_REG, rtc_zone_byte(as_utc, offset_min), bcd(t.tm_sec), bcd(t.tm_min), bcd(t.tm_hour),
                    bcd(t.tm_mday), (uint8_t)t.tm_wday, bcd(t.tm_mon + 1), bcd(t.tm_year % 100)};
    bool ok = i2c_rw(b, &h, (uint8_t)b->rtc_pcf85063, w, sizeof w, NULL, 0);
    uint8_t reg = RTC_ZONE_REG, rd[8] = {0};
    if (ok) ok = i2c_rw(b, &h, (uint8_t)b->rtc_pcf85063, &reg, 1, rd, 8);
    i2c_close(&h);
    if (ok) {
        char z[24];
        rtc_zone_text(rd[0], z, sizeof z);
        snprintf(out, n, "20%02d-%02d-%02d %02d:%02d:%02d %s", unbcd(rd[7]), unbcd(rd[6] & 0x1F), unbcd(rd[4] & 0x3F),
                 unbcd(rd[3] & 0x3F), unbcd(rd[2] & 0x7F), unbcd(rd[1] & 0x7F), z);
    }
    ESP_LOGI(TAG, "RTC %s", ok ? out : "did not answer");
    return ok;
}
