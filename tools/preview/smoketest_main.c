// Target-XS - PC preview of the Smoketest: its screen after the start, from the board's resolved layout
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Draws with the app's own screen.c what the board shows once it has started: the static screen and the
// lines below the bars as main.c writes them, with sample values for the sensors (marked as such in the
// report). argv[1]: the main picture, argv[2]: the calibration picture (resistive panels only).
#include <stdio.h>
#include "hal.h"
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
        // the first corner, as touch_cal.c shows it
        cal_screen();
        cal_corner(0, 0, CAL_MARK);
        cal_words(1, "top left");
        if (preview_save(argv[2])) return 1;
    }
#endif
    return 0;
}
