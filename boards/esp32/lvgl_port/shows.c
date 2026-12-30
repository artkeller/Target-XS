// Target-XS - fixed texts that stand in requires.yaml (show:), put on the screen without a line of code in the app
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// A page of the design is a screen of the app, and only the app knows which. The first object it puts on a region tells: the
// page that has a region at this very place is the page of that screen. A place two pages have in common tells nothing; the
// next object will.
#include "tgxs_lvgl.h"

#if APP_SHOWS
typedef struct { int page; tgxs_rect_t at; } place_t;
typedef struct { int page; tgxs_rect_t at; const lv_font_t* font; lv_text_align_t align; int32_t color; const char* text; } show_t;
static const place_t PLACES[] = APP_PLACE_LIST;
static lv_obj_t* s_screen[APP_PAGES];           // where the texts of a page stand already

static void gone(lv_event_t* e) {
    for (int i = 0; i < APP_PAGES; i++)
        if (s_screen[i] == lv_event_get_target_obj(e)) s_screen[i] = NULL;
}

static bool same(tgxs_rect_t a, tgxs_rect_t b) { return a.x == b.x && a.y == b.y && a.w == b.w && a.h == b.h; }

void tgxs_shows(lv_obj_t* screen, tgxs_rect_t r) {
    static const show_t SHOWS[] = APP_SHOW_LIST;
    static bool busy;                           // tgxs_label() below comes here again
    int page = -1;
    if (busy || r.w <= 0) return;
    for (size_t i = 0; i < sizeof PLACES / sizeof PLACES[0]; i++)
        if (same(PLACES[i].at, r)) {
            if (page >= 0 && page != PLACES[i].page) return;
            page = PLACES[i].page;
        }
    if (page < 0 || s_screen[page]) return;
    s_screen[page] = screen;
    lv_obj_add_event_cb(screen, gone, LV_EVENT_DELETE, NULL);
    busy = true;
    for (size_t i = 0; i < sizeof SHOWS / sizeof SHOWS[0]; i++) {
        const show_t* s = &SHOWS[i];
        if (s->page != page) continue;
        lv_obj_t* l = tgxs_label(screen, s->at, s->font, s->align, s->text);
        if (s->color >= 0) lv_obj_set_style_text_color(l, lv_color_hex((uint32_t)s->color), 0);
    }
    busy = false;
}
#else
void tgxs_shows(lv_obj_t* screen, tgxs_rect_t r) { (void)screen; (void)r; }
#endif
