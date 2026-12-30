// Target-XS - test app for idle: says each tap that reaches it, each second it runs, and what its wishes do
// Version: P1V1R1 | Magic: IDLE_APP-P1V1R1-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "tgxs_lvgl.h"

static void tapped(lv_event_t* e) {
    (void)e;
    printf("tapped at %d\n", (int)tgxs_ms());
}

static void create(void) {
    lv_obj_t* b = lv_button_create(lv_screen_active());
    tgxs_place(b, APP_R_BUTTON);
    lv_obj_add_event_cb(b, tapped, LV_EVENT_CLICKED, NULL);
    lv_obj_t* l = lv_label_create(b);
    lv_obj_set_style_text_font(l, APP_F_BUTTON, 0);
    lv_label_set_text(l, "Tap me");
    lv_obj_center(l);
    tgxs_label(lv_screen_active(), APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
#ifdef IDLE_STAY
    tgxs_stay_awake(true);
#endif
#ifdef IDLE_AT
    tgxs_wake_at(IDLE_AT);
#endif
}

static void tick(void) {
    printf("tick %d\n", (int)(tgxs_ms() / 1000));
#ifdef IDLE_STAY
    if (tgxs_ms() > IDLE_STAY) tgxs_stay_awake(false);
#endif
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 1000);
}
