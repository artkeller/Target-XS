// Target-XS - board analyzer: which board of the database is this? Sets its RTC if it has one.
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One image per chip target, holding the guards of every board of that target (devboards.h, written by
// tools/tgxs.py). It runs each guard with the devguard component - the same check the Smoketest app runs -
// and reports on the console, in lines a program can read:
//   TGXS board <id>: passed | failed: <reason>
//   TGXS result: <id> | none | ambiguous <id>,<id>
// Then the board's clock service runs (boards/esp32/timekeep, the same as in the apps): "clock?" and
// "settime ..." on the console set the clock and keep the time zone in NVS, where the app that follows finds
// it. It runs only when exactly one board was found - otherwise it is not known where an RTC would be.
//   TGXS stack: <n> of <size> bytes never used   (after the checks; for the stack size)
// It also looks for the parts a user can add (catalog/options), only at addresses the board leaves free, and
// keeps the result as the board's profile for the apps:
//   TGXS options: board=<id> <part>=<state>[@<address>] ...   (options.h)
// It records the board's fingerprint (fingerprint.h), known board or not: every pin, every address that answers, identity
// registers. The PC judges it, not the analyzer:
//   TGXS mark <name> <value> ...   and   TGXS marks <number>
// The result lines are repeated every 2 s, so a PC that connects late still reads them. Apart from the
// guard reads and the clock, nothing is driven: no display, no backlight, no sound.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "devboards.h"
#include "devguard.h"
#include "esp_log.h"
#include "fingerprint.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "options.h"
#include "timekeep.h"

static const char* TAG = "analyzer";
static const dg_board_t* s_board;       // the one found

static bool rtc_read(uint8_t reg, uint8_t* buf, int n) { return dg_i2c(s_board, (uint8_t)s_board->rtc_pcf85063, &reg, 1, buf, n); }
static bool rtc_write(const uint8_t* buf, int n) { return dg_i2c(s_board, (uint8_t)s_board->rtc_pcf85063, buf, n, NULL, 0); }

static bool opt_read(uint8_t addr, uint8_t reg, uint16_t* v) {
    uint8_t b[2];
    if (!dg_i2c_probe(s_board, addr) || !dg_i2c(s_board, addr, &reg, 1, b, 2)) return false;
    *v = (uint16_t)(b[0] << 8 | b[1]);
    return true;
}

static char s_options[200];

static void options(void) {
    static opt_profile_t p;
    opt_check(OPT_PARTS, OPT_PARTS_N, &DG_OPTIONS[s_board - DG_BOARDS], opt_read, &p);
    if (!opt_save(&p)) ESP_LOGW(TAG, "the profile of added parts could not be kept (NVS)");
    opt_line(&p, s_board->id, s_options, sizeof s_options);
    printf("%s\n", s_options);
}

void app_main(void) {
    fp_pins(FP_NEVER_PULL, FP_SLOW);                       // before anything else has touched them
    printf("\nTarget-XS board analyzer %s, magic %s, %d boards known for this chip\n", "P1V1R19",
           "TGXS-P1V1R19-20261230", DG_BOARDS_N);
    printf("(C) 2026 Thomas Walloschke, secon trust consult\n");
    const dg_board_t* found[DG_BOARDS_N];
    int n_found = 0;
    char lines[DG_BOARDS_N][160];
    for (int i = 0; i < DG_BOARDS_N; i++) {
        static dg_result_t r;                       // provided here, static: about 800 bytes
        dg_check(&DG_BOARDS[i], &r);
        snprintf(lines[i], sizeof lines[i], "TGXS board %s: %s%s", DG_BOARDS[i].id, r.ok ? "passed" : "failed: ",
                 r.ok ? "" : r.reason);
        printf("%s\n", lines[i]);
        if (r.diag[0]) printf("TGXS panel %s: %s\n", DG_BOARDS[i].id, r.diag);
        if (r.ok) found[n_found++] = &DG_BOARDS[i];
    }
    char result[160];
    if (n_found == 1)
        snprintf(result, sizeof result, "TGXS result: %s", found[0]->id);
    else if (n_found == 0)
        snprintf(result, sizeof result, "TGXS result: none");
    else {
        snprintf(result, sizeof result, "TGXS result: ambiguous ");
        for (int i = 0; i < n_found; i++) {
            strncat(result, found[i]->id, sizeof result - strlen(result) - 2);
            if (i + 1 < n_found) strncat(result, ",", sizeof result - strlen(result) - 1);
        }
    }
    printf("%s\n", result);
    fp_run(n_found == 1 ? found[0] : NULL, FP_BUSES, FP_BUSES_N);
    fp_print();
    // the main task's stack: what was never used (the size in sdkconfig.base is set from this, not estimated)
    char stack[80];
    snprintf(stack, sizeof stack, "TGXS stack: %u of %d bytes never used", (unsigned)uxTaskGetStackHighWaterMark(NULL),
             CONFIG_ESP_MAIN_TASK_STACK_SIZE);
    printf("%s\n", stack);

    if (n_found == 1) {
        s_board = found[0];
        esp_err_t e = nvs_flash_init();
        if (e != ESP_OK) ESP_LOGW(TAG, "NVS not readable (%s): the time zone is not kept", esp_err_to_name(e));
        options();
        tk_command("options?", options);
        static const tk_rtc_t rtc = {rtc_read, rtc_write};
        tk_start(s_board->id, "analyzer-P1V1R19", s_board->rtc_pcf85063 ? &rtc : NULL, TK_POWER_UNKNOWN);
    }
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        for (int i = 0; i < DG_BOARDS_N; i++) printf("%s\n", lines[i]);
        printf("%s\n%s\n", result, stack);
        fp_print();
        if (s_options[0]) printf("%s\n", s_options);
    }
}
