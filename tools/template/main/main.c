// {{title}} - one page: the time, a button, and how often it was tapped
// Version: P1V1R1 | Magic: {{ID}}-P1V1R1-{{date}} | ID: P={{ID}} U=<login at runtime>
// {{copyright}}
//
// Where things stand and how large the text is: requires.yaml. What happens: here.
#include "tgxs_lvgl.h"

static lv_obj_t *s_time, *s_said;
static int s_count;

static void say(void) { lv_label_set_text_fmt(s_said, "tapped %d times", s_count % 1000); }

static void tapped(lv_event_t* e) {
    (void)e;
    s_count++;
    say();
    if (snd_default_on()) snd_beep(25);         // on a board without sound this does nothing
}

// builds the screen, once
static void create(void) {
    lv_obj_t* s = lv_screen_active();
    s_time = tgxs_label(s, APP_R_TIME, APP_F_TIME, LV_TEXT_ALIGN_CENTER, "");
    s_said = tgxs_label(s, APP_R_SAID, APP_F_SAID, LV_TEXT_ALIGN_CENTER, "");
    say();
    lv_obj_t* b = lv_button_create(s);
    tgxs_place(b, APP_R_BUTTON);
    lv_obj_add_event_cb(b, tapped, LV_EVENT_CLICKED, NULL);
    lv_obj_t* l = lv_label_create(b);
    lv_obj_set_style_text_font(l, APP_F_BUTTON, 0);
    lv_label_set_text(l, "Tap me");
    lv_obj_center(l);
    tgxs_label(s, APP_R_COPYRIGHT, APP_F_COPYRIGHT, LV_TEXT_ALIGN_LEFT, APP_COPYRIGHT);
}

// brings it up to date, five times a second
static void tick(void) {
    static int was = -1;
    tk_time_t t;
    if (!tk_local(&t)) lv_label_set_text(s_time, "--:--:--");          // nobody has set the clock yet
    else if (t.second != was) lv_label_set_text_fmt(s_time, "%02d:%02d:%02d", t.hour, t.minute, was = t.second);
}

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(create, tick, 200);
}
