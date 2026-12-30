// Target-XS - running text that scrolls under one finger, in several sizes; the same source on the board and in the preview
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

typedef struct { tgxs_flow_t f; int step; } flow_t;

static void flow_gone(lv_event_t* e) { lv_free(lv_event_get_user_data(e)); }

lv_obj_t* tgxs_flow(lv_obj_t* parent, tgxs_flow_t f, const char* text) {
    lv_obj_t* box = lv_obj_create(parent);
    lv_obj_remove_style_all(box);
    tgxs_place(box, f.at);
    lv_obj_set_scroll_dir(box, LV_DIR_VER);
    flow_t* s = lv_malloc(sizeof *s);
    LV_ASSERT_MALLOC(s);
    s->f = f;
    s->step = f.start;
    lv_obj_set_user_data(box, s);
    lv_obj_add_event_cb(box, flow_gone, LV_EVENT_DELETE, s);
    lv_obj_t* l = lv_label_create(box);
    lv_obj_set_width(l, f.at.w - f.pad);
    lv_obj_set_style_text_font(l, f.font[f.start], 0);
    lv_label_set_text_static(l, text);
    return box;
}

bool tgxs_flow_zoom(lv_obj_t* box, int by) {
    flow_t* s = lv_obj_get_user_data(box);
    int step = s->step + by;
    if (step < 0 || step >= s->f.n) return false;
    lv_obj_t* l = lv_obj_get_child(box, 0);
    // the letter at the top left stays at the top
    lv_point_t at = {0, lv_obj_get_scroll_y(box)};
    uint32_t letter = lv_label_get_letter_on(l, &at, false);
    s->step = step;
    lv_obj_set_style_text_font(l, s->f.font[step], 0);
    lv_obj_update_layout(box);
    lv_point_t to;
    lv_label_get_letter_pos(l, letter, &to);
    int most = lv_obj_get_height(l) - s->f.at.h;
    lv_obj_scroll_to_y(box, at.y <= 0 || most < 0 ? 0 : to.y > most ? most : to.y, LV_ANIM_OFF);
    return true;
}
