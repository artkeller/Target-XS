// Target-XS - the copyright line slides down out of the screen after a while and comes back when asked (away: in requires.yaml)
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One state for the whole app: here or away. Every page with the line follows it. The place of the line stays free, so nothing
// else on the page moves. While it is away, a strip may stay at the lower edge.
#include "tgxs_lvgl.h"

#if APP_AWAY
#include "devlogo.h"
#define PAGES 8                 // screens with the line at the same time
#define LOOK_MS 200             // how often is looked whether it is time, or the board was moved
#define SLIDE_MS 500

enum { TOUCH = 1, ANYWHERE = 2, IMU = 4, PAGE = 8 };
typedef struct { lv_obj_t *screen, *line, *strip, *logo; void (*hide)(bool); } page_t;
static page_t s_page[PAGES];
static bool s_away;
static int64_t s_since;

static void hide(lv_obj_t* o, bool yes) {
    if (o && yes) lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);
    else if (o) lv_obj_remove_flag(o, LV_OBJ_FLAG_HIDDEN);
}

static void slide(void* o, int32_t y) { lv_obj_set_style_translate_y((lv_obj_t*)o, y, 0); }

static void show(page_t* p, bool now) {
    if (p->hide) {                              // drawn without LVGL: only while it is on the screen
        if (p->screen == lv_screen_active()) p->hide(s_away);
        return;
    }
    lv_obj_update_layout(p->line);
    int32_t to = s_away ? DEV_DISP_H - lv_obj_get_y(p->line) : 0;
    hide(p->strip, !s_away);
    hide(p->logo, !s_away);
    if (now) {
        lv_anim_delete(p->line, slide);
        slide(p->line, to);
        return;
    }
    lv_anim_t a;
    lv_anim_init(&a);
    lv_anim_set_var(&a, p->line);
    lv_anim_set_exec_cb(&a, slide);
    lv_anim_set_values(&a, lv_obj_get_style_translate_y(p->line, 0), to);
    lv_anim_set_duration(&a, SLIDE_MS);
    lv_anim_set_path_cb(&a, s_away ? lv_anim_path_ease_in : lv_anim_path_ease_out);
    lv_anim_start(&a);
}

static void turn(bool away) {
    s_since = tgxs_ms();
    if (away == s_away) return;
    s_away = away;
    for (int i = 0; i < PAGES; i++)
        if (s_page[i].screen) show(&s_page[i], s_page[i].screen != lv_screen_active());
}

static bool moved(void) {
    static float was[4];
    return APP_AWAY_BACK & IMU && tgxs_moved(was);
}

static void look(lv_timer_t* t) {
    (void)t;
    int64_t gone = tgxs_ms() - s_since;
    bool m = moved();
    if (!s_away && gone >= APP_AWAY_AFTER_MS) turn(true);
    else if (s_away && (m || (APP_AWAY_EVERY_MS && gone >= APP_AWAY_EVERY_MS))) turn(false);
}

static void event(lv_event_t* e) {
    page_t* p = lv_event_get_user_data(e);
    if (lv_event_get_code(e) == LV_EVENT_DELETE) *p = (page_t){0};
    else if (APP_AWAY_BACK & PAGE) turn(false);
}

// a finger comes down, wherever on the page and whatever is there
static void finger(lv_event_t* e) {
    lv_point_t p;
    lv_indev_get_point(lv_indev_active(), &p);
    const tgxs_rect_t c = APP_R_COPYRIGHT;
    int edge = DEV_DISP_H - 3 * (DEV_DISP_H - c.y);            // three times as high as the line: a finger is no needle
    if (APP_AWAY_BACK & ANYWHERE || (APP_AWAY_BACK & TOUCH && p.y >= edge)) turn(false);
}

static page_t* add(lv_obj_t* screen) {
    static bool runs;
    if (!runs) {
        runs = true;
        s_since = tgxs_ms();
        lv_timer_create(look, LOOK_MS, NULL);
        for (lv_indev_t* i = lv_indev_get_next(NULL); i; i = lv_indev_get_next(i)) lv_indev_add_event_cb(i, finger, LV_EVENT_PRESSED, NULL);
    }
    for (int i = 0; i < PAGES; i++)
        if (!s_page[i].screen) {
            s_page[i].screen = screen;
            lv_obj_remove_flag(screen, LV_OBJ_FLAG_SCROLLABLE);           // the line goes beyond its edge: not a reason to scroll there
            lv_obj_add_event_cb(screen, event, LV_EVENT_DELETE, &s_page[i]);
            lv_obj_add_event_cb(screen, event, LV_EVENT_SCREEN_LOADED, &s_page[i]);
            return &s_page[i];
        }
    return NULL;
}

#if APP_AWAY_LOGO
static void walk(void* o, int32_t x) { lv_obj_set_x((lv_obj_t*)o, x); }

// The logo stands above the strip, or goes slowly from side to side: it costs one small picture a step, and nothing burns in.
static lv_obj_t* logo(lv_obj_t* screen) {
    const tgxs_rect_t c = APP_R_COPYRIGHT;
    lv_obj_t* o = lv_image_create(screen);
    lv_image_set_src(o, &LOGO);
    int room = c.w - LOGO.header.w;
    lv_obj_set_pos(o, c.x + room * APP_AWAY_LOGO_AT / 2, DEV_DISP_H - APP_AWAY_STRIP_H - 1 - LOGO.header.h);
    if (APP_AWAY_WANDER_MS) {
        lv_anim_t a;
        lv_anim_init(&a);
        lv_anim_set_var(&a, o);
        lv_anim_set_exec_cb(&a, walk);
        lv_anim_set_values(&a, c.x, c.x + room);
        lv_anim_set_duration(&a, APP_AWAY_WANDER_MS);
        lv_anim_set_reverse_duration(&a, APP_AWAY_WANDER_MS);
        lv_anim_set_path_cb(&a, lv_anim_path_ease_in_out);
        lv_anim_set_repeat_count(&a, LV_ANIM_REPEAT_INFINITE);
        lv_anim_start(&a);
    }
    return o;
}
#endif

void tgxs_away(lv_obj_t* line) {
    page_t* p = add(lv_obj_get_screen(line));
    if (!p) return;                             // more pages than anyone has: the line stays
    p->line = line;
    if (APP_AWAY_STRIP_H) {
        const tgxs_rect_t c = APP_R_COPYRIGHT;
        lv_obj_t* s = lv_obj_create(p->screen);
        lv_obj_remove_style_all(s);
        lv_obj_remove_flag(s, (lv_obj_flag_t)(LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE));
        lv_obj_set_pos(s, c.x, DEV_DISP_H - APP_AWAY_STRIP_H);
        lv_obj_set_size(s, c.w, APP_AWAY_STRIP_H);
        lv_obj_set_style_bg_color(s, lv_color_hex(APP_AWAY_STRIP_COLOR), 0);
        lv_obj_set_style_bg_opa(s, LV_OPA_COVER, 0);
        hide(s, true);
        p->strip = s;
    }
#if APP_AWAY_LOGO
    p->logo = logo(p->screen);
    hide(p->logo, true);
#endif
    if (s_away) show(p, true);
}

void tgxs_away_drawn(lv_obj_t* screen, void (*hide)(bool)) {
    page_t* p = add(screen);
    if (p) p->hide = hide;
}

bool tgxs_is_away(void) { return s_away; }
#else
bool tgxs_is_away(void) { return false; }
void tgxs_away(lv_obj_t* line) { (void)line; }
void tgxs_away_drawn(lv_obj_t* screen, void (*hide)(bool)) { (void)screen; (void)hide; }
#endif
