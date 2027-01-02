// Target-XS - the look program: "do you see something?" Runs in the RAM; nothing on the board is written
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// First it looks at the pins, as the probe does, and drives nothing. Then it waits for the PC (docs/onboard.html), which asks a
// person what is to be seen and says the next picture. The pins it drives come from the board's file, by way of the PC:
//   @<number> <command> *<CRC-16/CCITT of everything before " *", 4 hex digits>      answer: TGXS @<number> ok ... | no <why>
//   pins mosi miso sclk cs dc rst light light_on_level     touch clk din dout cs      led r g b level_for_on
//   disp mode kHz madctl invert width height   reg <hex> <hex> ...   show <picture> [x y]
//   light 0|1|2   0 off, 1 on, 2 blinking      flip 0|1   the red picture, its bytes in turn      lamp r g b   0 or 1 each
//   finger        how the touch panel reads now             rest   everything off
//   img y rows    rows of a picture follow after the "ok": 2 bytes a pixel as the display takes them, then their CRC (high byte
//                 first); drawn if that is right: TGXS img ok | no <why>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/uart.h"
#include "esp_rom_gpio.h"
#include "esp_rom_uart.h"
#include "esp_rom_sys.h"
#include "fingerprint.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal/uart_ll.h"
#include "panel.h"
#include "probeboards.h"

// 11 characters of mark, then the speed of the line the PC loads it at, little endian; volatile: the PC changes it
__attribute__((used, aligned(4))) static volatile struct {
    char mark[12];
    uint32_t baud;
} s_ask = {{'T', 'G', 'X', 'S', '-', 'L', 'O', 'O', 'K', '-', '0', '1'}, 115200};

static panel_pins_t s_pins = {-1, -1, -1, -1, -1, -1};
static int s_light = -1, s_on, s_tp[4] = {-1, -1, -1, -1}, s_led[3] = {-1, -1, -1}, s_led_on;
static int s_blink, s_flip, s_img_y, s_img_rows;

static uint16_t crc(const void* p, int n) {
    const uint8_t* s = p;
    uint16_t c = 0xFFFF;
    for (int i = 0; i < n; i++) {
        c ^= (uint16_t)(s[i] << 8);
        for (int k = 0; k < 8; k++) c = c & 0x8000 ? (uint16_t)(c << 1 ^ 0x1021) : (uint16_t)(c << 1);
    }
    return c;
}

// a pin this program may drive: it exists, it can, and it is not the flash's or the console's
static bool may(int p) { return GPIO_IS_VALID_OUTPUT_GPIO(p) && p != 1 && p != 3 && !(p >= 6 && p <= 11); }

static void out(int p, int level) {
    gpio_set_level(p, level);
    gpio_config_t c = {.pin_bit_mask = 1ULL << p, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&c);
    gpio_set_level(p, level);
}
static void light(bool on) {
    if (s_light >= 0) gpio_set_level(s_light, on ? s_on : !s_on);
}
static void lamp(int r, int g, int b) {
    int v[3] = {r, g, b};
    for (int i = 0; i < 3; i++)
        if (s_led[i] >= 0) gpio_set_level(s_led[i], v[i] ? s_led_on : !s_led_on);
}

// XPT2046, bit by bit: the last of several conversions, power-down between them (boards/esp32/board/touch.c says why)
static int tp(uint8_t c) {
    gpio_set_level(s_tp[3], 0);
    for (int i = 7; i >= 0; i--) {
        gpio_set_level(s_tp[1], c >> i & 1);
        esp_rom_delay_us(1);
        gpio_set_level(s_tp[0], 1);
        esp_rom_delay_us(1);
        gpio_set_level(s_tp[0], 0);
    }
    gpio_set_level(s_tp[1], 0);
    int v = 0;
    for (int i = 0; i < 16; i++) {
        esp_rom_delay_us(1);
        gpio_set_level(s_tp[0], 1);
        esp_rom_delay_us(1);
        v = v << 1 | gpio_get_level(s_tp[2]);
        gpio_set_level(s_tp[0], 0);
    }
    gpio_set_level(s_tp[3], 1);
    return v >> 3 & 0xFFF;
}
static int last(uint8_t c, int n) {
    int v = 0;
    while (n--) v = tp(c);
    return v;
}
static void tp_lines(void) {
    out(s_tp[3], 1);
    out(s_tp[0], 0);
    out(s_tp[1], 0);
    esp_rom_gpio_pad_select_gpio(s_tp[2]);
    gpio_set_direction(s_tp[2], GPIO_MODE_INPUT);
}

static int ints(char* s, int* v, int max) {
    int n = 0;
    for (char* t = strtok(s, " "); t; t = strtok(NULL, " ")) {
        char* e;
        if (n == max) return -1;
        v[n++] = (int)strtol(t, &e, 0);
        if (*e) return -1;
    }
    return n;
}

static const char* act(char* s, char* more, int room) {
    int v[8];
    char* arg = strchr(s, ' ');
    if (arg) *arg++ = 0;
    else arg = s + strlen(s);
    if (!strcmp(s, "pins")) {
        if (ints(arg, v, 8) != 8) return "numbers";
        for (int i = 0; i < 7; i++)
            if (i != 1 && !(i == 5 && v[i] < 0) && !may(v[i])) return "pin";
        s_pins = (panel_pins_t){v[0], v[1], v[2], v[3], v[4], v[5]};
        s_light = v[6];
        s_on = v[7];
        out(s_light, !s_on);
    } else if (!strcmp(s, "touch")) {
        if (ints(arg, v, 4) != 4 || !may(v[0]) || !may(v[1]) || !GPIO_IS_VALID_GPIO(v[2]) || !may(v[3])) return "pin";
        memcpy(s_tp, v, sizeof s_tp);
    } else if (!strcmp(s, "led")) {
        if (ints(arg, v, 4) != 4 || !may(v[0]) || !may(v[1]) || !may(v[2])) return "pin";
        s_led_on = v[3];
        for (int i = 0; i < 3; i++) out(s_led[i] = v[i], !s_led_on);
    } else if (!strcmp(s, "disp")) {
        if (ints(arg, v, 6) != 6) return "numbers";
        if (s_pins.dc < 0) return "no pins";
        if (v[0] < 0 || v[0] > 3 || v[1] < 1000 || v[1] > 80000 || v[4] < 64 || v[4] > 480 || v[5] < 64 || v[5] > 480) return "range";
        s_flip = 0;
        return panel_start(&s_pins, &(panel_set_t){v[0], v[1], v[2], v[3], v[4], v[5]});
    } else if (!strcmp(s, "reg")) {
        uint8_t d[17];
        int n = 0;
        for (char* t = strtok(arg, " "); t && n < 17; t = strtok(NULL, " ")) d[n++] = (uint8_t)strtol(t, NULL, 16);
        return n ? panel_reg(d[0], d + 1, n - 1) : "numbers";
    } else if (!strcmp(s, "show")) {
        char* xy = strchr(arg, ' ');
        if (xy) *xy++ = 0;
        s_flip = 0;
        v[0] = v[1] = 500;
        if (xy && ints(xy, v, 2) != 2) return "numbers";
        return panel_show(arg, v[0], v[1]);
    } else if (!strcmp(s, "light")) {
        if (ints(arg, v, 1) != 1 || s_light < 0) return "no pins";
        s_blink = v[0] == 2;
        light(v[0] != 0);
    } else if (!strcmp(s, "flip")) {
        if (ints(arg, v, 1) != 1) return "numbers";
        s_flip = v[0];
    } else if (!strcmp(s, "lamp")) {
        if (ints(arg, v, 3) != 3) return "numbers";
        lamp(v[0], v[1], v[2]);
    } else if (!strcmp(s, "finger")) {
        if (s_tp[3] < 0) return "no pins";
        bool shared = s_tp[0] == s_pins.sclk;
        if (shared) panel_bus_free();
        tp_lines();
        tp(0x80);
        int z = 4095 + last(0xB0, 2) - last(0xC0, 2);
        int x = last(0xD0, 4), y = last(0x90, 4);
        tp(0x90);
        snprintf(more, room, " %d %d %d", x, y, z);
        if (shared) return panel_bus_back();
    } else if (!strcmp(s, "rest")) {
        s_blink = s_flip = 0;
        light(false);
        lamp(0, 0, 0);
    } else if (!strcmp(s, "img")) {
        if (ints(arg, v, 2) != 2) return "numbers";
        if (!panel_rows(v[0], v[1])) return "range";
        s_flip = 0;
        s_img_y = v[0];
        s_img_rows = v[1];
    } else if (strcmp(s, "hello")) return "unknown";
    return NULL;
}

static void heard(char* l) {
    char* star = strrchr(l, '*');
    char* w = strchr(l, ' ');
    if (l[0] != '@' || !star || star == l || star[-1] != ' ' || !w || w >= star) return;      // noise: nobody asked anything
    int id = atoi(l + 1);
    star[-1] = 0;
    char more[48] = "";
    const char* e = strtol(star + 1, NULL, 16) == crc(l, (int)strlen(l)) ? act(w + 1, more, sizeof more) : "damaged";
    if (e) printf("\nTGXS @%d no %s\n", id, e);
    else printf("\nTGXS @%d ok%s\n", id, more);
}

// the rows announced by "img": the line is read without a pause, its buffer in the chip holds only 128 bytes
static void rows_in(uart_dev_t* u) {
    int want = panel_rows(s_img_y, s_img_rows), n = 0;
    uint8_t *d = panel_rows_at(), sum[2] = {0};
    TickType_t last = xTaskGetTickCount();
    s_img_rows = 0;
    while (n < want + 2 && xTaskGetTickCount() - last < pdMS_TO_TICKS(600)) {
        if (!uart_ll_get_rxfifo_len(u)) continue;
        uint8_t c;
        uart_ll_read_rxfifo(u, &c, 1);
        if (n < want) d[n] = c;
        else sum[n - want] = c;
        n++;
        last = xTaskGetTickCount();
    }
    const char* e = n < want + 2 ? "short" : crc(d, want) != (sum[0] << 8 | sum[1]) ? "damaged" : panel_rows_show(s_img_y, want);
    if (e) printf("\nTGXS img no %s\n", e);
    else printf("\nTGXS img ok\n");
}

void app_main(void) {
    fp_pins(FP_NEVER_PULL, FP_SLOW);                // before anything else has touched them
    fp_run(NULL, FP_BUSES, 0);
    if (s_ask.baud != 115200) {
        esp_rom_output_tx_wait_idle(0);
        uart_set_baudrate(UART_NUM_0, s_ask.baud);
    }
    char l[128];
    int n = 0;
    bool asked = false, on = true;
    int64_t next = 0, turn = 0;
    uart_dev_t* u = UART_LL_GET_HW(0);
    for (;;) {
        int64_t now = (int64_t)xTaskGetTickCount() * portTICK_PERIOD_MS;
        while (uart_ll_get_rxfifo_len(u)) {
            uint8_t c;
            uart_ll_read_rxfifo(u, &c, 1);
            if (c == '\n' || c == '\r') {
                l[n] = 0;
                if (n) {
                    asked = asked || l[0] == '@';
                    heard(l);
                    if (s_img_rows) rows_in(u);
                }
                n = 0;
            } else if (n < (int)sizeof l - 1) l[n++] = (char)c;
        }
        if (!asked && now >= next) {                // until the PC speaks: who I am and what I saw
            next = now + 1000;
            printf("\nTGXS look: P1V1R20 TGXS-P1V1R20-20270102 (C) 2026 Thomas Walloschke, secon trust consult\n");
            fp_print();
        }
        if (now >= turn) {
            turn = now + 700;
            on = !on;
            if (s_blink) light(on);
            if (s_flip) panel_flip();
        }
        vTaskDelay(1);
    }
}
