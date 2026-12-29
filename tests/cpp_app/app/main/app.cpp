// Target-XS - C++ test app: a worker counts every millisecond on the other core; the screen shows it
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <cstdio>
#include "counter.h"
#include "tgxs_lvgl.h"
#include "tgxs_worker.h"

LV_IMAGE_DECLARE(picture);

TGXS_RING(s_in, uint8_t, 8);            // screen -> worker: a number to add
TGXS_RING(s_out, uint32_t, 4);          // worker -> screen: the count

static lv_obj_t *s_count, *s_note, *s_send;
static uint32_t s_value;
static int s_sent;

static void work() {
    static Counter counter;
    int64_t next = tgxs_ms();
    for (uint32_t n = 0;; n++) {
        uint8_t add;
        while (tgxs_get(&s_in, &add)) counter.add(add);
        counter.add(1);
        uint32_t v = counter.value();
        if (n % 50 == 0) tgxs_put(&s_out, &v);
        next++;
        int64_t left = next - tgxs_ms();
        if (left > 0) tgxs_wait((int)left);
        else if (n % 100 == 0) tgxs_wait(1);
    }
}

static void send(lv_event_t*) {
    uint8_t n = 100;
    if (tgxs_put(&s_in, &n)) lv_label_set_text_fmt(s_send, "sent %d", ++s_sent);
#if APP_FEAT_SOUND
    static const snd_step_t hello[] = {{40, 30, 0}, {120, 0, 4}};
    snd_pattern(hello, 2, true);
#endif
}

static bool swallow() { return s_value < 200; }       // the first moment after the start takes no touch

static void create() {
    lv_obj_t* s = lv_screen_active();
    s_count = tgxs_label(s, APP_R_COUNT, APP_F_COUNT, LV_TEXT_ALIGN_CENTER, "");
    s_note = tgxs_label(s, APP_R_NOTE, APP_F_NOTE, LV_TEXT_ALIGN_CENTER, "");
    lv_obj_t* qr = lv_qrcode_create(s);
    const tgxs_rect_t r = APP_R_QR;
    lv_qrcode_set_size(qr, LV_MIN(r.w, r.h));
    lv_qrcode_update(qr, "Target-XS", 9);
    lv_obj_set_pos(qr, r.x, r.y);
    lv_obj_t* p = lv_image_create(s);
    lv_image_set_src(p, &picture);
    tgxs_place(p, APP_R_PICTURE);
    lv_image_set_inner_align(p, LV_IMAGE_ALIGN_CONTAIN);
    lv_obj_t* b = lv_button_create(s);
    tgxs_place(b, APP_R_SEND);
    lv_obj_add_event_cb(b, send, LV_EVENT_CLICKED, nullptr);
    s_send = lv_label_create(b);
    lv_obj_set_style_text_font(s_send, APP_F_SEND, 0);
    lv_label_set_text(s_send, "sent 0");
    lv_obj_center(s_send);
    tgxs_label(s, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
    tgxs_touch_filter(swallow);
    if (!tgxs_worker(work, 3072)) printf("no worker\n");
    if (tgxs_worker(work, 3072)) printf("two workers\n");
}

static void tick() {
    static int64_t start = tgxs_ms();
    while (tgxs_get(&s_out, &s_value)) {}
    lv_label_set_text_fmt(s_count, "%u", (unsigned)s_value);
    int behind = (int)(tgxs_ms() - start) - (int)(s_value - s_sent * 100);
    lv_label_set_text_fmt(s_note, "worker %d ms behind", behind);
    static int n;
    if (n++ % 20 == 0) printf("count %u, behind %d ms; partition %u KB\n", (unsigned)s_value, behind, (unsigned)(tgxs_mem().app_size / 1024));
#if APP_FEAT_MULTITOUCH
    touch_point_t t[5];
    if (touch_points(t, 5) > 1) printf("two fingers\n");
#endif
}

extern "C" void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 100);
}
