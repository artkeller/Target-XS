// Target-XS - Smoketest, page 2: the same content with LVGL
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Places and fonts are the regions of requires.yaml: APP_R_... and APP_F_... Nothing here decides a layout. A region a board does
// not have (when: imu) is written like any other: it is empty there and stays hidden.
#include <string.h>
#include "pages.h"

static lv_obj_t *s_screen, *s_check, *s_line[LINES], *s_bars, *s_dot;

static lv_color_t rgb(uint16_t c) { return lv_color_make((c >> 11) << 3, (c >> 5 & 0x3F) << 2, (c & 0x1F) << 3); }

static lv_obj_t* box(lv_obj_t* parent, int x, int y, int w, int h, uint32_t color) {
    lv_obj_t* o = lv_obj_create(parent);
    lv_obj_remove_style_all(o);
    lv_obj_remove_flag(o, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_pos(o, x, y);
    lv_obj_set_size(o, w, h);
    lv_obj_set_style_bg_color(o, lv_color_hex(color), 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
    return o;
}

static lv_obj_t* text(tgxs_rect_t at, const lv_font_t* font, lv_text_align_t align, uint16_t color, const char* t) {
    lv_obj_t* l = tgxs_label(s_screen, at, font, align, t);
    lv_obj_set_style_text_color(l, rgb(color), 0);
    return l;
}

static void bars(void) {
    static const struct { uint32_t c; const char* name; } BAR[8] = {{0xFFFFFF, "W"}, {0xFFFF00, "Y"}, {0x00FFFF, "C"}, {0x00FF00, "G"},
                                                                    {0xFF00FF, "M"}, {0xFF0000, "R"}, {0x0000FF, "B"}, {0x000000, "K"}};
    const tgxs_rect_t r = APP_R_BARS;
    s_bars = box(s_screen, r.x, r.y, r.w, r.h, 0);
    for (int i = 0; i < 8; i++) {
        int a = i * r.w / 8;
        lv_obj_t* l = lv_label_create(box(s_bars, a, 0, (i + 1) * r.w / 8 - a, r.h, BAR[i].c));
        lv_obj_set_style_text_color(l, i < 4 ? lv_color_black() : lv_color_white(), 0);
        lv_label_set_text(l, BAR[i].name);
        lv_obj_align(l, LV_ALIGN_TOP_MID, 0, lv_font_get_line_height(APP_F_BASE) / 4);
    }
    int size = lv_font_get_line_height(APP_F_BASE);
    s_dot = box(s_bars, 0, 0, size, size, 0);
    lv_obj_set_style_bg_color(s_dot, rgb(C_DOT), 0);
    lv_obj_set_style_radius(s_dot, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_border_color(s_dot, lv_color_white(), 0);
    lv_obj_set_style_border_width(s_dot, size / 10, 0);
    lv_obj_add_flag(s_dot, LV_OBJ_FLAG_HIDDEN);
}

// a corner of the panel, as an angle in its colour
static void corner(lv_align_t where, uint32_t color, lv_border_side_t sides) {
    int size = lv_font_get_line_height(APP_F_BASE) / 2;
    lv_obj_t* o = box(s_screen, 0, 0, size, size, 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(o, size / 5, 0);
    lv_obj_set_style_border_color(o, lv_color_hex(color), 0);
    lv_obj_set_style_border_side(o, sides, 0);
    lv_obj_align(o, where, 0, 0);
}

lv_obj_t* smooth_screen(void) {
    s_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(s_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(s_screen, rgb(C_BG), 0);
    text(APP_R_NAME, APP_F_NAME, LV_TEXT_ALIGN_CENTER, C_FG, DEV_NAME);
    text(APP_R_VERSION, APP_F_VERSION, LV_TEXT_ALIGN_CENTER, C_DIM, "Target-XS " TGXS_VERSION " " DEV_STATUS "  2/2");
    s_check = text(APP_R_CHECK, APP_F_CHECK, LV_TEXT_ALIGN_CENTER, C_OK, "");
    bars();
    s_line[LINE_RTC] = text(APP_R_RTC, APP_F_RTC, LV_TEXT_ALIGN_LEFT, C_FG, "");
    s_line[LINE_IMU] = text(APP_R_IMU, APP_F_IMU, LV_TEXT_ALIGN_LEFT, C_FG, "");
    s_line[LINE_TOUCH] = text(APP_R_TOUCH, APP_F_TOUCH, LV_TEXT_ALIGN_LEFT, C_FG, "");
    s_line[LINE_OUT] = text(APP_R_OUT, APP_F_OUT, LV_TEXT_ALIGN_LEFT, C_FG, "");
    text(APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, C_DIM, APP_COPYRIGHT);
    corner(LV_ALIGN_TOP_LEFT, 0xFF0000, LV_BORDER_SIDE_TOP | LV_BORDER_SIDE_LEFT);
    corner(LV_ALIGN_TOP_RIGHT, 0x00FF00, LV_BORDER_SIDE_TOP | LV_BORDER_SIDE_RIGHT);
    corner(LV_ALIGN_BOTTOM_LEFT, 0x0080FF, LV_BORDER_SIDE_BOTTOM | LV_BORDER_SIDE_LEFT);
    corner(LV_ALIGN_BOTTOM_RIGHT, 0xFFFFFF, LV_BORDER_SIDE_BOTTOM | LV_BORDER_SIDE_RIGHT);
    return s_screen;
}

static void draw(const char* check) { lv_label_set_text(s_check, check); }

static void line(line_t l, const char* text, tone_t tone) {
    if (!s_line[l]) return;
    if (strcmp(lv_label_get_text(s_line[l]), text) != 0) lv_label_set_text(s_line[l], text);
    lv_obj_set_style_text_color(s_line[l], rgb(tone == GOOD ? C_OK : tone == BAD ? C_DOT : C_FG), 0);
}

static void dot(int x, int y) {
    const tgxs_rect_t r = APP_R_BARS;
    int size = lv_obj_get_style_width(s_dot, 0);
    lv_obj_set_pos(s_dot, LV_CLAMP(0, x - r.x - size / 2, r.w - size), LV_CLAMP(0, y - r.y - size / 2, r.h - size));
    lv_obj_remove_flag(s_dot, LV_OBJ_FLAG_HIDDEN);
}

const page_t SMOOTH = {draw, line, dot};
