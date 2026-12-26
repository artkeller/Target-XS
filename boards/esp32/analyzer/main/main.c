// Target-XS - board analyzer: which board of the database is this? Sets its RTC if it has one.
// Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One image per chip target, holding the guards of every board of that target (devboards.h, written by
// tools/tgxs.py). It runs each guard with the devguard component - the same check the Smoketest app runs -
// and reports on the console, in lines a program can read:
//   TGXS board <id>: passed | failed: <reason>
//   TGXS result: <id> | none | ambiguous <id>,<id>
// Then it waits for "time <seconds since 1970, UTC> [<offset in minutes> | utc]" on the console; if the board
// found has an RTC, the RTC is set and read back - to local time (UTC + offset) when an offset is given, to
// UTC with "utc" or without a second word (older PCs). Which one it holds is written into the RTC too
// (rtc_zone.h), so the app that follows can show it:
//   TGXS rtc: set <YYYY-MM-DD hh:mm:ss> local UTC+01:00 | set <...> UTC | none on this board | did not answer
//              | no board | no time received
//   TGXS stack: <n> of <size> bytes never used   (after the checks and after the RTC; for the stack size)
// The result lines are repeated every 2 s, so a PC that connects late still reads them. Apart from the
// guard reads and the RTC, nothing is driven: no display, no backlight, no sound.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "devboards.h"
#include "devguard.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#else
#include "driver/uart.h"
#include "driver/uart_vfs.h"
#endif

static const char* TAG = "analyzer";

static void console_init(void) {
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    usb_serial_jtag_driver_config_t c = {.rx_buffer_size = 256, .tx_buffer_size = 1024};
    usb_serial_jtag_driver_install(&c);
    usb_serial_jtag_vfs_use_driver();
#else
    uart_driver_install(UART_NUM_0, 512, 0, 0, NULL, 0);
    uart_vfs_dev_use_driver(UART_NUM_0);
#endif
}

static int console_getc(int ms) {
    uint8_t c;
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    int n = usb_serial_jtag_read_bytes(&c, 1, pdMS_TO_TICKS(ms));
#else
    int n = uart_read_bytes(UART_NUM_0, &c, 1, pdMS_TO_TICKS(ms));
#endif
    return n == 1 ? c : -1;
}

void app_main(void) {
    console_init();
    printf("\nTarget-XS board analyzer %s, magic %s, %d boards known for this chip\n", "P1V1R1",
           "TGXS-P1V1R1-20261225", DG_BOARDS_N);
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
    // the main task's stack: what was never used (the size in sdkconfig.base is set from this, not estimated)
    printf("TGXS stack: %u of %d bytes never used\n", (unsigned)uxTaskGetStackHighWaterMark(NULL),
           CONFIG_ESP_MAIN_TASK_STACK_SIZE);

    char rtc[96] = "";
    char cmd[64];
    int len = 0;
    TickType_t t0 = xTaskGetTickCount(), t_say = t0;
    for (;;) {
        int c = console_getc(100);
        if (c >= 0 && !rtc[0]) {
            if (c == '\n' || c == '\r') {
                cmd[len] = 0;
                if (strncmp(cmd, "time ", 5) == 0) {
                    char* rest = NULL;
                    time_t utc = (time_t)strtoll(cmd + 5, &rest, 10);
                    while (rest && *rest == ' ') rest++;
                    bool as_utc = !rest || !*rest || strncmp(rest, "utc", 3) == 0;
                    int offset_min = as_utc ? 0 : (int)strtol(rest, NULL, 10);
                    char now[64] = "";
                    if (n_found != 1)
                        snprintf(rtc, sizeof rtc, "TGXS rtc: no board");
                    else if (!found[0]->rtc_pcf85063)
                        snprintf(rtc, sizeof rtc, "TGXS rtc: none on this board");
                    else if (dg_rtc_set(found[0], utc, as_utc, offset_min, now, sizeof now))
                        snprintf(rtc, sizeof rtc, "TGXS rtc: set %s", now);
                    else
                        snprintf(rtc, sizeof rtc, "TGXS rtc: did not answer");
                    printf("%s\n", rtc);
                    printf("TGXS stack: %u of %d bytes never used\n", (unsigned)uxTaskGetStackHighWaterMark(NULL),
                           CONFIG_ESP_MAIN_TASK_STACK_SIZE);
                }
                len = 0;
            } else if (len < (int)sizeof cmd - 1) {
                cmd[len++] = (char)c;
            }
        }
        TickType_t now = xTaskGetTickCount();
        if (!rtc[0] && now - t0 > pdMS_TO_TICKS(120000)) snprintf(rtc, sizeof rtc, "TGXS rtc: no time received");
        if (now - t_say >= pdMS_TO_TICKS(2000)) {
            t_say = now;
            for (int i = 0; i < DG_BOARDS_N; i++) printf("%s\n", lines[i]);
            printf("%s\n", result);
            if (rtc[0]) printf("%s\n", rtc);
            ESP_LOGD(TAG, "waiting");
        }
    }
}
