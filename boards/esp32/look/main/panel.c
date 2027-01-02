// Target-XS - the look program: a display on SPI (panel.h)
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Only commands that the ST7789, the ILI9341 and the ST7796 have in common, so a picture does not depend on knowing which
// one it is. Nothing is read: on some boards the display's answer line is not connected.
#include "panel.h"
#include <string.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_heap_caps.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define HOST SPI2_HOST
#define LINE 480
static spi_device_handle_t s_dev;
static panel_pins_t s_p;
static panel_set_t s_s;
static uint16_t* s_line;
static bool s_bus, s_flipped;

static uint16_t wire(int r, int g, int b) {                 // 0..255 each, as the two bytes go out
    uint16_t c = (uint16_t)((r >> 3) << 11 | (g >> 2) << 5 | b >> 3);
    return (uint16_t)(c >> 8 | c << 8);
}
#define BLACK 0
#define WHITE 0xFFFF
#define RED wire(255, 0, 0)
#define GREEN wire(0, 255, 0)
#define BLUE wire(0, 0, 255)

static void send(uint8_t c, const uint8_t* d, int n) {
    spi_transaction_t t = {.length = 8, .tx_buffer = &c};
    gpio_set_level(s_p.dc, 0);
    spi_device_polling_transmit(s_dev, &t);
    gpio_set_level(s_p.dc, 1);
    if (n > 0) {
        spi_transaction_t u = {.length = 8 * n, .tx_buffer = d};
        spi_device_polling_transmit(s_dev, &u);
    }
}

static void fill(int x, int y, int w, int h, uint16_t c) {
    if (x < 0) w += x, x = 0;
    if (y < 0) h += y, y = 0;
    if (x + w > s_s.w) w = s_s.w - x;
    if (y + h > s_s.h) h = s_s.h - y;
    if (w <= 0 || h <= 0) return;
    uint8_t ca[4] = {x >> 8, x, (x + w - 1) >> 8, x + w - 1}, ra[4] = {y >> 8, y, (y + h - 1) >> 8, y + h - 1};
    send(0x2A, ca, 4);
    send(0x2B, ra, 4);
    send(0x2C, NULL, 0);
    for (int i = 0; i < w; i++) s_line[i] = c;
    spi_transaction_t t = {.length = 16 * w, .tx_buffer = s_line};
    for (int i = 0; i < h; i++) spi_device_polling_transmit(s_dev, &t);
}

#define ROWS 8192                                            // bytes of a picture at a time
static uint8_t* s_rows;

int panel_rows(int y, int rows) {
    if (!s_dev || y < 0 || rows < 1 || y + rows > s_s.h || rows * s_s.w * 2 > ROWS) return 0;
    if (!s_rows) s_rows = heap_caps_malloc(ROWS, MALLOC_CAP_DMA);
    return s_rows ? rows * s_s.w * 2 : 0;
}
uint8_t* panel_rows_at(void) { return s_rows; }

const char* panel_rows_show(int y, int bytes) {
    int w = s_s.w, h = bytes / 2 / w;
    if (!s_dev) return "no display";
    uint8_t ca[4] = {0, 0, (w - 1) >> 8, w - 1}, ra[4] = {y >> 8, y, (y + h - 1) >> 8, y + h - 1};
    send(0x2A, ca, 4);
    send(0x2B, ra, 4);
    send(0x2C, NULL, 0);
    for (int i = 0; i < h; i++) {
        spi_transaction_t t = {.length = 16 * w, .tx_buffer = s_rows + 2 * w * i};
        spi_device_polling_transmit(s_dev, &t);
    }
    return NULL;
}

static const char* attach(void) {
    spi_bus_config_t bc = {.mosi_io_num = s_p.mosi, .miso_io_num = -1, .sclk_io_num = s_p.sclk, .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = LINE * 2};
    if (spi_bus_initialize(HOST, &bc, SPI_DMA_CH_AUTO) != ESP_OK) return "bus";
    s_bus = true;
    spi_device_interface_config_t dc = {.clock_speed_hz = s_s.khz * 1000, .mode = s_s.mode, .spics_io_num = s_p.cs, .queue_size = 1};
    return spi_bus_add_device(HOST, &dc, &s_dev) == ESP_OK ? NULL : "device";
}

void panel_bus_free(void) {
    if (s_dev) spi_bus_remove_device(s_dev);
    if (s_bus) spi_bus_free(HOST);
    s_dev = NULL;
    s_bus = false;
}

const char* panel_bus_back(void) { return s_bus || !s_s.w ? NULL : attach(); }

const char* panel_start(const panel_pins_t* p, const panel_set_t* s) {
    panel_bus_free();
    s_p = *p;
    s_s = *s;
    s_flipped = false;
    if (!s_line) s_line = heap_caps_malloc(LINE * 2, MALLOC_CAP_DMA);
    if (!s_line) return "memory";
    gpio_config_t g = {.pin_bit_mask = 1ULL << p->dc | (p->rst >= 0 ? 1ULL << p->rst : 0), .mode = GPIO_MODE_OUTPUT};
    gpio_config(&g);
    const char* e = attach();
    if (e) return e;
    if (p->rst >= 0) {
        gpio_set_level(p->rst, 0);
        vTaskDelay(pdMS_TO_TICKS(10));
        gpio_set_level(p->rst, 1);
        vTaskDelay(pdMS_TO_TICKS(120));
    }
    send(0x01, NULL, 0);                                    // software reset: also ends what an earlier try has set
    vTaskDelay(pdMS_TO_TICKS(150));
    send(0x11, NULL, 0);                                    // sleep out
    vTaskDelay(pdMS_TO_TICKS(120));
    send(0x3A, (uint8_t[]){0x55}, 1);                       // 16 bits per pixel
    send(0x36, (uint8_t[]){(uint8_t)s->madctl}, 1);
    send(s->invert ? 0x21 : 0x20, NULL, 0);
    send(0x13, NULL, 0);
    fill(0, 0, s->w, s->h, BLACK);
    send(0x29, NULL, 0);                                    // display on
    return NULL;
}

// What may be set. Not among them: every command that writes a memory in the controller for good (ILI9341 D0-D2, ST7789
// D0 and FA-FE), and those that belong to panel_start().
static bool allowed(uint8_t c) { return c == 0x26 || (c >= 0xB0 && c <= 0xB7) || c == 0xBB || (c >= 0xC0 && c <= 0xC7) || c == 0xE0 || c == 0xE1 || c == 0xF2 || c == 0xF6; }

const char* panel_reg(uint8_t cmd, const uint8_t* d, int n) {
    if (!s_dev) return "no display";
    if (!allowed(cmd)) return "not allowed";
    send(cmd, d, n);
    return NULL;
}

// a letter that looks different from each side
static void letter_f(int x, int y, int u, uint16_t c) {     // 5 u wide, 8 u high
    fill(x, y, u + u / 2, 8 * u, c);
    fill(x, y, 5 * u, u + u / 2, c);
    fill(x, y + 3 * u, 4 * u, u + u / 2, c);
}

const char* panel_show(const char* name, int a, int b) {
    if (!s_dev) return "no display";
    int w = s_s.w, h = s_s.h, m = w < h ? w : h, k = m / 5, u = m / 12;
    if (!strcmp(name, "fields")) {
        fill(0, 0, w / 2, h / 2, RED);
        fill(w / 2, 0, w - w / 2, h / 2, GREEN);
        fill(0, h / 2, w / 2, h - h / 2, BLUE);
        fill(w / 2, h / 2, w - w / 2, h - h / 2, WHITE);
        return NULL;
    }
    fill(0, 0, w, h, BLACK);
    if (!strcmp(name, "whole")) {
        fill(0, 0, k, k, RED);
        fill(w - k, 0, k, k, GREEN);
        fill(0, h - k, k, k, BLUE);
        letter_f(w / 2 - 5 * u / 2, h / 2 - 4 * u, u, WHITE);
    } else if (!strcmp(name, "ring")) fill(w / 2 - k, h / 2 - k, 2 * k, 2 * k, WHITE);
    else if (!strcmp(name, "red")) fill(k / 2, k / 2, w - k, h - k, RED);
    else if (!strcmp(name, "f")) letter_f(w / 2 - 5 * u / 2, h / 2 - 4 * u, u, WHITE);
    else if (!strcmp(name, "tones")) {
        for (int i = 0; i < 8; i++) {
            int v = i * 255 / 7, y0 = i * h / 8, y1 = (i + 1) * h / 8;
            fill(0, y0, w / 4, y1 - y0, wire(v, v, v));
            fill(w / 4, y0, w / 4, y1 - y0, wire(v, 0, 0));
            fill(w / 2, y0, w / 4, y1 - y0, wire(0, v, 0));
            fill(3 * w / 4, y0, w - 3 * w / 4, y1 - y0, wire(0, 0, v));
        }
    } else if (!strcmp(name, "cross")) {
        int x = w * a / 1000, y = h * b / 1000;
        fill(x - k / 2, y - 2, k, 5, WHITE);
        fill(x - 2, y - k / 2, 5, k, WHITE);
    } else if (strcmp(name, "black")) return "no such picture";
    return NULL;
}

// On an ST7789 command B0 swaps the two bytes of a pixel: red turns blue. On an ILI9341 it means something else and is not
// seen on this bus. So a person sees which of the two it is.
void panel_flip(void) {
    if (!s_dev) return;
    s_flipped = !s_flipped;
    send(0xB0, (uint8_t[]){0x00, s_flipped ? 0xF8 : 0xF0}, 2);
    int k = (s_s.w < s_s.h ? s_s.w : s_s.h) / 5;
    fill(k / 2, k / 2, s_s.w - k, s_s.h - k, RED);
}
