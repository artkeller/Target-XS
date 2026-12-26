// Target-XS - Smoketest app: is this the board the build is for? Decided before anything is driven.
// Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The check itself is the devguard component (boards/esp32/devguard), the same the board analyzer runs; the
// board's guard comes from its device file (devguard_board.h, written by tools/tgxs.py).
#include <stdio.h>
#include <string.h>
#include "devguard.h"
#include "devguard_board.h"
#include "esp_log.h"
#include "hal.h"

static const char* TAG = "guard";
static char s_diag[700];

const char* guard_diag(void) { return s_diag; }

guard_result_t guard_run(void) {
    static dg_result_t d;                           // provided here, static: about 800 bytes
    dg_check(&DEV_BOARD, &d);
    guard_result_t r = {.ok = d.ok};
    snprintf(r.reason, sizeof r.reason, "%s", d.reason);
    snprintf(s_diag, sizeof s_diag, "%s", d.ok ? "" : d.diag);
    if (d.diag[0]) ESP_LOGI(TAG, "panel answers: %s", d.diag);
    ESP_LOGI(TAG, "%s", r.reason);
    return r;
}
