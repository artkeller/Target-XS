// Target-XS - the probe: what is on this board? Runs in the RAM; nothing on the board is written
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The PC loads it through the chip's boot loader (tools/factory.py probe); after a reset the board runs its own firmware
// again. What it may do is written into the image before it is loaded (s_ask, found by its mark):
//   ASK_NOTHING   looks at the pins only, each with the chip's weak pulls: drives nothing, addresses nobody
//   ASK_BOARD i   then runs the board check of board i and asks its parts: only for a board whose pins fit it
//   ASK_BUSES     then asks around on the buses of known and planned boards that are pulled up here: only when a person said so
//   BY_UART       on an ESP32-S3: the PC is connected through a serial bridge, so report there. Without it the ESP32-S3 reports
//                 over its own USB only and leaves GPIO 43 alone: on the ws43b that is a line of RS485 or CAN
// It says the same lines as the analyzer (TGXS board, panel, result, mark, marks, stack), every 2 s.
// Flash and PSRAM are the PC's business (esptool): this program has no code for them.
#include <stdio.h>
#include <string.h>
#include "devguard.h"
#include "fingerprint.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "probeboards.h"
#if CONFIG_IDF_TARGET_ESP32S3
#include "driver/uart.h"
#include "esp_rom_uart.h"
#endif

enum { ASK_NOTHING = 0, ASK_BUSES = 1, ASK_BOARD = 0x100, BY_UART = 0x10000 };
// 12 characters of mark, then the wish, little endian; volatile: the PC changes it, the compiler must not know it
__attribute__((used, aligned(4))) static volatile struct {
    char mark[12];
    uint32_t ask;
} s_ask = {{'T', 'G', 'X', 'S', '-', 'P', 'R', 'O', 'B', 'E', '-', '1'}, ASK_NOTHING};

#if CONFIG_IDF_TARGET_ESP32S3
static int uart_write(void* c, const char* s, int n) {
    for (int i = 0; i < n; i++) esp_rom_output_tx_one_char((uint8_t)s[i]);
    return n;
}
static void to_uart(void) {
    uart_config_t c = {.baud_rate = 115200, .data_bits = UART_DATA_8_BITS, .stop_bits = UART_STOP_BITS_1, .source_clk = UART_SCLK_DEFAULT};
    uart_param_config(UART_NUM_0, &c);
    esp_rom_output_set_as_console(ESP_ROM_UART_0);
    stdout = funopen(NULL, NULL, uart_write, NULL, NULL);
}
#endif

void app_main(void) {
    fp_pins(FP_NEVER_PULL, FP_SLOW);                // before anything else has touched them
    uint32_t ask = s_ask.ask;
#if CONFIG_IDF_TARGET_ESP32S3
    if (ask & BY_UART) to_uart();
#endif
    ask &= ~(uint32_t)BY_UART;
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
        printf("\nTGXS probe: P1V1R17 TGXS-P1V1R17-20261230 ask=%lu (C) 2026 Thomas Walloschke, secon trust consult\n", (unsigned long)ask);
        printf("%s", line);
        if (x && r.diag[0]) printf("TGXS panel %s: %s\n", x->id, r.diag);
        printf("%s\n", result);
        printf("TGXS stack: %u of %d bytes never used\n", (unsigned)uxTaskGetStackHighWaterMark(NULL), CONFIG_ESP_MAIN_TASK_STACK_SIZE);
        fp_print();
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
}
