// Target-XS - test app: hexadecimal keys, and a page of running text in several sizes
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include "tgxs_lvgl.h"

static const char* const KEYS[] = {"C", "D", "E", "F", "8", "9", "A", "B", "4", "5", "6", "7", "0", "1", "2", "3", "CLR"};
static const char ABOUT[] =
    "This page shows running text. Drag it up and down with one finger.\n\n"
    "The keys below change the size of the letters. The smallest size is still easy enough to read, so no second finger is "
    "needed to enlarge anything: a panel that feels one finger only can do all of it.\n\n"
    "After a change of the size the line that was at the top is still at the top. The text breaks anew at the edge, and there is "
    "nothing to push from left to right.\n\n"
    "The other page is a field of keys. All of them have the same size, and the last row has one key that covers all columns.";

static lv_obj_t *s_main, *s_help, *s_value, *s_flow;
static uint32_t s_hex;

static lv_obj_t* key(lv_obj_t* parent, tgxs_rect_t at, const lv_font_t* font, const char* text, lv_event_cb_t cb, intptr_t arg) {
    lv_obj_t* b = lv_button_create(parent);
    tgxs_place(b, at);
    lv_obj_set_style_pad_all(b, 0, 0);
    lv_obj_set_style_shadow_width(b, 0, 0);
    lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, (void*)arg);
    lv_obj_t* l = lv_label_create(b);
    lv_obj_set_style_text_font(l, font, 0);
    lv_label_set_text_static(l, text);
    lv_obj_center(l);
    return b;
}

static void pressed(lv_event_t* e) {
    intptr_t k = (intptr_t)lv_event_get_user_data(e);
    s_hex = k == 16 ? 0 : s_hex << 4 | (uint32_t)(k < 4 ? 12 + k : k < 8 ? 4 + k : k < 12 ? k - 4 : k - 12);
    lv_label_set_text_fmt(s_value, "%08X", (unsigned)s_hex);
}

static void show(lv_event_t* e) { lv_screen_load(lv_event_get_user_data(e)); }
static void zoom(lv_event_t* e) { tgxs_flow_zoom(s_flow, (int)(intptr_t)lv_event_get_user_data(e)); }

static void create(void) {
    s_main = lv_screen_active();
    s_help = lv_obj_create(NULL);
    lv_obj_remove_flag(s_main, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_remove_flag(s_help, LV_OBJ_FLAG_SCROLLABLE);
    s_value = tgxs_label(s_main, APP_R_VALUE, APP_F_VALUE, LV_TEXT_ALIGN_RIGHT, "00000000");
    for (int i = 0; i < 17; i++) key(s_main, tgxs_key(APP_K_PAD, i % 4, i / 4, i == 16 ? 4 : 1, 1), APP_F_PAD, KEYS[i], pressed, i);
    key(s_main, APP_R_HELP, APP_F_HELP, "How it works", show, (intptr_t)s_help);
    tgxs_label(s_main, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
    s_flow = tgxs_flow(s_help, APP_Z_ABOUT, ABOUT);
    key(s_help, tgxs_key(APP_K_ZOOM, 0, 0, 1, 1), APP_F_ZOOM, "A-", zoom, -1);
    key(s_help, tgxs_key(APP_K_ZOOM, 1, 0, 1, 1), APP_F_ZOOM, "A+", zoom, 1);
    key(s_help, tgxs_key(APP_K_ZOOM, 2, 0, 1, 1), APP_F_ZOOM, "back", show, (intptr_t)s_main);
}

static void tick(void) {
    static int n;
    if (n++ % 20 == 0) printf("keys: %08X\n", (unsigned)s_hex);
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 100);
}
