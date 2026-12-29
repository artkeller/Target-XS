// Target-XS - test app: a stand-in for the MAX17048 at 0x36; from the fourth start on its battery is off
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include <string.h>
#include "battery.h"
#include "devoptions.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "options.h"
#include "timekeep.h"

static int32_t s_start;
static int s_reads;

static bool gauge(uint8_t addr, uint8_t reg, uint16_t* v) {
    s_reads++;
    if (addr != 0x36 || s_start >= 4) return false;
    *v = reg == 0x02 ? 49536 : reg == 0x04 ? 0x4080 : reg == 0x08 ? 0x0012 : reg == 0x16 ? (uint16_t)-40 : 0;
    return true;
}
static void use(const opt_profile_t* p) {
    const opt_entry_t* g = opt_find(p, "max17048");
    bat_gauge(g ? g->addr : 0, gauge);
}
static void look(void) {
    static opt_profile_t p;
    char l[200];
    opt_check(OPT_PARTS, OPT_PARTS_N, &DEV_OPTIONS, gauge, &p);
    opt_save(&p);
    use(&p);
    opt_line(&p, "standin", l, sizeof l);
    printf("%s\n", l);
}
static uint8_t s_reg[16];
static bool rd(uint8_t reg, uint8_t* b, int n) { memcpy(b, s_reg + reg, n); return true; }
static bool wr(const uint8_t* b, int n) { memcpy(s_reg + b[0], b + 1, n - 1); return true; }

void app_main(void) {
    if (nvs_flash_init() != ESP_OK) { nvs_flash_erase(); nvs_flash_init(); }
    nvs_handle_t h;
    nvs_open("standin", NVS_READWRITE, &h);
    nvs_get_i32(h, "start", &s_start);
    nvs_set_i32(h, "start", ++s_start);
    nvs_commit(h);
    static opt_profile_t p;
    char l[200] = "none";
    if (opt_load(&p)) { use(&p); opt_line(&p, "standin", l, sizeof l); }
    tk_command("options?", look);
    static const tk_rtc_t rtc = {rd, wr};
    tk_start("standin", "test-P1V1R15", &rtc, TK_POWER_UNKNOWN);
    for (int i = 0;; i++) {
        char t[48];
        bat_tick();
        if (i % 10 == 0) {
            printf("profile %s, bus reads %d\n", strrchr(l, ' ') ? strrchr(l, ' ') + 1 : l, s_reads);
            if (bat_text(t, sizeof t)) printf("%s\n", t);
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}
