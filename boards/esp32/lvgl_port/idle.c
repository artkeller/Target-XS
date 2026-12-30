// Target-XS - nobody is there: the light goes down, then the board sleeps; a touch brings it back (idle: in requires.yaml)
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Three states: awake, dim, asleep. The loop of tgxs_lvgl_run() calls tgxs_idle(); asleep it does not come back from there,
// so neither tick nor the pictures of LVGL cost anything. The finger that wakes presses nothing.
#include "tgxs_lvgl.h"
#include <math.h>
#include <stdio.h>

#define MOVED_G 0.15f           // a change of the acceleration that is no noise of the sensor

bool tgxs_moved(float* was) {
    float g[3], d = 0;
    if (!imu_read(&g[0], &g[1], &g[2])) return false;
    for (int i = 0; i < 3; i++) {
        d += fabsf(g[i] - was[i]);
        was[i] = g[i];
    }
    bool m = was[3] != 0 && d > MOVED_G;        // the first reading has nothing to be compared with
    was[3] = 1;
    return m;
}

#if APP_IDLE
#define LOOK_MS 200             // how often motion sensor and key are looked at
#define DOZE_MS 250             // the chip sleeps this long at a time
#define FADE_MS 1200

static int64_t s_since, s_until, s_eat;         // the last sign of life; asleep until then at the latest; a finger is swallowed until then
static bool s_dim, s_stay;
static volatile bool s_call;                    // from the worker as well
static int s_light, s_mine;                     // the app's light, and the one set here
static float s_was[4];

static void fade(void* o, int32_t v) { bl_set(s_mine = (int)v); }

static void dim(void) {
    s_dim = true;
    s_light = s_mine = bl_get();
    if (!bl_dimmable() && APP_IDLE_DIM_TO > 0) return;                  // on or off only: the light stays
    if (s_light <= APP_IDLE_DIM_TO) return;
    if (!bl_dimmable()) {
        bl_set(s_mine = 0);
        return;
    }
    lv_anim_t a;
    lv_anim_init(&a);
    lv_anim_set_var(&a, &s_mine);
    lv_anim_set_exec_cb(&a, fade);
    lv_anim_set_values(&a, s_light, APP_IDLE_DIM_TO);
    lv_anim_set_duration(&a, FADE_MS);
    lv_anim_start(&a);
}

static void bright(void) {
    s_since = tgxs_ms();
    if (!s_dim) return;
    s_dim = false;
    lv_anim_delete(&s_mine, fade);
    if (bl_get() == s_mine) bl_set(s_light);    // else the app has set a light of its own meanwhile
}

static bool finger_there(void) { return APP_IDLE_WAKE & TGXS_WAKE_TOUCH && touch_down(); }

static void sleep(void) {
    if (!s_dim) s_light = bl_get();
    lv_anim_delete(&s_mine, fade);
    printf("idle: asleep after %d s without a sign of life\n", APP_IDLE_SLEEP_MS / 1000);
    s_dim = s_call = false;
    s_was[3] = 0;
    doze_begin();
    for (;;) {
        bool pc = doze(DOZE_MS, APP_IDLE_WAKE & TGXS_WAKE_TOUCH, APP_IDLE_WAKE & TGXS_WAKE_BOOT);
        if (pc || s_stay || s_call || (s_until && tgxs_ms() >= s_until)) break;
        if (finger_there()) break;
        if (APP_IDLE_WAKE & TGXS_WAKE_BOOT && boot_pressed()) break;
        if (APP_IDLE_WAKE & TGXS_WAKE_IMU && tgxs_moved(s_was)) break;
    }
    if (!doze_end()) {
        printf("idle: the display did not come back - starting anew\n");
        tgxs_restart();
    }
    s_call = false;
    s_until = 0;
    lv_obj_invalidate(lv_screen_active());
    lv_obj_invalidate(lv_layer_top());
    lv_refr_now(NULL);
    bl_set(s_light);
    s_since = tgxs_ms();
    s_eat = s_since + 300;
}

void tgxs_idle(void) {
    static int64_t next;
    int64_t now = tgxs_ms();
    if (s_stay || s_call) {
        s_call = false;
        bright();
        return;
    }
    if (now >= next) {
        next = now + LOOK_MS;
        if (APP_IDLE_WAKE & TGXS_WAKE_IMU && tgxs_moved(s_was)) bright();
        if (APP_IDLE_WAKE & TGXS_WAKE_BOOT && boot_pressed()) bright();
    }
    if (APP_IDLE_SLEEP_MS && now - s_since >= APP_IDLE_SLEEP_MS) {
        if (!s_until || s_until - now > 2 * DOZE_MS) sleep();
    } else if (APP_IDLE_DIM_MS && !s_dim && now - s_since >= APP_IDLE_DIM_MS) dim();
}

bool tgxs_idle_finger(bool first) {
    bool eat = first && (tgxs_ms() < s_eat || (s_dim && bl_get() == s_mine && s_mine < s_light));
    if (first) s_eat = 0;
    if (!s_dim || APP_IDLE_WAKE & TGXS_WAKE_TOUCH) bright();
    else eat = false;
    return eat;
}

void tgxs_stay_awake(bool yes) { s_stay = yes; }
void tgxs_wake(void) { s_call = true; }
void tgxs_wake_at(int64_t ms) { s_until = ms; }
#else
void tgxs_idle(void) {}
bool tgxs_idle_finger(bool first) { (void)first; return false; }
void tgxs_stay_awake(bool yes) { (void)yes; }
void tgxs_wake(void) {}
void tgxs_wake_at(int64_t ms) { (void)ms; }
#endif
