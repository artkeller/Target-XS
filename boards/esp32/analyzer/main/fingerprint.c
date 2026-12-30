// Target-XS - the fingerprint of a board (fingerprint.h)
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "fingerprint.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "driver/gpio.h"
#include "esp_chip_info.h"
#include "esp_efuse.h"
#if !CONFIG_APP_BUILD_TYPE_PURE_RAM_APP
#include "esp_flash.h"
#endif
#include "esp_rom_gpio.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if CONFIG_SPIRAM
#include "esp_psram.h"
#endif

#define SETTLE_US 200           // a pin follows its internal pull within some microseconds; an external one wins
#define SLOW_MS 50              // an analog pin has a capacitor behind it, which takes its time

static char s_text[2600];
static int s_n;

static void mark(const char* name, const char* fmt, ...) {
    size_t at = strlen(s_text);
    va_list a;
    va_start(a, fmt);
    int k = snprintf(s_text + at, sizeof s_text - at, "TGXS mark %s ", name);
    if (k > 0 && at + k < sizeof s_text) k += vsnprintf(s_text + at + k, sizeof s_text - at - k, fmt, a);
    va_end(a);
    if (k < 0 || at + k + 2 > sizeof s_text) {
        s_text[at] = 0;         // no half lines
        return;
    }
    strcat(s_text, "\n");
    s_n++;
}

// pins that belong to the flash, the PSRAM or the console: not looked at
static bool occupied(int pin) {
#if CONFIG_IDF_TARGET_ESP32
    return pin == 1 || pin == 3 || (pin >= 6 && pin <= 11);
#else
    return pin == 19 || pin == 20 || (pin >= 26 && pin <= 37);
#endif
}

static bool level(int pin, gpio_pull_mode_t pull, bool slow) {
    gpio_set_pull_mode(pin, pull);
    if (slow) vTaskDelay(pdMS_TO_TICKS(SLOW_MS));
    else esp_rom_delay_us(SETTLE_US);
    return gpio_get_level(pin);
}

// u: held up from outside; d: held down; o: open; l: low against our pull-down, not tried further; 0 1: a pin without
// pulls of its own, as it reads
static char look(int pin, bool never_pull, bool slow) {
    if (!GPIO_IS_VALID_OUTPUT_GPIO(pin)) return gpio_get_level(pin) ? '1' : '0';
    char c = level(pin, GPIO_PULLDOWN_ONLY, slow) ? 'u' : never_pull ? 'l' : level(pin, GPIO_PULLUP_ONLY, slow) ? 'o' : 'd';
    gpio_set_pull_mode(pin, GPIO_FLOATING);
    return c;
}

void fp_pins(uint64_t never_pull, uint64_t slow_pins) {
    char line[GPIO_NUM_MAX * 5 + 1] = "";
    for (int pin = 0; pin < GPIO_NUM_MAX; pin++) {
        if (!GPIO_IS_VALID_GPIO(pin)) continue;
        char c = '-';                           // not looked at: that is not the same as nothing there
        if (!occupied(pin)) {
            esp_rom_gpio_pad_select_gpio(pin);
            gpio_set_direction(pin, GPIO_MODE_INPUT);
            bool never = never_pull >> pin & 1;
            bool slow = slow_pins >> pin & 1;
            c = look(pin, never, slow);
            for (int k = 0; k < 4; k++)
                if (look(pin, never, slow) != c) c = 'x';     // not the same each time
            gpio_set_direction(pin, GPIO_MODE_DISABLE);
        }
        size_t at = strlen(line);
        snprintf(line + at, sizeof line - at, "%s%d:%c", at ? " " : "", pin, c);
    }
    mark("pins", "%s", line);
}

static bool never(const fp_bus_t* b, int a) { return b->never[a >> 6] >> (a & 63) & 1; }

static bool reg_read(const dg_board_t* at, const fp_read_t* r, uint8_t* v) {
    uint8_t w[2] = {(uint8_t)(r->reg_bytes == 2 ? r->reg >> 8 : r->reg), (uint8_t)r->reg};
    if (r->reg_bytes == 2) return dg_i2c(at, r->addr, w, 2, v, r->n);
    // one register at a time: not every part counts on by itself (the QMI8658 only after its start-up)
    for (int i = 0; i < r->n; i++) {
        w[0] = (uint8_t)(r->reg + i);
        if (!dg_i2c(at, r->addr, w, 1, v + i, 1)) return false;
    }
    return true;
}

static void bus(const fp_bus_t* b, const fp_bus_t* all, int n, bool reads) {
    dg_board_t at = {.i2c_sda = b->sda, .i2c_scl = b->scl, .i2c_hz = 100000};
    char name[40], seen[400] = "", skip[400] = "";
    uint64_t hit[2] = {0, 0};
    for (int a = 0x08; a < 0x78; a++) {
        bool no = false;
        for (int i = 0; i < n; i++) no = no || (all[i].sda == b->sda && all[i].scl == b->scl && never(&all[i], a));
        char h[8];
        snprintf(h, sizeof h, " %02X", a);
        if (no) strcat(skip, h);
        else if (dg_i2c_probe(&at, (uint8_t)a) && dg_i2c_probe(&at, (uint8_t)a)) {
            strcat(seen, h);
            hit[a >> 6] |= 1ULL << (a & 63);
        }
    }
    snprintf(name, sizeof name, "i2c.%d.%d", b->sda, b->scl);
    mark(name, "%s", seen[0] ? seen + 1 : "none");
    if (skip[0]) {
        snprintf(name, sizeof name, "i2c.%d.%d.not_asked", b->sda, b->scl);
        mark(name, "%s", skip + 1);
    }
    uint8_t v[8];
    if (b->planned) {
        reads = (hit[b->first.addr >> 6] >> (b->first.addr & 63) & 1) && reg_read(&at, &b->first, v) && v[0] == b->first_value;
        if (reads) mark("resembles", "%s (%s answers)", b->id, b->first.what);
    }
    for (int i = 0; reads && i < b->n_reads; i++) {
        const fp_read_t* r = &b->reads[i];
        if (!(hit[r->addr >> 6] >> (r->addr & 63) & 1)) continue;
        char hex[3 * 8 + 1] = "";
        snprintf(name, sizeof name, "%s.%02X", r->what, r->addr);
        if (!reg_read(&at, r, v)) {
            mark(name, "no answer");
            continue;
        }
        for (int k = 0; k < r->n && k < 8; k++) snprintf(hex + 3 * k, 4, " %02X", v[k]);
        mark(name, "%s", hex + 1);
    }
}

static bool held_up(int pin) {
    esp_rom_gpio_pad_select_gpio(pin);
    gpio_set_direction(pin, GPIO_MODE_INPUT);
    bool up = level(pin, GPIO_PULLDOWN_ONLY, false);
    gpio_set_pull_mode(pin, GPIO_FLOATING);
    gpio_set_direction(pin, GPIO_MODE_DISABLE);
    return up;
}

void fp_run(const dg_board_t* board, const fp_bus_t* buses, int n) {
    esp_chip_info_t ci;
    esp_chip_info(&ci);
    mark("chip", "%s rev %d.%d package %lu cores %d", CONFIG_IDF_TARGET, ci.revision / 100, ci.revision % 100, (unsigned long)esp_efuse_get_pkg_ver(), ci.cores);
#if !CONFIG_APP_BUILD_TYPE_PURE_RAM_APP      // the probe leaves flash and PSRAM to the PC
    uint32_t id = 0, size = 0;
    esp_flash_read_id(NULL, &id);
    esp_flash_get_physical_size(NULL, &size);
    mark("flash", "id %06lX, %lu KB", (unsigned long)id, (unsigned long)(size >> 10));
#if CONFIG_SPIRAM
    mark("psram", "octal %u KB", esp_psram_is_initialized() ? (unsigned)(esp_psram_get_size() >> 10) : 0);
#else
    mark("psram", "not looked for");
#endif
#endif
    if (board && board->panel) {
        static const uint8_t CMD[] = {0x04, 0xD3, 0xDA, 0xDB, 0xDC};
        for (int i = 0; i < (int)sizeof CMD; i++) {
            uint8_t v[5];
            char name[12];
            snprintf(name, sizeof name, "panel.%02X", CMD[i]);
            if (dg_panel_id(board, CMD[i], v, sizeof v)) mark(name, "%02X %02X %02X %02X %02X", v[0], v[1], v[2], v[3], v[4]);
        }
    }
    for (int i = 0; i < n; i++) {
        const fp_bus_t* b = &buses[i];
        if (board) {
            if (!b->planned && !strcmp(b->id, board->id)) bus(b, buses, n, true);
            continue;
        }
        bool again = false;                     // two boards with their bus on the same pins: once
        for (int k = 0; k < i; k++) again = again || (buses[k].sda == b->sda && buses[k].scl == b->scl);
        // only where both lines are held up from outside: that is a bus, and an idle one
        if (!again && held_up(b->sda) && held_up(b->scl)) bus(b, buses, n, false);
    }
}

void fp_print(void) { printf("%sTGXS marks %d\n", s_text, s_n); }
