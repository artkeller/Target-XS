// Target-XS - Smoketest app: shows that a board is what its board file says, and that each part moves
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One program for every board, and the example of how an app uses Target-XS. It knows no pin, no chip and no size:
//   - what it needs and can use is in requires.yaml. Display, backlight and touch are required; sound, LED, motion
//     sensor, RTC and battery voltage are built in only where the board has them (#if APP_FEAT_...);
//   - its layout is not decided here: tools/resolve.py maps the design in requires.yaml to the board and writes it
//     into devapp.h; screen.c draws from it;
//   - tgxs_start() checks the board, starts every part and returns only when the app may go on; tgxs_care() reports.
// What it shows: colour bars with names, board name, version and test status, a marker in each corner; a dot that
// follows the finger, with its coordinates; a backlight ramp at start, the RGB LED cycling, a beep at start and on
// each touch; one line each for the motion sensor and the RTC. The RTC line is local time; the app says itself when
// its clock must be set, whether the RTC battery holds, and how the lithium battery is doing.
#include <stdio.h>
#include "screen.h"
#include "tgxs.h"

// the colour bars with a dot on them that follows the finger
static void dot(int x, int y) {
    static int dx = -1, dy;
    const int size = 12 * S;
    int cx = x - size / 2, cy = y - size / 2;
    if (cy < BAR_Y0) cy = BAR_Y0;
    if (cy + size > BAR_Y1) cy = BAR_Y1 - size;
    if (cx < 0) cx = 0;
    if (cx + size > W) cx = W - size;
    if (cx == dx && cy == dy) return;
    if (dx >= 0) screen_bars_repaint(dx, dy, size, size);
    disp_fill(cx, cy, size, size, C_DOT);
    dx = cx;
    dy = cy;
}

#if APP_FEAT_IMU
static void imu_line(void) {
    char b[48];
    float x, y, z;
    if (imu_read(&x, &y, &z)) snprintf(b, sizeof b, "IMU %+.2f %+.2f %+.2f g", x, y, z);
    else snprintf(b, sizeof b, "IMU: no answer");
    screen_line(APP_ROW_IMU, b, C_FG);
    static int n;
    if (n++ % 10 == 0) printf("%s\n", b);      // every 5 s on the console as well
}
#endif

#if APP_FEAT_RTC
// One line in turns of eight seconds: the time, read from the RTC and orange when it cannot be relied on; two seconds
// whether the RTC battery holds, as soon as that is known; two seconds the lithium battery, where something measures it.
static void rtc_line(void) {
    char b[64], t[48];
    int turn = (int)(tgxs_ms() / 1000 % 8);
    bool answered, good = tk_rtc_text(t, sizeof t, &answered);
    if (turn >= 6 && bat_text(b, sizeof b)) screen_line(APP_ROW_RTC, b, C_FG);
    else if (turn >= 4 && turn < 6 && answered && tk_battery() != CELL_UNKNOWN)
        screen_line(APP_ROW_RTC, tk_battery_text(), tk_battery() == CELL_OK ? C_OK : C_DOT);
    else {
        snprintf(b, sizeof b, "RTC%s %s", answered ? "" : ":", answered ? t : "no answer");
        screen_line(APP_ROW_RTC, b, good ? C_FG : C_DOT);
    }
}
#endif

void app_main(void) {
    const char* check = tgxs_start();           // does not return on a board this image is not for
    screen_draw_static(check);

    // backlight ramp, or blinking where it cannot be dimmed
    if (bl_dimmable())
        for (int p = 0; p <= 100; p += 2) { bl_set(p); tgxs_wait(30); }
    else
        for (int i = 0; i < 3; i++) { bl_set(100); tgxs_wait(300); bl_set(0); tgxs_wait(200); }
    bl_set(100);

    char b[96];
    int n = snprintf(b, sizeof b, "BL %s", bl_dimmable() ? "ramp" : "on/off");
#if APP_FEAT_LED
    n += snprintf(b + n, sizeof b - n, "  LED cycle");
#endif
#if APP_FEAT_SOUND
    bool beep = snd_default_on();
    if (beep) snd_beep(80);
    n += snprintf(b + n, sizeof b - n, "  sound %s", beep ? "on" : "off");
#endif
    (void)n;
    screen_line(APP_ROW_OUT, b, C_FG);
    bool touch = tgxs_part("touch")[0] == 'o';  // "ok" or "no answer"
    screen_line(APP_ROW_TOUCH, touch ? "touch: put a finger on the bars" : "touch: no answer", C_FG);

    bool was_down = false;
    int64_t next = 0;
    for (;;) {
        int x, y;
        bool down = touch && touch_read(&x, &y);
        if (down) {
            dot(x, y);
            snprintf(b, sizeof b, "touch x %d y %d", x, y);
            screen_line(APP_ROW_TOUCH, b, C_FG);
            if (!was_down) printf("%s\n", b);
#if APP_FEAT_SOUND
            if (beep && !was_down) snd_beep(25);
#endif
        }
        was_down = down;
        if (tgxs_ms() >= next) {                // twice a second
            next = tgxs_ms() + 500;
#if APP_FEAT_LED
            static int led;
            led = (led + 1) % 4;
            led_set(led == 1, led == 2, led == 3);
#endif
#if APP_FEAT_IMU
            imu_line();
#endif
#if APP_FEAT_RTC
            rtc_line();
#endif
        }
        tgxs_care();
        tgxs_wait(15);
    }
}
