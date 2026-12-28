// Target-XS - the probe: what is on this board? Runs in the RAM; nothing on the board is written
// Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The PC loads it through the chip's boot loader (tools/factory.py probe); after a reset the board runs its own firmware
// again. What it may do is written into the image before it is loaded (s_ask, found by its mark):
//   ASK_NOTHING   looks at the pins only, each with the chip's weak pulls: drives nothing, addresses nobody
//   ASK_BOARD i   then runs the board check of board i and asks its parts: only for a board whose pins fit it
//   ASK_BUSES     then asks around on the buses of known and planned boards that are pulled up here: only when a person said so
// It says the same lines as the analyzer (TGXS board, panel, result, mark, marks, stack), every 2 s.
// Flash and PSRAM are the PC's business (esptool): this program has no code for them.
#include <stdio.h>
#include <string.h>
#include "devguard.h"
#include "fingerprint.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "probeboards.h"

enum { ASK_NOTHING = 0, ASK_BUSES = 1, ASK_BOARD = 0x100 };
// 12 characters of mark, then the wish, little endian; volatile: the PC changes it, the compiler must not know it
__attribute__((used, aligned(4))) static volatile struct {
    char mark[12];
    uint32_t ask;
} s_ask = {{'T', 'G', 'X', 'S', '-', 'P', 'R', 'O', 'B', 'E', '-', '1'}, ASK_NOTHING};

void app_main(void) {
    fp_pins(FP_NEVER_PULL, FP_SLOW);                // before anything else has touched them
    uint32_t ask = s_ask.ask;
    char line[160] = "", result[80] = "TGXS result: not asked";
    static dg_result_t r;                           // static: about 800 bytes
    const dg_board_t *b = NULL, *x = NULL;
    if (ask >= ASK_BOARD && ask - ASK_BOARD < DG_BOARDS_N) {
        x = &DG_BOARDS[ask - ASK_BOARD];
        dg_check(x, &r);
        snprintf(line, sizeof line, "TGXS board %s: %s%s\n", x->id, r.ok ? "passed" : "failed: ", r.ok ? "" : r.reason);
        snprintf(result, sizeof result, "TGXS result: %s", r.ok ? x->id : "none");
        if (r.ok) b = x;
    }
    fp_run(b, FP_BUSES, b || ask == ASK_BUSES ? FP_BUSES_N : 0);
    for (;;) {
        printf("\nTGXS probe: P1V1R14 TGXS-P1V1R14-20261228 ask=%lu (C) 2026 Thomas Walloschke, secon trust consult\n", (unsigned long)ask);
        printf("%s", line);
        if (x && r.diag[0]) printf("TGXS panel %s: %s\n", x->id, r.diag);
        printf("%s\n", result);
        printf("TGXS stack: %u of %d bytes never used\n", (unsigned)uxTaskGetStackHighWaterMark(NULL), CONFIG_ESP_MAIN_TASK_STACK_SIZE);
        fp_print();
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
}
