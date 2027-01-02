// Target-XS - PC preview: the interface of tgxs.h, tgxs_worker.h and tgxs_lvgl.h on a PC
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The app's own sources run unchanged, app_main() included. Time is simulated: it goes on only while the app's loop
// waits, so the same call gives the same picture. The board has the time 2026-12-26 15:45:07 UTC in Europe/Berlin, the
// parts answer, the sensors give fixed values, settings live as long as the program. A worker runs in turns with the app,
// millisecond by millisecond, not beside it: the picture stays the same every time.
// In the browser (WebAssembly, tools/live.py) the same file runs live: time is real, the finger is the mouse, and the
// clock is the visitor's. Where the app waits it gives the browser its turn and goes on in the next frame (js_frame).
//   argv: events in the order of their time - shot:<ms>:<file>   tap:<ms>:<x %>:<y %>   light:<ms> (says the backlight)   notime:0 (no clock set)   cal:0:<file> (the calibration)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#if !defined _WIN32 && !defined __wasm__
#include <ucontext.h>
#endif
#include "hal.h"
#include "localtime.h"
#include "tgxs_worker.h"
#include "tz.h"
#if APP_UI_LVGL
#include "tgxs_lvgl.h"
#endif

static uint16_t s_fb[DEV_DISP_W * DEV_DISP_H];
static int64_t s_ms;
static bool s_notime;
static int s_bl;
#if !defined __wasm__
static int s_argc, s_next = 1;
static char** s_argv;
static void event(char* e);
#endif
bool bl_touched;

int64_t tgxs_ms(void) { return s_ms; }

// ---- time: goes on in steps of a millisecond while the app waits; events and the worker come in between ----
#if defined __wasm__
// The browser's side is tools/live/run.js. An import that is "suspending" there stops the C code in the middle of its loop
// and goes on at the same place later; app and worker are two such threads, each with a stack of its own.
#define JS(n) __attribute__((import_module("tgxs"), import_name(n)))
#define EXPORT(n) __attribute__((export_name(n), used))
JS("frame") double js_frame(double now);            // suspends until the next picture; the app may go on up to this time
JS("to_worker") void js_to_worker(void* stack);     // suspends the app until the worker waits
JS("to_app") void js_to_app(void);                  // suspends the worker until its time has come
JS("epoch") double js_epoch(void);                  // seconds since 1970 when the page started the app
JS("beep") void js_beep(int at, int ms);            // at: ms from now
static double s_until;
static char* s_stack;
static bool s_down;
static uint32_t s_rgba[DEV_DISP_W * DEV_DISP_H];
static int s_state[6] = {DEV_DISP_W, DEV_DISP_H, 0, 0, 1, 0};       // width, height, backlight, LED (1 << 24 when there is one, then r g b), drawn, sound
static char s_zone[48] = "UTC";
static void to_worker(void) { js_to_worker(s_stack); }
static void to_app(void) { js_to_app(); }
#define DRAWN() (s_state[4]++)
#elif defined _WIN32
// a fiber of Windows; only the three calls, because windows.h brings names an app may use itself
__declspec(dllimport) void* __stdcall ConvertThreadToFiber(void* arg);
__declspec(dllimport) void* __stdcall CreateFiber(size_t stack, void(__stdcall* fn)(void*), void* arg);
__declspec(dllimport) void __stdcall SwitchToFiber(void* fiber);
static void *s_app, *s_work;
static void to_worker(void) { SwitchToFiber(s_work); }
static void to_app(void) { SwitchToFiber(s_app); }
#else
static ucontext_t s_app, s_work;
static void to_worker(void) { swapcontext(&s_app, &s_work); }
static void to_app(void) { swapcontext(&s_work, &s_app); }
#endif
static int64_t s_wake = -1;                 // when the worker goes on; -1: there is none
static bool s_in_worker;
static void (*s_fn)(void);

#if !defined DRAWN
#define DRAWN() ((void)0)
#endif

static void step(void) {
    s_ms++;
    if (s_wake >= 0 && s_ms >= s_wake) {
        s_in_worker = true;
        to_worker();
        s_in_worker = false;
    }
#if defined __wasm__
    if (s_ms >= s_until) s_until = js_frame((double)s_ms);
#else
    while (s_next < s_argc && s_ms >= atoi(strchr(s_argv[s_next], ':') + 1)) event(s_argv[s_next++]);
    if (s_next >= s_argc) exit(0);
#endif
}
void tgxs_wait(int ms) {
    if (s_in_worker) {
        s_wake = s_ms + (ms < 1 ? 1 : ms);
        to_app();
    } else for (int i = 0; i < ms; i++) step();
}
#if defined __wasm__
EXPORT("tgxs_work")
#else
static
#endif
void work(void) {
    s_fn();
    s_wake = -1;
    to_app();
}
#if defined _WIN32
static void __stdcall work_fiber(void* arg) { (void)arg; work(); }
#endif
bool tgxs_worker(void (*fn)(void), int stack) {
    if (s_fn) return false;
    s_fn = fn;
    // a PC needs more than a board; the board's figure is on its console
#if defined __wasm__
    s_stack = (char*)aligned_alloc(16, 256 * 1024) + 256 * 1024;
#elif defined _WIN32
    s_app = ConvertThreadToFiber(NULL);
    s_work = CreateFiber(512 * 1024, work_fiber, NULL);
#else
    getcontext(&s_work);
    s_work.uc_stack.ss_size = 512 * 1024;
    s_work.uc_stack.ss_sp = malloc(s_work.uc_stack.ss_size);
    s_work.uc_link = &s_app;
    makecontext(&s_work, work, 0);
#endif
    s_wake = s_ms + 1;
    return true;
}
tgxs_mem_t tgxs_mem(void) {
    return (tgxs_mem_t){250 * 1024, 100 * 1024, DEV_PSRAM_MB ? 7000 * 1024 : 0, DEV_PSRAM_MB ? 7000 * 1024 : 0, DEV_APP_MB * 1024 * 1024, 1000 * 1024};
}
const char* tgxs_start(void) { return "board check passed: " DEV_ID ""; }
void tgxs_care(void) {}
const char* tgxs_part(const char* name) {
    static const struct { const char *name, *grade; } feats[] = APP_FEATS;
    for (int i = 0; i < APP_FEATS_N; i++)
        if (strcmp(feats[i].name, name) == 0) return s_notime && strcmp(name, "rtc") == 0 ? "ok, not set" : "ok";
    return "not built in";
}

static struct { char key[16]; void* p; size_t n; } s_kept[32];
bool tgxs_load(const char* key, void* value, size_t size) {
    for (int i = 0; i < 32; i++)
        if (s_kept[i].p && strcmp(s_kept[i].key, key) == 0 && s_kept[i].n == size) { memcpy(value, s_kept[i].p, size); return true; }
    return false;
}
bool tgxs_save(const char* key, const void* value, size_t size) {
    if (strlen(key) > 15 || size > 1900) { fprintf(stderr, "preview: tgxs_save(\"%s\", %u bytes): key or value too long\n", key, (unsigned)size); exit(4); }
    int k = -1;
    for (int i = 31; i >= 0; i--) if (!s_kept[i].p) k = i;
    for (int i = 0; i < 32; i++) if (s_kept[i].p && strcmp(s_kept[i].key, key) == 0) k = i;
    if (k < 0) return false;
    free(s_kept[k].p);
    strcpy(s_kept[k].key, key);
    s_kept[k].p = malloc(size);
    s_kept[k].n = size;
    memcpy(s_kept[k].p, value, size);
    return true;
}

void bl_set(int percent) {
    s_bl = percent;
    bl_touched = true;
#if defined __wasm__
    s_state[2] = percent;
#endif
}
int bl_get(void) { return s_bl; }
bool bl_dimmable(void) { return DEV_BL_GPIO_PWM; }
// asleep: the light is off and nothing is drawn; the rest is the board's (doze.c)
void doze_begin(void) { bl_set(0); }
bool doze(int ms, bool touch, bool boot) { (void)touch; (void)boot; tgxs_wait(ms); return false; }
bool doze_end(void) { return true; }
bool touch_down(void) { int x, y; return touch_read(&x, &y); }
bool boot_pressed(void) { return false; }
void tgxs_restart(void) { exit(6); }
#if APP_FEAT_SOUND
#if defined __wasm__
void snd_beep(int ms) { js_beep(0, ms); }
bool snd_pattern(const snd_step_t* steps, int n, bool urgent) {
    static int64_t busy;
    if (s_ms < busy && !urgent) return false;
    int at = 0;
    for (int i = 0; i < n; i++) { js_beep(at, steps[i].on_ms); at += steps[i].on_ms + steps[i].off_ms; }
    busy = s_ms + at;
    return true;
}
#else
void snd_beep(int ms) { (void)ms; }
bool snd_pattern(const snd_step_t* steps, int n, bool urgent) { (void)steps; (void)n; (void)urgent; return true; }
#endif
bool snd_default_on(void) { return DEV_SOUND_DEFAULT_ON; }
#endif
#if APP_FEAT_LED
#if defined __wasm__
static int lit(int v) { return (v < 0 ? 0 : v > 255 ? 255 : v) * APP_LED_MAX / 100; }       // as the eye sees it
void led_rgb(int r, int g, int b) { s_state[3] = 1 << 24 | lit(r) << 16 | lit(g) << 8 | lit(b); }
#else
void led_rgb(int r, int g, int b) { (void)r; (void)g; (void)b; }
#endif
#endif
#if APP_FEAT_IMU
bool imu_read(float* x, float* y, float* z) { *x = 0.03f; *y = -0.45f; *z = -0.94f; return true; }
#endif
bool bat_text(char* out, int n) {
#if APP_FEAT_BATTERY
    snprintf(out, n, "BAT 3.87 V discharging");
    return true;
#else
    (void)out; (void)n;
    return false;
#endif
}

#if defined __wasm__
int64_t tk_now(void) { return (int64_t)(js_epoch() + (double)s_ms / 1000); }
const char* tk_zone(void) { return s_zone; }
#else
int64_t tk_now(void) { return s_notime ? 0 : 1798299907 + s_ms / 1000; }
const char* tk_zone(void) { return s_notime ? "" : "Europe/Berlin"; }
#endif
bool tk_local(tk_time_t* t) { return tk_zone_time(tk_zone(), t); }
cell_state_t tk_battery(void) { return CELL_UNKNOWN; }
const char* tk_battery_text(void) { return "RTC battery not judged yet"; }
bool tk_local_text(char* out, int n) {
    tk_time_t t;
    if (!tk_local(&t)) { snprintf(out, n, "--:--:-- factory settime"); return false; }
    snprintf(out, n, "%04d-%02d-%02d %02d:%02d:%02d %+03d:%02d", t.year, t.month, t.day, t.hour, t.minute, t.second, t.offset_min / 60, abs(t.offset_min) % 60);
    return true;
}
bool tk_rtc_text(char* out, int n, bool* answered) { *answered = APP_FEAT_RTC; return tk_local_text(out, n); }

// ---- the screen and the finger ---------------------------------------------------------------------------
extern const uint8_t font8x16[95][16];

void disp_blit(int x, int y, int w, int h, const uint16_t* px) {
    for (int r = 0; r < h; r++) memcpy(s_fb + (size_t)(y + r) * DEV_DISP_W + x, px + (size_t)r * w, (size_t)w * 2);
    DRAWN();
}
void disp_fill(int x, int y, int w, int h, uint16_t c) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > DEV_DISP_W) w = DEV_DISP_W - x;
    if (y + h > DEV_DISP_H) h = DEV_DISP_H - y;
    for (int r = y; r < y + h; r++)
        for (int q = x; q < x + w; q++) s_fb[r * DEV_DISP_W + q] = c;
    DRAWN();
}
void disp_text(int x, int y, const char* s, uint16_t fg, uint16_t bg, int scale) {
    DRAWN();
    for (; *s; s++, x += 8 * scale) {
        unsigned char ch = (unsigned char)*s;
        const uint8_t* g = font8x16[(ch < 32 || ch > 126 ? '?' : ch) - 32];
        if (x < 0 || y < 0 || x + 8 * scale > DEV_DISP_W || y + 16 * scale > DEV_DISP_H) continue;     // as on the board: whole or not at all
        for (int r = 0; r < 16 * scale; r++)
            for (int c = 0; c < 8 * scale; c++) s_fb[(y + r) * DEV_DISP_W + x + c] = g[r / scale] & (0x80 >> (c / scale)) ? fg : bg;
    }
}

static int s_px, s_py;
static int64_t s_up = -1;
static struct { int x, y, dx, dy; int64_t at; } s_drag;         // a finger that moves, 400 ms long
#if defined __wasm__
EXPORT("tgxs_finger") void tgxs_finger(int x, int y, int down) {
    s_px = x < 0 ? 0 : x >= DEV_DISP_W ? DEV_DISP_W - 1 : x;
    s_py = y < 0 ? 0 : y >= DEV_DISP_H ? DEV_DISP_H - 1 : y;
    if (down && !s_down) s_up = s_ms + 60;          // a very short tap is seen as well
    s_down = down;
}
EXPORT("tgxs_state") int* tgxs_state(void) { return s_state; }
EXPORT("tgxs_zone") char* tgxs_zone(void) { return s_zone; }        // the page writes the visitor's time zone here before the start
EXPORT("tgxs_picture") uint32_t* tgxs_picture(void) {
    for (int i = 0; i < DEV_DISP_W * DEV_DISP_H; i++) {
        uint32_t v = s_fb[i], r = v >> 11, g = v >> 5 & 63, b = v & 31;
        s_rgba[i] = 0xFF000000u | (b << 3 | b >> 2) << 16 | (g << 2 | g >> 4) << 8 | (r << 3 | r >> 2);
    }
    return s_rgba;
}
#define FINGER() (s_down || s_ms < s_up)
#else
#define FINGER() (s_ms < s_up)
#endif
bool touch_read(int* x, int* y) {
    if (!FINGER()) return false;
    if (s_drag.at) {
        int64_t t = s_ms - s_drag.at;
        if (t > 400) t = 400;
        s_px = s_drag.x + (int)(s_drag.dx * t / 400);
        s_py = s_drag.y + (int)(s_drag.dy * t / 400);
    }
    *x = s_px;
    *y = s_py;
    return true;
}
#if APP_FEAT_MULTITOUCH
int touch_points(touch_point_t* out, int max) {
    if (!FINGER() || max < 1) return 0;
    out[0] = (touch_point_t){s_px, s_py};
    return 1;
}
#endif

#if !defined __wasm__
static void save(const char* path) {
    FILE* f = fopen(path, "wb");
    if (!f || fwrite(s_fb, sizeof s_fb, 1, f) != 1) exit(3);
    fclose(f);
}

#if APP_UI_LVGL
static void look(const char* shot);
#else
static void look(const char* shot) { (void)shot; }
#endif

static void event(char* e) {
    if (strncmp(e, "shot:", 5) == 0) {
        const char *path = strchr(e + 5, ':') + 1, *name = strrchr(path, '/');
        name = name ? name + 1 : path;
        look(name);
        save(path);
        if (s_bl <= 0) printf("finding %s: the backlight is off\n", name);
    } else if (strncmp(e, "light:", 6) == 0) {
        printf("light at %d: %d\n", atoi(e + 6), s_bl);
    } else {
        int ms;
        double px, py, qx, qy;
        if (sscanf(e, "drag:%d:%lf:%lf:%lf:%lf", &ms, &px, &py, &qx, &qy) == 5) {
            s_drag.x = (int)(px * (DEV_DISP_W - 1) / 100), s_drag.y = (int)(py * (DEV_DISP_H - 1) / 100);
            s_drag.dx = (int)(qx * (DEV_DISP_W - 1) / 100) - s_drag.x, s_drag.dy = (int)(qy * (DEV_DISP_H - 1) / 100) - s_drag.y;
            s_drag.at = s_ms;
            s_up = s_ms + 500;
        }
        if (sscanf(e, "tap:%d:%lf:%lf", &ms, &px, &py) == 3) { s_drag.at = 0; s_px = (int)(px * (DEV_DISP_W - 1) / 100 + 1e-6); s_py = (int)(py * (DEV_DISP_H - 1) / 100 + 1e-6); s_up = s_ms + 100; }
    }
}

#endif

// ---- LVGL into the same picture -------------------------------------------------------------------------------
#if APP_UI_LVGL
static void flush(lv_display_t* d, const lv_area_t* a, uint8_t* px) {
    disp_blit(a->x1, a->y1, lv_area_get_width(a), lv_area_get_height(a), (const uint16_t*)px);
    lv_display_flush_ready(d);
}
static bool (*s_swallow)(void);
void tgxs_touch_filter(bool (*swallow)(void)) { s_swallow = swallow; }
static void read(lv_indev_t* dev, lv_indev_data_t* data) {
    static int x, y;
    static bool was, gone;
    bool down = touch_read(&x, &y);
    if (down && !was) gone = tgxs_idle_finger(true) || (s_swallow && s_swallow());
    else if (down) tgxs_idle_finger(false);
    was = down;
    data->point.x = x;
    data->point.y = y;
    data->state = down && !gone ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}
static uint32_t ticks(void) { return (uint32_t)s_ms; }

// a visible label whose text is cut off is told: the eye may miss it
static void inspect(lv_obj_t* o, const char* shot) {
    if (lv_obj_has_flag(o, LV_OBJ_FLAG_HIDDEN)) return;
    if (lv_obj_check_type(o, &lv_label_class) && lv_obj_is_visible(o)) {
        lv_point_t need;
        const char* t = lv_label_get_text(o);
        lv_text_get_size(&need, t, lv_obj_get_style_text_font(o, 0), lv_obj_get_style_text_letter_space(o, 0), lv_obj_get_style_text_line_space(o, 0),
                         lv_obj_get_content_width(o), LV_TEXT_FLAG_NONE);
        size_t n = strlen(t);                   // in dots mode LVGL has already put the dots into the text
        bool dots = lv_label_get_long_mode(o) == LV_LABEL_LONG_MODE_DOTS && n >= 3 && strcmp(t + n - 3, "...") == 0;
        if (dots || need.x > lv_obj_get_content_width(o) + 1 || need.y > lv_obj_get_content_height(o) + 1)
            printf("finding %s: text cut off: \"%s\"\n", shot, t);
    }
    for (uint32_t i = 0; i < lv_obj_get_child_count(o); i++) inspect(lv_obj_get_child(o, (int32_t)i), shot);
}

#if !defined __wasm__
static void look(const char* shot) {
    lv_refr_now(NULL);
    inspect(lv_screen_active(), shot);
}
#endif

void tgxs_lvgl_run(void (*create)(void), void (*tick)(void), int tick_ms) {
    static uint8_t buf[DEV_DISP_W * 40 * 2] __attribute__((aligned(64)));
    lv_init();
    lv_tick_set_cb(ticks);
    lv_display_t* d = lv_display_create(DEV_DISP_W, DEV_DISP_H);
    lv_display_set_color_format(d, LV_COLOR_FORMAT_RGB565);
    lv_display_set_buffers(d, buf, NULL, sizeof buf, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(d, flush);
    lv_display_set_theme(d, lv_theme_default_init(d, lv_palette_main(LV_PALETTE_BLUE), lv_palette_main(LV_PALETTE_ORANGE), true, APP_F_BASE));
    lv_indev_t* in = lv_indev_create();
    lv_indev_set_type(in, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(in, read);
    if (tick_ms <= 0) tick_ms = 1000;
    tgxs_background(lv_screen_active());
    if (create) create();
    else tgxs_page(lv_screen_active());
    if (tick) tick();
    lv_refr_now(d);
    if (!bl_touched) bl_set(100);
    int64_t next = s_ms + tick_ms;
    for (;;) {
        if (s_ms >= next) { next = s_ms + tick_ms; if (tick) tick(); }
        lv_timer_handler();
        tgxs_idle();
#if defined __wasm__
        if (s_ms % 1000 < 5) inspect(lv_screen_active(), "now");
#endif
        tgxs_wait(5);
    }
}
#endif

void app_main(void);
int main(int argc, char** argv) {
#if !defined __wasm__
    s_argc = argc;
    s_argv = argv;
#endif
    for (int i = 1; i < argc; i++) if (strncmp(argv[i], "notime", 6) == 0) s_notime = true;
#if defined __wasm__
    setvbuf(stdout, NULL, _IOLBF, 0);
#if APP_FEAT_SOUND
    s_state[5] = 1;
#endif
#endif
#if DEV_TOUCH_CALIBRATE && !defined __wasm__
    // the first corner of the calibration, as touch_cal.c shows it
    if (argc > 1 && strncmp(argv[1], "cal:0:", 6) == 0) {
        cal_screen();
        cal_corner(0, 0, CAL_MARK);
        cal_words(1, "top left");
        save(argv[s_next++] + 6);
        memset(s_fb, 0, sizeof s_fb);
    }
#endif
    app_main();
    fprintf(stderr, "preview: app_main() returned - it has to end in a loop, with LVGL in tgxs_lvgl_run()\n");
    return 5;
}
