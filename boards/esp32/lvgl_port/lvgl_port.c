// Target-XS - LVGL on a board: display, touch and the loop
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "hal.h"

#define LINES 40                // the drawing buffer, in lines of the panel: internal memory, two bytes a pixel
#define HOLD_MS 80              // a panel does not have a fresh reading each time it is asked: a gap this short is no release

static void flush(lv_display_t* d, const lv_area_t* a, uint8_t* px) {
    disp_blit(a->x1, a->y1, lv_area_get_width(a), lv_area_get_height(a), (const uint16_t*)px);
    lv_display_flush_ready(d);
}

static bool (*s_swallow)(void);
void tgxs_touch_filter(bool (*swallow)(void)) { s_swallow = swallow; }

static void read(lv_indev_t* dev, lv_indev_data_t* data) {
    static int x, y;
    static int64_t seen = -HOLD_MS;
    static bool was, gone;                      // a finger is down; this touch is swallowed
    if (touch_read(&x, &y)) seen = tgxs_ms();
    bool down = tgxs_ms() - seen < HOLD_MS;
    if (down && !was) gone = tgxs_idle_finger(true) || (s_swallow && s_swallow());
    else if (down) tgxs_idle_finger(false);
    was = down;
    data->point.x = x;
    data->point.y = y;
    data->state = down && !gone ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

static uint32_t ticks(void) { return (uint32_t)tgxs_ms(); }

void tgxs_lvgl_run(void (*create)(void), void (*tick)(void), int tick_ms) {
    lv_init();
    lv_tick_set_cb(ticks);
    lv_display_t* d = lv_display_create(DEV_DISP_W, DEV_DISP_H);
    size_t n = DEV_DISP_W * LINES * sizeof(uint16_t);
    void* buf = heap_caps_aligned_alloc(LV_DRAW_BUF_ALIGN, n, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    while (!d || !buf) {
        ESP_LOGE("lvgl", "not enough memory for LVGL's display (%u bytes)", (unsigned)n);
        tgxs_wait(5000);
    }
    lv_display_set_color_format(d, LV_COLOR_FORMAT_RGB565);
    lv_display_set_buffers(d, buf, NULL, n, LV_DISPLAY_RENDER_MODE_PARTIAL);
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
    int64_t next = tgxs_ms() + tick_ms;
    for (;;) {
        if (tgxs_ms() >= next) {
            next = tgxs_ms() + tick_ms;
            if (tick) tick();
        }
        uint32_t w = lv_timer_handler();
        tgxs_care();
        tgxs_idle();
        tgxs_wait(w < 5 ? 5 : w > 20 ? 20 : (int)w);
    }
}
