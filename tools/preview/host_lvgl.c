// Target-XS - PC preview of an app with ui: lvgl: the interface of tgxs.h and tgxs_lvgl.h on a PC
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The app's own sources run unchanged, app_main() included. Time is simulated: it goes on only while the app's loop
// waits, so the same call gives the same picture. The board has the time 2026-12-26 15:45:07 UTC in Europe/Berlin, the
// parts answer, the sensors give fixed values, settings live as long as the program.
//   argv: events in the order of their time - shot:<ms>:<file>   tap:<ms>:<x %>:<y %>   notime:0 (no clock set)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "localtime.h"
#include "tgxs_lvgl.h"
#include "tz.h"

#ifndef DEV_BL_GPIO_PWM
#define DEV_BL_GPIO_PWM 0
#endif

static uint16_t s_fb[DEV_DISP_W * DEV_DISP_H];
static int64_t s_ms;
static bool s_notime;
static int s_argc, s_bl = -1;
static char** s_argv;

int64_t tgxs_ms(void) { return s_ms; }
void tgxs_wait(int ms) { s_ms += ms; }
const char* tgxs_start(void) { return "board check passed: " DEV_ID " (PC preview)"; }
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

void bl_set(int percent) { s_bl = percent; }
bool bl_dimmable(void) { return DEV_BL_GPIO_PWM; }
#if APP_FEAT_SOUND
void snd_beep(int ms) { s_ms += ms; }
bool snd_default_on(void) { return DEV_SOUND_DEFAULT_ON; }
#endif
#if APP_FEAT_LED
void led_set(int r, int g, int b) { (void)r; (void)g; (void)b; }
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

int64_t tk_now(void) { return s_notime ? 0 : 1798299907 + s_ms / 1000; }
const char* tk_zone(void) { return s_notime ? "" : "Europe/Berlin"; }
bool tk_local(tk_time_t* t) { return tk_zone_time("Europe/Berlin", t); }
cell_state_t tk_battery(void) { return CELL_UNKNOWN; }
const char* tk_battery_text(void) { return "RTC battery not judged yet"; }
bool tk_local_text(char* out, int n) {
    tk_time_t t;
    if (!tk_local(&t)) { snprintf(out, n, "--:--:-- factory settime"); return false; }
    snprintf(out, n, "%04d-%02d-%02d %02d:%02d:%02d %+03d:%02d", t.year, t.month, t.day, t.hour, t.minute, t.second, t.offset_min / 60, abs(t.offset_min) % 60);
    return true;
}
bool tk_rtc_text(char* out, int n, bool* answered) { *answered = APP_FEAT_RTC; return tk_local_text(out, n); }

// ---- LVGL into a picture ---------------------------------------------------------------------------------
static int s_px, s_py;
static int64_t s_up = -1;

static void flush(lv_display_t* d, const lv_area_t* a, uint8_t* px) {
    const uint16_t* p = (const uint16_t*)px;
    for (int y = a->y1; y <= a->y2; y++, p += lv_area_get_width(a))
        memcpy(s_fb + (size_t)y * DEV_DISP_W + a->x1, p, (size_t)lv_area_get_width(a) * 2);
    lv_display_flush_ready(d);
}
static void read(lv_indev_t* dev, lv_indev_data_t* data) {
    data->point.x = s_px;
    data->point.y = s_py;
    data->state = s_ms < s_up ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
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

static void event(char* e, lv_display_t* d) {
    if (strncmp(e, "shot:", 5) == 0) {
        const char* path = strchr(e + 5, ':') + 1;
        lv_refr_now(d);
        FILE* f = fopen(path, "wb");
        if (!f || fwrite(s_fb, sizeof s_fb, 1, f) != 1) exit(3);
        fclose(f);
        const char* name = strrchr(path, '/');
        inspect(lv_screen_active(), name ? name + 1 : path);
        if (s_bl <= 0) printf("finding %s: the backlight is off\n", name ? name + 1 : path);
    } else {
        int ms, x, y;
        if (sscanf(e, "tap:%d:%d:%d", &ms, &x, &y) == 3) { s_px = x * (DEV_DISP_W - 1) / 100; s_py = y * (DEV_DISP_H - 1) / 100; s_up = s_ms + 100; }
    }
}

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
    create();
    tick();
    lv_refr_now(d);
    bl_set(100);
    int64_t next = s_ms + tick_ms;
    int e = 1;
    for (;;) {
        while (e < s_argc && s_ms >= atoi(strchr(s_argv[e], ':') + 1)) event(s_argv[e++], d);
        if (e >= s_argc) exit(0);
        if (s_ms >= next) { next = s_ms + tick_ms; tick(); }
        lv_timer_handler();
        s_ms += 5;
    }
}

void app_main(void);
int main(int argc, char** argv) {
    s_argc = argc;
    s_argv = argv;
    for (int i = 1; i < argc; i++) if (strncmp(argv[i], "notime", 6) == 0) s_notime = true;
    app_main();
    fprintf(stderr, "preview: app_main() returned - it has to end in tgxs_lvgl_run()\n");
    return 5;
}
