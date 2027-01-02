// Target-XS - board: the display, SPI (ST7789, ST7796) or RGB (ST7701 set up over 9-bit SPI, or RGB only)
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
// Drawing is in DEV_DISP_W x DEV_DISP_H. Where the board is held across (DEV_DISP_TURN), an SPI panel turns the picture itself.
#include <string.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"
#if DEV_DISP_RGB
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_rgb.h"
#endif

static const char* TAG = "disp";
extern const uint8_t font8x16[95][16];

#if DEV_DISP_SPI
// ---- SPI panels -----------------------------------------------------------------------------------
static spi_device_handle_t s_dev;
#define LINE_PX 1024
static uint16_t* s_line;                 // DMA-capable buffer, colours byte-swapped for the wire

static void cmd(uint8_t c, const uint8_t* d, int n) {
    spi_transaction_t t = {.length = 8, .tx_buffer = &c};
    gpio_set_level(DEV_SPI_DC, 0);
    spi_device_polling_transmit(s_dev, &t);
    if (n > 0) {
        gpio_set_level(DEV_SPI_DC, 1);
        spi_transaction_t u = {.length = 8 * n, .tx_buffer = d};
        spi_device_polling_transmit(s_dev, &u);
    }
}

static void window(int x, int y, int w, int h) {
    uint8_t ca[4] = {(uint8_t)(x >> 8), (uint8_t)x, (uint8_t)((x + w - 1) >> 8), (uint8_t)(x + w - 1)};
    uint8_t ra[4] = {(uint8_t)(y >> 8), (uint8_t)y, (uint8_t)((y + h - 1) >> 8), (uint8_t)(y + h - 1)};
    cmd(0x2A, ca, 4);
    cmd(0x2B, ra, 4);
    cmd(0x2C, NULL, 0);
    gpio_set_level(DEV_SPI_DC, 1);
}

static void push(const uint16_t* px, int n) {
    spi_transaction_t t = {.length = 16 * n, .tx_buffer = px};
    spi_device_polling_transmit(s_dev, &t);
}

bool disp_init(void) {
    // the bus may already be up from the board check, which read the panel's identity on it
    if (!hal_spi_bus(32 * 1024)) return false;
    spi_device_interface_config_t dc = {.clock_speed_hz = DEV_SPI_HZ, .mode = 0, .spics_io_num = DEV_SPI_CS, .queue_size = 1};
    if (spi_bus_add_device(DEV_SPI_HOST, &dc, &s_dev) != ESP_OK) return false;
    s_line = heap_caps_malloc(LINE_PX * 2, MALLOC_CAP_DMA);
    if (!s_line) return false;
    gpio_config_t g = {.pin_bit_mask = 1ULL << DEV_SPI_DC, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&g);
#if DEV_SPI_RST >= 0
    gpio_config_t r = {.pin_bit_mask = 1ULL << DEV_SPI_RST, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&r);
    gpio_set_level(DEV_SPI_RST, 0);
    vTaskDelay(pdMS_TO_TICKS(10));
    gpio_set_level(DEV_SPI_RST, 1);
    vTaskDelay(pdMS_TO_TICKS(120));
#endif
    cmd(0x01, NULL, 0);                              // software reset
    vTaskDelay(pdMS_TO_TICKS(150));
    cmd(0x11, NULL, 0);                              // sleep out
    vTaskDelay(pdMS_TO_TICKS(120));
    uint8_t colmod = 0x55;                           // 16 bits per pixel
    cmd(0x3A, &colmod, 1);
    // MADCTL: colour order (BGR 0x08) and mirroring (MX 0x40, MY 0x80) from the device file
    // turned by 90 or 270 degrees: rows and columns change places (MV 0x20), and which ends are mirrored changes with them
    bool mx = DEV_DISP_MIRROR_X, my = DEV_DISP_MIRROR_Y;
    if (DEV_DISP_TURN == 90) mx = !mx;
    if (DEV_DISP_TURN == 270) my = !my;
    uint8_t madctl = (DEV_DISP_BGR ? 0x08 : 0) | (DEV_DISP_TURN ? 0x20 : 0) | (mx ? 0x40 : 0) | (my ? 0x80 : 0);
    cmd(0x36, &madctl, 1);
    cmd(DEV_DISP_INVERT ? 0x21 : 0x20, NULL, 0);
    cmd(0x13, NULL, 0);                              // normal display mode
    disp_fill(0, 0, DEV_DISP_W, DEV_DISP_H, 0);
    cmd(0x29, NULL, 0);                              // display on
    vTaskDelay(pdMS_TO_TICKS(20));
    ESP_LOGI(TAG, "SPI panel %dx%d up", DEV_DISP_W, DEV_DISP_H);
    return true;
}

// the panel's own sleep: it keeps its picture
void disp_sleep(void) {
    cmd(0x28, NULL, 0);                              // display off
    cmd(0x10, NULL, 0);                              // sleep in
    vTaskDelay(pdMS_TO_TICKS(10));
}
bool disp_wake(void) {
    cmd(0x11, NULL, 0);
    vTaskDelay(pdMS_TO_TICKS(120));
    cmd(0x29, NULL, 0);
    return true;
}

void disp_fill(int x, int y, int w, int h, uint16_t c) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > DEV_DISP_W) w = DEV_DISP_W - x;
    if (y + h > DEV_DISP_H) h = DEV_DISP_H - y;
    if (w <= 0 || h <= 0) return;
    uint16_t sw = (uint16_t)(c << 8 | c >> 8);
    int n = w * h, chunk = n < LINE_PX ? n : LINE_PX;
    for (int i = 0; i < chunk; i++) s_line[i] = sw;
    window(x, y, w, h);
    while (n > 0) {
        int k = n < LINE_PX ? n : LINE_PX;
        push(s_line, k);
        n -= k;
    }
}

// a finished picture of the area; inside the panel (LVGL never draws outside)
void disp_blit(int x, int y, int w, int h, const uint16_t* px) {
    window(x, y, w, h);
    for (int n = w * h; n > 0;) {
        int k = n < LINE_PX ? n : LINE_PX;
        for (int i = 0; i < k; i++) s_line[i] = (uint16_t)(px[i] << 8 | px[i] >> 8);
        push(s_line, k);
        px += k;
        n -= k;
    }
}

static void glyph_put(int x, int y, const uint8_t* g, uint16_t fg, uint16_t bg, int s) {
    int w = 8 * s, h = 16 * s;
    if (x < 0 || y < 0 || x + w > DEV_DISP_W || y + h > DEV_DISP_H) return;
    uint16_t f = (uint16_t)(fg << 8 | fg >> 8), b = (uint16_t)(bg << 8 | bg >> 8);
    for (int row = 0; row < h; row++) {
        uint8_t bits = g[row / s];
        for (int col = 0; col < w; col++) s_line[row % (LINE_PX / w) * w + col] = (bits & (0x80 >> (col / s))) ? f : b;
        if ((row + 1) % (LINE_PX / w) == 0 || row == h - 1) {
            int first = row - row % (LINE_PX / w);
            window(x, y + first, w, row - first + 1);
            push(s_line, w * (row - first + 1));
        }
    }
}

#else
// ---- RGB panels: a frame buffer in PSRAM, read out by the LCD peripheral --------------------------
static esp_lcd_panel_handle_t s_panel;
static uint16_t* s_fb;

#if DEV_SETUP_SPI9
static void spi9_bit(int v) {
    gpio_set_level(DEV_SETUP_SDA, v);
    gpio_set_level(DEV_SETUP_SCL, 0);
    esp_rom_delay_us(1);
    gpio_set_level(DEV_SETUP_SCL, 1);
    esp_rom_delay_us(1);
}
// One 9-bit word, the first bit telling command (0) from data (1), most significant bit first.
static void spi9(int data, uint8_t b) {
    spi9_bit(data);
    for (int i = 7; i >= 0; i--) spi9_bit((b >> i) & 1);
}

static bool panel_setup(void) {
    static const uint8_t init[] = DEV_SETUP_INIT;
    gpio_config_t g = {.pin_bit_mask = (1ULL << DEV_SETUP_SDA) | (1ULL << DEV_SETUP_SCL), .mode = GPIO_MODE_OUTPUT};
    gpio_config(&g);
    gpio_set_level(DEV_SETUP_SCL, 1);
    hal_exp_set(DEV_SETUP_RST_EXP_BIT, false);
    vTaskDelay(pdMS_TO_TICKS(10));
    hal_exp_set(DEV_SETUP_RST_EXP_BIT, true);
    vTaskDelay(pdMS_TO_TICKS(120));
    hal_exp_set(DEV_SETUP_CS_EXP_BIT, false);
    for (int i = 0; i + 4 <= DEV_SETUP_INIT_LEN;) {
        uint8_t reg = init[i], n = init[i + 1];
        int wait = init[i + 2] | init[i + 3] << 8;
        spi9(0, reg);
        for (int k = 0; k < n; k++) spi9(1, init[i + 4 + k]);
        if (wait) vTaskDelay(pdMS_TO_TICKS(wait));
        i += 4 + n;
    }
    hal_exp_set(DEV_SETUP_CS_EXP_BIT, true);
    // GPIO 1 and 2 are shared with the TF card on the 2.8B: let them go again
    gpio_reset_pin(DEV_SETUP_SDA);
    gpio_reset_pin(DEV_SETUP_SCL);
    return true;
}
#endif

bool disp_init(void) {
#if DEV_SETUP_SPI9
    if (!panel_setup()) return false;
#elif defined(DEV_DISP_RST_EXP_BIT)
    // the panel's reset line on the expander: low, then released before the picture stream starts
    hal_exp_set(DEV_DISP_RST_EXP_BIT, false);
    vTaskDelay(pdMS_TO_TICKS(10));
    hal_exp_set(DEV_DISP_RST_EXP_BIT, true);
    vTaskDelay(pdMS_TO_TICKS(120));
    ESP_LOGI(TAG, "panel reset (expander bit %d) pulsed and released", DEV_DISP_RST_EXP_BIT);
#elif defined(DEV_DISP_RST_GPIO)
    gpio_config_t rc = {.pin_bit_mask = 1ULL << DEV_DISP_RST_GPIO, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&rc);
    gpio_set_level(DEV_DISP_RST_GPIO, 0);
    vTaskDelay(pdMS_TO_TICKS(10));
    gpio_set_level(DEV_DISP_RST_GPIO, 1);
    vTaskDelay(pdMS_TO_TICKS(120));
#endif
    static const int data[16] = DEV_RGB_DATA;
    esp_lcd_rgb_panel_config_t pc = {
        .clk_src = LCD_CLK_SRC_DEFAULT,
        .timings = {.pclk_hz = DEV_RGB_PCLK_HZ, .h_res = DEV_DISP_W, .v_res = DEV_DISP_H,
                    .hsync_pulse_width = DEV_RGB_HSYNC_PULSE, .hsync_back_porch = DEV_RGB_HSYNC_BACK,
                    .hsync_front_porch = DEV_RGB_HSYNC_FRONT, .vsync_pulse_width = DEV_RGB_VSYNC_PULSE,
                    .vsync_back_porch = DEV_RGB_VSYNC_BACK, .vsync_front_porch = DEV_RGB_VSYNC_FRONT,
                    .flags.pclk_active_neg = DEV_RGB_PCLK_NEG},
        .data_width = 16,
        .bits_per_pixel = 16,
        .num_fbs = 1,
        .bounce_buffer_size_px = DEV_DISP_W * 10,    // DMA from internal RAM; the frame buffer stays in PSRAM
        .hsync_gpio_num = DEV_RGB_HSYNC_GPIO,
        .vsync_gpio_num = DEV_RGB_VSYNC_GPIO,
        .de_gpio_num = DEV_RGB_DE_GPIO,
        .pclk_gpio_num = DEV_RGB_PCLK_GPIO,
        .disp_gpio_num = -1,
        .flags.fb_in_psram = 1,
    };
    for (int i = 0; i < 16; i++) pc.data_gpio_nums[i] = data[i];
    if (esp_lcd_new_rgb_panel(&pc, &s_panel) != ESP_OK) return false;
    esp_lcd_panel_reset(s_panel);
    if (esp_lcd_panel_init(s_panel) != ESP_OK) return false;
    void* fb = NULL;
    if (esp_lcd_rgb_panel_get_frame_buffer(s_panel, 1, &fb) != ESP_OK || !fb) return false;
    s_fb = fb;
    disp_fill(0, 0, DEV_DISP_W, DEV_DISP_H, 0);
    ESP_LOGI(TAG, "RGB panel %dx%d up", DEV_DISP_W, DEV_DISP_H);
    return true;
}

// The stream of pictures cannot stop and go on in the same place when the chip sleeps: the panel's peripheral is given back
// before, and the panel is started like the first time after it. Its lines are free meanwhile.
void disp_sleep(void) {
    if (s_panel) esp_lcd_panel_del(s_panel);
    s_panel = NULL;
    s_fb = NULL;
}
bool disp_wake(void) { return disp_init(); }

// Writing through the cache: hand the changed rows to the driver, which writes them back to PSRAM.
static void flush(int y, int h) {
    esp_lcd_panel_draw_bitmap(s_panel, 0, y, DEV_DISP_W, y + h, s_fb + (size_t)y * DEV_DISP_W);
}

void disp_fill(int x, int y, int w, int h, uint16_t c) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > DEV_DISP_W) w = DEV_DISP_W - x;
    if (y + h > DEV_DISP_H) h = DEV_DISP_H - y;
    if (w <= 0 || h <= 0) return;
    for (int r = 0; r < h; r++) {
        uint16_t* p = s_fb + (size_t)(y + r) * DEV_DISP_W + x;
        for (int i = 0; i < w; i++) p[i] = c;
    }
    flush(y, h);
}

// a finished picture of the area; inside the panel (LVGL never draws outside)
void disp_blit(int x, int y, int w, int h, const uint16_t* px) {
    for (int r = 0; r < h; r++) memcpy(s_fb + (size_t)(y + r) * DEV_DISP_W + x, px + (size_t)r * w, (size_t)w * 2);
    flush(y, h);
}

static void glyph_put(int x, int y, const uint8_t* g, uint16_t fg, uint16_t bg, int s) {
    int w = 8 * s, h = 16 * s;
    if (x < 0 || y < 0 || x + w > DEV_DISP_W || y + h > DEV_DISP_H) return;
    for (int row = 0; row < h; row++) {
        uint8_t bits = g[row / s];
        uint16_t* p = s_fb + (size_t)(y + row) * DEV_DISP_W + x;
        for (int col = 0; col < w; col++) p[col] = (bits & (0x80 >> (col / s))) ? fg : bg;
    }
    flush(y, h);
}
#endif

void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale) {
    for (; *s; s++, x += 8 * scale) {
        unsigned char ch = (unsigned char)*s;
        if (ch < 32 || ch > 126) ch = '?';
        glyph_put(x, y, font8x16[ch - 32], fg, bg, scale);
    }
}
