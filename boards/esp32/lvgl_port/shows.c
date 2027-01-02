// Target-XS - the texts that stand in requires.yaml (show:), put on the screen without a line of code in the app
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// A page of the design is a screen of the app, and only the app knows which. The first object it puts on a region tells: the
// page that has a region at this very place is the page of that screen. A place two pages have in common tells nothing; the
// next object will. An app without code of its own for the screen has one page, and tgxs_page() puts it there.
// A text may hold the time: a byte below 32 stands for hours, minutes ... (tools/tgxs.py, LIVE). It is looked at five times a second.
#include "tgxs_lvgl.h"
#include <stdio.h>
#include <string.h>

#if APP_SHOWS
typedef struct { int page; tgxs_rect_t at; } place_t;
typedef struct { int page; tgxs_rect_t at; const lv_font_t* font; lv_text_align_t align; int32_t color; const char* text; } show_t;
static const place_t PLACES[] = APP_PLACE_LIST;
static const show_t SHOWS[] = APP_SHOW_LIST;
#define N (sizeof SHOWS / sizeof SHOWS[0])
static lv_obj_t* s_screen[APP_PAGES];           // where the texts of a page stand already

#if APP_LIVE
#define LONGEST 96
static struct { lv_obj_t* label; char now[LONGEST]; } s_live[N];

// what the bytes below 32 stand for, now. Without a time there are dashes: a clock never shows a wrong one
static void say(const char* f, char* out) {
    static const char* const EN[] = {"Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"};
    static const char* const DE[] = {"Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"};
    tk_time_t t;
    bool ok = tk_local(&t);
    char* end = out + LONGEST - 1;
    for (; *f && out < end; f++) {
        char b[16];
        const int v[] = {0, t.hour, t.minute, t.second, t.year, t.month, t.day};
        int c = (unsigned char)*f;
        if (c >= 1 && c <= 6) snprintf(b, sizeof b, c == 4 ? "%04d" : "%02d", v[c]);
        else if (c == 7 || c == 8) snprintf(b, sizeof b, "%s", ok ? (c == 7 ? EN : DE)[t.weekday % 7] : "");
        else { *out++ = *f; continue; }
        if (!ok) for (char* p = b; *p; p++) *p = '-';
        for (char* p = b; *p && out < end; p++) *out++ = *p;
    }
    *out = 0;
}

static void look(lv_timer_t* timer) {
    (void)timer;
    for (size_t i = 0; i < N; i++) {
        char b[LONGEST];
        if (!s_live[i].label) continue;
        say(SHOWS[i].text, b);
        if (strcmp(b, s_live[i].now) == 0) continue;
        strcpy(s_live[i].now, b);
        lv_label_set_text(s_live[i].label, b);
    }
}

static bool lives(const char* s) {
    for (; *s; s++) if ((unsigned char)*s <= 8) return true;
    return false;
}
#endif

static void gone(lv_event_t* e) {
    for (int i = 0; i < APP_PAGES; i++)
        if (s_screen[i] == lv_event_get_target_obj(e)) {
            s_screen[i] = NULL;
#if APP_LIVE
            for (size_t k = 0; k < N; k++) if (SHOWS[k].page == i) s_live[k].label = NULL;
#endif
        }
}

static bool same(tgxs_rect_t a, tgxs_rect_t b) { return a.x == b.x && a.y == b.y && a.w == b.w && a.h == b.h; }

static bool s_busy;                             // tgxs_label() below comes to tgxs_shows() again
static void put(lv_obj_t* screen, int page) {
    if (s_screen[page]) return;
    s_screen[page] = screen;
    lv_obj_add_event_cb(screen, gone, LV_EVENT_DELETE, NULL);
    s_busy = true;
    for (size_t i = 0; i < N; i++) {
        const show_t* s = &SHOWS[i];
        if (s->page != page) continue;
        lv_obj_t* l = tgxs_label(screen, s->at, s->font, s->align, s->text);
        if (s->color >= 0) lv_obj_set_style_text_color(l, lv_color_hex((uint32_t)s->color), 0);
#if APP_LIVE
        static bool runs;
        if (!lives(s->text)) continue;
        s_live[i].label = l;
        s_live[i].now[0] = 0;
        if (!runs) lv_timer_create(look, 200, NULL);
        runs = true;
#endif
    }
#if APP_LIVE
    look(NULL);
#endif
    s_busy = false;
}

void tgxs_shows(lv_obj_t* screen, tgxs_rect_t r) {
    int page = -1;
    if (s_busy || r.w <= 0) return;
    for (size_t i = 0; i < sizeof PLACES / sizeof PLACES[0]; i++)
        if (same(PLACES[i].at, r)) {
            if (page >= 0 && page != PLACES[i].page) return;
            page = PLACES[i].page;
        }
    if (page >= 0) put(screen, page);
}
#else
void tgxs_shows(lv_obj_t* screen, tgxs_rect_t r) { (void)screen; (void)r; }
#endif

void tgxs_page(lv_obj_t* screen) {
#if APP_SHOWS
    put(screen, APP_PAGE_MAIN);
#endif
#ifdef APP_A_COPYRIGHT
    if (APP_HAS_COPYRIGHT) tgxs_label(screen, APP_R_COPYRIGHT, APP_F_COPYRIGHT, APP_A_COPYRIGHT, APP_COPYRIGHT);
#endif
}
