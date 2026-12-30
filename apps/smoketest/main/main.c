// Target-XS - Smoketest app: shows that a board is what its board file says, and that each part moves
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One program for every board, and the example of how an app uses Target-XS. It knows no pin, no chip and no size:
//   - what it needs and can use is in requires.yaml. Display, backlight and touch are required; sound, LED, motion
//     sensor, RTC and battery voltage are built in only where the board has them. The code does not ask for that: what a
//     board lacks does nothing. Where a line shall read differently then, a plain if (APP_FEAT_...) says so;
//   - its layout is not decided here: tools/resolve.py maps the designs in requires.yaml to the board and writes them
//     into devapp.h; the pages draw from it;
//   - tgxs_start() checks the board, starts every part and returns only when the app may go on; tgxs_lvgl_run() runs it.
// Two pages show the same: page 1 is drawn directly in blocks (page_direct.c), page 2 with LVGL (page_smooth.c). A tap on
// the top changes the page. Colour bars with names, board name, version and test status, a marker in each corner; a dot
// that follows the finger, with its coordinates; a backlight ramp at start, the RGB LED cycling, a beep on each touch; one
// line each for the motion sensor and the RTC. The RTC line is local time; the app says itself when its clock must be
// set, whether the RTC battery holds, and how the lithium battery is doing.
#include <stdio.h>
#include "pages.h"

static const char* s_check;                 // the text of the board check
static const page_t* s_page = &DIRECT;
static lv_obj_t *s_direct, *s_smooth;       // the screens of the two pages
static bool s_fresh = true;                 // the page has just been put on the screen
static char s_touch[40];

static void say_touch(void) {
    const char* other = s_page == &DIRECT ? "2" : "1";
    if (tgxs_part("touch")[0] == 'o') snprintf(s_touch, sizeof s_touch, "touch the bars - top: page %s", other);       // "ok"
    else snprintf(s_touch, sizeof s_touch, "touch: no answer");
}

static void line_out(void) {
    char b[48];
    int n = snprintf(b, sizeof b, "BL %s", bl_dimmable() ? "ramp" : "on/off");
    if (APP_FEAT_LED) n += snprintf(b + n, sizeof b - n, "  LED cycle");
    if (APP_FEAT_SOUND) n += snprintf(b + n, sizeof b - n, "  sound %s", snd_default_on() ? "on" : "off");
    (void)n;
    s_page->line(LINE_OUT, b, NORMAL);
}

static void line_imu(void) {
    char b[48];
    float x, y, z;
    static int n;
    if (imu_read(&x, &y, &z)) snprintf(b, sizeof b, "IMU %+.2f %+.2f %+.2f g", x, y, z);
    else snprintf(b, sizeof b, "IMU: no answer");
    s_page->line(LINE_IMU, b, NORMAL);
    if (n++ % 10 == 0) printf("%s\n", b);       // every 5 s on the console as well
}

// One line in turns of eight seconds: the time, read from the RTC and orange when it cannot be relied on; two seconds
// whether the RTC battery holds, as soon as that is known; two seconds the lithium battery, where something measures it.
static void line_rtc(void) {
    char b[64], t[48];
    int turn = (int)(tgxs_ms() / 1000 % 8);
    bool answered, good = tk_rtc_text(t, sizeof t, &answered);
    if (turn >= 6 && bat_text(b, sizeof b)) s_page->line(LINE_RTC, b, NORMAL);
    else if (turn >= 4 && turn < 6 && answered && tk_battery() != CELL_UNKNOWN)
        s_page->line(LINE_RTC, tk_battery_text(), tk_battery() == CELL_OK ? GOOD : BAD);
    else {
        snprintf(b, sizeof b, "RTC%s %s", answered ? "" : ":", answered ? t : "no answer");
        s_page->line(LINE_RTC, b, good ? NORMAL : BAD);
    }
}

static void lines(void) {
    line_out();
    s_page->line(LINE_TOUCH, s_touch, NORMAL);
    if (APP_FEAT_IMU) line_imu();
    if (APP_FEAT_RTC) line_rtc();
}

// LVGL has finished a picture. The direct page draws over the empty one LVGL has just put there; from then on nothing on
// that screen changes for LVGL, so it stays out of the way.
static void drawn(lv_event_t* e) {
    if (!s_fresh) return;
    s_fresh = false;
    s_page->draw(s_check);
    lines();
}

static void change_page(void) {
    s_page = s_page == &DIRECT ? &SMOOTH : &DIRECT;
    s_fresh = true;
    say_touch();
    lv_screen_load(s_page == &DIRECT ? s_direct : s_smooth);
}

// where the bars of the page on the screen begin; what is above them is the top. Each page has a place of its own for them.
static int bars_y(void) { return s_page == &DIRECT ? APP_FLEX_Y0 : APP_R_BARS.y; }

// a finger on either screen: on the top it changes the page when it is lifted, elsewhere the dot follows it
static void finger(lv_event_t* e) {
    static bool top;
    lv_point_t p;
    lv_indev_get_point(lv_indev_active(), &p);
    if (lv_event_get_code(e) == LV_EVENT_PRESSED) {
        top = p.y < bars_y();
        printf("touch x %d y %d\n", (int)p.x, (int)p.y);
        if (snd_default_on()) snd_beep(25);
    }
    if (lv_event_get_code(e) == LV_EVENT_RELEASED) {
        if (top && p.y < bars_y()) change_page();
    } else if (!top) {
        s_page->dot(p.x, p.y);
        snprintf(s_touch, sizeof s_touch, "touch x %d y %d", (int)p.x, (int)p.y);
        s_page->line(LINE_TOUCH, s_touch, NORMAL);
    }
}

// the backlight at start: a ramp, or three times on and off where it cannot be dimmed
static void light(lv_timer_t* t) {
    static int n;
    n++;
    if (bl_dimmable()) bl_set(n * 2);
    else bl_set(n / 10 % 2 ? 100 : 0);
    if (n >= 50) {
        bl_set(100);
        lv_timer_delete(t);
    }
}

static void create(void) {
    s_direct = direct_screen();
    s_smooth = smooth_screen();
    lv_obj_t* both[] = {s_direct, s_smooth};
    for (int i = 0; i < 2; i++) {
        lv_obj_add_event_cb(both[i], finger, LV_EVENT_PRESSED, NULL);
        lv_obj_add_event_cb(both[i], finger, LV_EVENT_PRESSING, NULL);
        lv_obj_add_event_cb(both[i], finger, LV_EVENT_RELEASED, NULL);
    }
    lv_display_add_event_cb(lv_display_get_default(), drawn, LV_EVENT_REFR_READY, NULL);
    lv_screen_load(s_direct);
    say_touch();
    bl_set(0);
    lv_timer_create(light, 30, NULL);
}

static void tick(void) {
    if (!s_fresh) lines();
    static const uint8_t LED[4][3] = {{0, 0, 0}, {255, 0, 0}, {0, 255, 0}, {0, 0, 255}};      // how bright 255 is: led: in requires.yaml
    static int led;
    led = (led + 1) % 4;
    led_rgb(LED[led][0], LED[led][1], LED[led][2]);
}

void app_main(void) {
    s_check = tgxs_start();                 // does not return on a board this image is not for
    tgxs_lvgl_run(create, tick, 500);
}
