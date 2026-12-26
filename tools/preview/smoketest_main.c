// Target-XS - PC preview of the Smoketest: its screen after the start, from the board's resolved layout
// Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Draws with the app's own screen.c what the board shows once it has started: the static screen and the
// lines below the bars as main.c writes them, with sample values for the sensors (marked as such in the
// report). argv[1]: the main picture, argv[2]: the calibration picture (resistive panels only).
#include <stdio.h>
#include "screen.h"

int preview_save(const char* path);

int main(int argc, char** argv) {
    if (argc < 2) return 2;
    char reason[64];
    snprintf(reason, sizeof reason, "board check passed: %s", DEV_ID);
    screen_draw_static(reason);
    char b[96];
    int n = snprintf(b, sizeof b, "BL %s", DEV_BL_GPIO_PWM ? "ramp" : "on/off");
#if APP_FEAT_LED
    n += snprintf(b + n, sizeof b - n, "  LED cycle");
#endif
#if APP_FEAT_SOUND
    n += snprintf(b + n, sizeof b - n, "  sound %s", DEV_SOUND_DEFAULT_ON ? "on" : "off");
#endif
    (void)n;
    screen_line(APP_ROW_OUT, b, C_FG);
    screen_line(APP_ROW_TOUCH, "touch: put a finger on the bars", C_FG);
#if APP_FEAT_IMU
    screen_line(APP_ROW_IMU, "IMU +0.03 -0.45 -0.94 g", C_FG);              // sample value
#endif
#if APP_FEAT_RTC
    screen_line(APP_ROW_RTC, "RTC 2026-12-26 03:40:00 +01:00", C_FG);       // sample value
#endif
    if (preview_save(argv[1])) return 1;
#if DEV_TOUCH_CALIBRATE
    if (argc > 2) {
        // as main.c's calibrate() shows the first corner (its positions are not yet part of the design)
        disp_fill(0, 0, W, H, C_BG);
        disp_text(8, H / 2 - 8 * S, "tap the corner", C_FG, C_BG, S);
        disp_text(8, H / 2 + 12 * S, "(stylus, right into it)", C_DIM, C_BG, S);
        screen_corner_mark(0, 0, C_DOT);
        disp_text(8, H / 2 + 60 * S, "top left", C_FG, C_BG, S);
        if (preview_save(argv[2])) return 1;
    }
#endif
    return 0;
}
