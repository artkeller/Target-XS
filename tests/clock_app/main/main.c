// Target-XS - test app: the clock service with a stand-in for the PCF85063, for the emulator only
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The stand-in counts seconds and keeps its registers in NVS, as the real one does with a battery. What
// happened while the "board" was off depends on the number of the start:
//   1  the chip never had power before       2  it went on for two hours     3  it lost its time (no battery)
//   4  an earlier release had set it to local time, UTC+60 min
#include <stdio.h>
#include <string.h>
#include "esp_timer.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "pcf85063.h"
#include "timekeep.h"

static uint8_t s_reg[16];
static int64_t s_base, s_t0;        // the time the counter was loaded with, and when
static nvs_handle_t s_nvs;

static void keep(void) { nvs_set_blob(s_nvs, "reg", s_reg, sizeof s_reg); nvs_commit(s_nvs); }

static bool rd(uint8_t reg, uint8_t* b, int n) {
    if (s_base) {
        uint8_t w[1 + PCF_LEN], zone = s_reg[PCF_REG];
        pcf_encode(s_base + (esp_timer_get_time() - s_t0) / 1000000, w);
        memcpy(s_reg + PCF_REG, w + 1, PCF_LEN);
        s_reg[PCF_REG] = zone;
    }
    memcpy(b, s_reg + reg, n);
    return true;
}

static bool wr(const uint8_t* b, int n) {
    memcpy(s_reg + b[0], b + 1, n - 1);
    int64_t raw, utc;
    int off;
    if (b[0] == PCF_REG && pcf_decode(s_reg + PCF_REG, &raw, &utc, &off) != PCF_STOPPED) { s_base = raw; s_t0 = esp_timer_get_time(); }
    keep();
    return true;
}

void app_main(void) {
    if (nvs_flash_init() != ESP_OK) { nvs_flash_erase(); nvs_flash_init(); }
    nvs_open("standin", NVS_READWRITE, &s_nvs);
    int32_t start = 0;
    size_t n = sizeof s_reg;
    nvs_get_i32(s_nvs, "start", &start);
    nvs_set_i32(s_nvs, "start", ++start);
    int64_t raw = 0, utc = 0;
    int off;
    if (start > 1) nvs_get_blob(s_nvs, "reg", s_reg, &n);
    if (start == 1 || start == 3) {
        memset(s_reg, 0, sizeof s_reg);
        s_reg[4] = 0x80;
        for (int i = 0x0B; i < 0x10; i++) s_reg[i] = 0x80;
    } else if (pcf_decode(s_reg + PCF_REG, &raw, &utc, &off) == PCF_OK) {
        s_base = start == 2 ? raw + 7200 : raw + 3600;
        if (start == 4) s_reg[PCF_REG] = 0x84;
        s_t0 = esp_timer_get_time();
    }
    printf("start %d\n", (int)start);
    static const tk_rtc_t rtc = {rd, wr};
    tk_start("standin", "test-P1V1R20", &rtc, TK_POWER_UNKNOWN);
}
