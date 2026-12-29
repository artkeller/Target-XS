// Target-XS - test app with ui: lvgl: a value that changes, a button that counts, both kept over a restart
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "tgxs_lvgl.h"

static lv_obj_t *s_value, *s_note, *s_taps;
static int s_count;

static void tapped(lv_event_t* e) {
    s_count++;
    lv_label_set_text_fmt(s_taps, "taps: %d", s_count);
    tgxs_save("taps", &s_count, sizeof s_count);
#if APP_FEAT_SOUND
    if (snd_default_on()) snd_beep(25);
#endif
}

static void create(void) {
    lv_obj_t* s = lv_screen_active();
    tgxs_load("taps", &s_count, sizeof s_count);
    lv_obj_set_style_text_color(tgxs_label(s, APP_R_TITLE, APP_F_TITLE, LV_TEXT_ALIGN_CENTER, DEV_ID), lv_palette_main(LV_PALETTE_GREY), 0);
    s_value = tgxs_label(s, APP_R_VALUE, APP_F_VALUE, LV_TEXT_ALIGN_CENTER, "");
    s_note = tgxs_label(s, APP_R_NOTE, APP_F_NOTE, LV_TEXT_ALIGN_CENTER, "");
    lv_obj_t* b = lv_button_create(s);
    tgxs_place(b, APP_R_BUTTON);
    lv_obj_add_event_cb(b, tapped, LV_EVENT_CLICKED, NULL);
    s_taps = lv_label_create(b);
    lv_obj_set_style_text_font(s_taps, APP_F_BUTTON, 0);
    lv_label_set_text_fmt(s_taps, "taps: %d", s_count);
    lv_obj_center(s_taps);
    tgxs_label(s, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
}

static void tick(void) {
    char b[48];
    int s = (int)(tgxs_ms() / 1000);
    lv_label_set_text_fmt(s_value, "%02d:%02d:%02d", s / 3600 % 100, s / 60 % 60, s % 60);
    if (!bat_text(b, sizeof b)) snprintf(b, sizeof b, "running since the start");
    lv_label_set_text(s_note, b);
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 200);
}
