// Clock - this is the whole program
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(NULL, NULL, 0);
}
