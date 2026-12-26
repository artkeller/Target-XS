// Target-XS - Smoketest app: shows that a board is what its device file says, and that each part moves
// Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One program for every board in the database; what it drives comes from the generated devcfg.h, and what
// is built in at all from devapp.h: tgxs matched apps/smoketest/requires.yaml against the device file
// (static). Display, backlight and touch are required; sound, LED, motion sensor and RTC are built in only
// where the board has them - there is no code and no screen line for a part the board lacks.
// At start each built-in part is tried once (dynamic) and reported: ok, no answer, or not readable.
// The layout is not decided here: tools/resolve.py maps the app's basic design (requires.yaml, design:)
// to the board and writes it into devapp.h; screen.c draws from it.
//   - board check first (guard.c); if it fails, nothing is driven and the reason goes to the serial log;
//   - colour bars with names, board name, version and test status, a marker in each corner;
//   - a dot that follows the finger, with its coordinates (resistive panels: the four corners once, kept in NVS);
//   - backlight ramp at start, the RGB LED cycling, a beep at start and on each touch (where sound is on);
//   - one line each for the motion sensor and the RTC, where they are built in; the RTC line is local time.
//     The app says itself when its clock must be set, and whether the RTC battery holds (rtc_battery.h).
// The clock service (boards/esp32/timekeep) runs beside all this: a PC sets the time and the zone over USB.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"
#include "screen.h"
#include "timekeep.h"
#include "options.h"
#include "battery.h"
#include "devoptions.h"
#include "nvs.h"
#include "nvs_flash.h"

static const char* TAG = "smoketest";
static const char* COPYRIGHT = APP_COPYRIGHT;

// ---- resistive touch: three crosses, values kept in NVS --------------------------------------------
#if DEV_TOUCH_CALIBRATE

// A tap: wait for a press, gather readings while it is held (up to 0.8 s), wait for the release. Only
// filtered readings count (see touch_raw); fewer than 5 and the tap is asked for again.
static bool wait_tap(int* rx, int* ry) {
    int sx = 0, sy = 0, n = 0, a, b;
    while (!touch_raw(&a, &b)) vTaskDelay(pdMS_TO_TICKS(20));
    for (int i = 0; i < 40; i++) {
        if (touch_raw(&a, &b)) { sx += a; sy += b; n++; }
        else if (i < 8) return false;            // let go within 150 ms: not a deliberate tap
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    for (int quiet = 0; quiet < 5;) {          // released: five readings in a row without a press
        quiet = touch_raw(&a, &b) ? 0 : quiet + 1;
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    if (n < 5) return false;
    *rx = sx / n;
    *ry = sy / n;
    return true;
}

static void calibrate(void) {
    nvs_handle_t h;
    // the calibration is stored with the display mapping it was made under; a changed mapping (another
    // mirroring or size in a new release) makes it invalid, and the crosses come again
    // tag: display size and mirroring, plus the calibration's own format (format 5: four corners)
    const int32_t tag = (5 << 28) | (DEV_DISP_W << 16) | (DEV_DISP_H << 4) | (DEV_DISP_MIRROR_X << 1) | DEV_DISP_MIRROR_Y;
    int32_t cal[7] = {0};
    size_t len = sizeof cal;
    // NVS namespace "devdb": an early name, kept so that calibrated boards keep their calibration
    bool have = nvs_open("devdb", NVS_READONLY, &h) == ESP_OK && nvs_get_blob(h, "tcal", cal, &len) == ESP_OK &&
                len == sizeof cal && cal[5] == 1 && cal[6] == tag;
    if (have) nvs_close(h);
    int rx, ry;
    vTaskDelay(pdMS_TO_TICKS(300));
    bool held = touch_raw(&rx, &ry);             // finger on the screen at start: calibrate again
    if (have && !held) {
        touch_set_cal(cal);
        ESP_LOGI(TAG, "touch calibration from NVS");
        return;
    }
    // a quiet panel first: half a second without any press (a panel that reports presses on its own would
    // otherwise take the marks at once - the log then shows it)
    for (int quiet = 0, waited = 0; quiet < 25; waited++) {
        quiet = touch_raw(&rx, &ry) ? 0 : quiet + 1;
        if (waited == 250) ESP_LOGW(TAG, "touch reports presses without a touch - lift the stylus, or the panel is noisy");
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    // The four corners, tapped as close to the corner as the stylus goes, as the vendor's calibration sketch
    // does it. The raw values there become the first and last pixel, so the whole screen can be reached.
    // (Three crosses a tenth inward were tried first: edges then ended 5-15 pixels short.)
    const int cx[4] = {0, W - 1, W - 1, 0}, cy[4] = {0, 0, H - 1, H - 1};
    const char* name[4] = {"top left", "top right", "bottom right", "bottom left"};
    int r[4][2];
    ESP_LOGI(TAG, "touch calibration: tap the four corners");
    disp_fill(0, 0, W, H, C_BG);
    disp_text(8, H / 2 - 8 * S, "tap the corner", C_FG, C_BG, S);
    disp_text(8, H / 2 + 12 * S, "(stylus, right into it)", C_DIM, C_BG, S);
    for (int i = 0; i < 4; i++) {
        screen_corner_mark(cx[i], cy[i], C_DOT);
        disp_text(8, H / 2 + 60 * S, "                    ", C_FG, C_BG, S);
        disp_text(8, H / 2 + 60 * S, name[i], C_FG, C_BG, S);
        while (!wait_tap(&r[i][0], &r[i][1])) {
            disp_text(8, H / 2 + 36 * S, "again, a bit firmer ", C_FG, C_BG, S);
        }
        disp_text(8, H / 2 + 36 * S, "                    ", C_FG, C_BG, S);
        screen_corner_mark(cx[i], cy[i], C_OK);         // green: taken
#if APP_FEAT_SOUND
        if (DEV_SOUND_DEFAULT_ON) snd_beep(20);
#endif
        vTaskDelay(pdMS_TO_TICKS(250));
        screen_corner_mark(cx[i], cy[i], C_BG);
        ESP_LOGI(TAG, "touch calibration: %s raw %d %d", name[i], r[i][0], r[i][1]);
    }
    // the raw axis that changes most from top left to top right is the screen's x axis
    int swap = abs(r[1][1] - r[0][1]) > abs(r[1][0] - r[0][0]);
    if (swap) for (int i = 0; i < 4; i++) { int t = r[i][0]; r[i][0] = r[i][1]; r[i][1] = t; }
    cal[0] = (r[0][0] + r[3][0]) / 2;            // raw x at the left edge (pixel 0)
    cal[1] = (r[1][0] + r[2][0]) / 2;            // raw x at the right edge (pixel W-1)
    cal[2] = (r[0][1] + r[1][1]) / 2;            // raw y at the top edge
    cal[3] = (r[3][1] + r[2][1]) / 2;            // raw y at the bottom edge
    cal[4] = swap;
    cal[5] = (abs(cal[1] - cal[0]) > 500 && abs(cal[3] - cal[2]) > 500) ? 1 : 0;   // corners far enough apart
    cal[6] = tag;
    if (!cal[5]) ESP_LOGW(TAG, "touch calibration not plausible (corners too close) - it will be asked for again");
    touch_set_cal(cal);
    if (cal[5] && nvs_open("devdb", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_blob(h, "tcal", cal, sizeof cal);
        nvs_commit(h);
        nvs_close(h);
    }
    ESP_LOGI(TAG, "touch calibration x %ld..%ld y %ld..%ld swap %ld", (long)cal[0], (long)cal[1], (long)cal[2],
             (long)cal[3], (long)cal[4]);
}
#endif

// ---- parts a user added: the profile the analyzer made, or "options?" on the console makes anew --------
static void options_use(const opt_profile_t* p) {
#if DEV_I2C
    const opt_entry_t* g = opt_find(p, "max17048");
    bat_gauge(g ? g->addr : 0, hal_i2c_word);
#else
    (void)p;
#endif
}

static bool opt_read(uint8_t addr, uint8_t reg, uint16_t* v) {
#if DEV_I2C
    return hal_i2c_word(addr, reg, v);
#else
    return false;               // never asked: no address to try on such a board
#endif
}
static void options_check(void) {
    static opt_profile_t p;
    char l[200];
    opt_check(OPT_PARTS, OPT_PARTS_N, &DEV_OPTIONS, opt_read, &p);
    if (!opt_save(&p)) ESP_LOGW(TAG, "the profile of added parts could not be kept (NVS)");
    options_use(&p);
    opt_line(&p, DEV_ID, l, sizeof l);
    printf("%s\n", l);
}

// ---- the dynamic side: what each built-in part does now --------------------------------------------
typedef struct {
    const char* name;
    const char* grade;
    const char* state;     // ok | no answer | not readable (driven, but nothing to read back)
} feat_t;
static feat_t s_feat[APP_FEATS_N > 0 ? APP_FEATS_N : 1];

static void feat_set(const char* name, const char* state) {
    for (int i = 0; i < APP_FEATS_N; i++)
        if (strcmp(s_feat[i].name, name) == 0) s_feat[i].state = state;
}

static void feat_log(void) {
    char b[400];
    int n = snprintf(b, sizeof b, "features:");
    for (int i = 0; i < APP_FEATS_N && n < (int)sizeof b; i++)
        n += snprintf(b + n, sizeof b - n, "%s %s %s (%s)", i ? "," : "", s_feat[i].name, s_feat[i].state, s_feat[i].grade);
    if (n < (int)sizeof b) snprintf(b + n, sizeof b - n, "; left out: %s", APP_LEFT_OUT);
    ESP_LOGI(TAG, "%s", b);
}

// The main task's stack: how much of it was never used (FreeRTOS fills it with a pattern at start). The size
// in sdkconfig.base is set from these numbers, not from an estimate.
static void stack_log(const char* when) {
    ESP_LOGI(TAG, "stack: %u of %d bytes never used (%s)", (unsigned)uxTaskGetStackHighWaterMark(NULL),
             CONFIG_ESP_MAIN_TASK_STACK_SIZE, when);
}

void app_main(void) {
    ESP_LOGI(TAG, "Target-XS Smoketest %s, magic %s, board %s (%s)", TGXS_VERSION, TGXS_MAGIC, DEV_ID, DEV_STATUS);
    ESP_LOGI(TAG, "%s", COPYRIGHT);
    ESP_LOGI(TAG, "layout: scale %d, verdict %s, %d approved deviations, %d open, judged by %s", APP_SCALE,
             APP_ERGO_VERDICT, APP_ERGO_APPROVED, APP_ERGO_OPEN, APP_ERGO_GOVERNANCE);
    static const struct { const char* name; const char* grade; } feats[] = APP_FEATS;
    for (int i = 0; i < APP_FEATS_N; i++) s_feat[i] = (feat_t){feats[i].name, feats[i].grade, "not tried"};
    guard_result_t g = guard_run();
    if (!g.ok) {
        // not the board this build is for: drive nothing, say why, again and again
        for (;;) {
            ESP_LOGE(TAG, "Smoketest %s for %s: board check failed: %s - nothing is driven", TGXS_VERSION, DEV_ID, g.reason);
            if (guard_diag()[0]) ESP_LOGW(TAG, "panel answers: %s", guard_diag());
            stack_log("after the board check");
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
    }
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        // the NVS partition holds data this layout cannot read (from the app that was there before)
        ESP_LOGW(TAG, "NVS not readable (%s): touch calibration is not kept - 'factory recal' empties it", esp_err_to_name(e));
    }
#if DEV_I2C
    hal_i2c_init();
#endif
#if DEV_EXP_TCA9554
    tk_power_t power = hal_exp_cold() ? TK_POWER_LOST : TK_POWER_KEPT;
#else
    tk_power_t power = TK_POWER_UNKNOWN;        // no part on this board that tells
#endif
    bool exp = hal_exp_init();
#if DEV_EXP_TCA9554 || DEV_EXP_CH422G
    ESP_LOGI(TAG, "expander %s", exp ? "set up" : "DID NOT ANSWER - backlight and resets on it will not work");
#else
    (void)exp;
#endif
    {
        static opt_profile_t p;
        char l[200];
        if (opt_load(&p)) {
            options_use(&p);
            opt_line(&p, DEV_ID, l, sizeof l);
            ESP_LOGI(TAG, "added parts, from the profile: %s", l + 14);
        } else ESP_LOGI(TAG, "added parts: no profile yet - 'factory options' makes one");
    }
    tk_command("options?", options_check);
#if APP_FEAT_BATTERY
    feat_set("battery", bat_adc(DEV_BAT_ADC_GPIO, DEV_BAT_FACTOR_X1000) ? "ok" : "no answer");
#endif
    // before the touch calibration, which waits for a finger: the clock can be set meanwhile
#if APP_FEAT_RTC
    static const tk_rtc_t rtc = {rtc_regs_read, rtc_regs_write};
    tk_start(DEV_ID, TGXS_VERSION, &rtc, power);
#else
    tk_start(DEV_ID, TGXS_VERSION, NULL, power);
#endif
    bl_init();
    bl_set(0);
#if DEV_BL_GPIO_PWM
    feat_set("backlight", "not readable");
#else
    feat_set("backlight", exp ? "ok" : "no answer");     // an expander bit: the expander answered or not
#endif
#if APP_FEAT_SOUND
    snd_init();
#if DEV_SOUND_BUZZER_EXPANDER
    feat_set("sound", exp ? "ok" : "no answer");
#else
    feat_set("sound", "not readable");
#endif
#endif
#if APP_FEAT_LED
    led_init();
    feat_set("led", "not readable");
#endif
    // the layout is the resolver's (devapp.h, from the app's design and this board): scale, rows, bars
    if (!disp_init()) {
        feat_set("display", "no answer");
        feat_log();
        for (;;) {
            ESP_LOGE(TAG, "Smoketest %s for %s: board check passed, but the display did not start", TGXS_VERSION, DEV_ID);
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
    }
    feat_set("display", "ok");
    bool touch = touch_init();
    feat_set("touch", touch ? "ok" : "no answer");
#if DEV_TOUCH_CALIBRATE
    if (touch) {
        bl_set(100);
        calibrate();
        bl_set(0);
    }
#endif
#if APP_FEAT_IMU
    bool imu = imu_init();
    feat_set("imu", imu ? "ok" : "no answer");
#endif
#if APP_FEAT_RTC
    {
        char t[48];
        bool answered, good = tk_rtc_text(t, sizeof t, &answered);
        feat_set("rtc", !answered ? "no answer" : good ? "ok" : "ok, not set");
        if (answered) ESP_LOGI(TAG, "RTC %s", t);
    }
#endif
    feat_log();
    stack_log("after the board check and the start of every part");
    screen_draw_static(g.reason);

    // backlight ramp, then the start beep
    if (bl_dimmable())
        for (int p = 0; p <= 100; p += 2) { bl_set(p); vTaskDelay(pdMS_TO_TICKS(30)); }
    else
        for (int i = 0; i < 3; i++) { bl_set(100); vTaskDelay(pdMS_TO_TICKS(300)); bl_set(0); vTaskDelay(pdMS_TO_TICKS(200)); }
    bl_set(100);
#if APP_FEAT_SOUND
    bool beep = DEV_SOUND_DEFAULT_ON;
    if (beep) snd_beep(80);
#endif

    char b[96];
    int n = snprintf(b, sizeof b, "BL %s", bl_dimmable() ? "ramp" : "on/off");
#if APP_FEAT_LED
    n += snprintf(b + n, sizeof b - n, "  LED cycle");
#endif
#if APP_FEAT_SOUND
    n += snprintf(b + n, sizeof b - n, "  sound %s", beep ? "on" : "off");
#endif
    (void)n;
    screen_line(APP_ROW_OUT, b, C_FG);
    screen_line(APP_ROW_TOUCH, touch ? "touch: put a finger on the bars" : "touch: no answer", C_FG);
    stack_log("after the start");

    int dx = -1, dy = 0, dsz = 12 * S;
#if APP_FEAT_LED
    int led = 0;
    TickType_t t_led = 0;
#endif
    bool was_down = false;
    TickType_t t_sens = 0, t_log = 0, t_status = 0;
    for (;;) {
        int x, y;
        bool down = touch && touch_read(&x, &y);
        if (down) {
            int cx = x - dsz / 2, cy = y - dsz / 2;
            if (cy < BAR_Y0) cy = BAR_Y0;
            if (cy + dsz > BAR_Y1) cy = BAR_Y1 - dsz;
            if (cx < 0) cx = 0;
            if (cx + dsz > W) cx = W - dsz;
            if (cx != dx || cy != dy) {
                if (dx >= 0) screen_bars_repaint(dx, dy, dsz, dsz);
                disp_fill(cx, cy, dsz, dsz, C_DOT);
                dx = cx;
                dy = cy;
            }
            snprintf(b, sizeof b, "touch x %d y %d", x, y);
            screen_line(APP_ROW_TOUCH, b, C_FG);
            if (!was_down) {
                ESP_LOGI(TAG, "touch down x %d y %d", x, y);
#if APP_FEAT_SOUND
                if (beep) snd_beep(25);
#endif
            }
        } else if (was_down) {
            ESP_LOGI(TAG, "touch up");
        }
        was_down = down;
        TickType_t now = xTaskGetTickCount();
        if (now - t_status >= pdMS_TO_TICKS(5000) || t_status == 0) {
            // repeated, so that a PC that connects late (after the reset) still sees the verdict
            t_status = now;
            ESP_LOGI(TAG, "Smoketest %s status: %s, display %dx%d up, backlight on, touch %s", TGXS_VERSION, g.reason, W, H,
                     touch ? "yes" : "no answer");
            feat_log();
            stack_log("running");
            if (touch) {
                char ts[96];
                touch_stats(ts, sizeof ts);
                ESP_LOGI(TAG, "%s", ts);
            }
        }
#if APP_FEAT_LED
        if (now - t_led >= pdMS_TO_TICKS(500)) {
            t_led = now;
            led = (led + 1) % 4;
            led_set(led == 1, led == 2, led == 3);
        }
#endif
        if (now - t_sens >= pdMS_TO_TICKS(500)) {
            t_sens = now;
            bool say = now - t_log >= pdMS_TO_TICKS(5000);
            if (say) t_log = now;
            {
                char t[48];
                bat_tick();
                if (say && bat_text(t, sizeof t)) ESP_LOGI(TAG, "%s", t);
            }
#if APP_FEAT_IMU
            {
                float ax, ay, az;
                if (imu && imu_read(&ax, &ay, &az)) snprintf(b, sizeof b, "IMU %+.2f %+.2f %+.2f g", ax, ay, az);
                else snprintf(b, sizeof b, "IMU: no answer");
                screen_line(APP_ROW_IMU, b, C_FG);
                if (say) ESP_LOGI(TAG, "%s", b);
            }
#endif
#if APP_FEAT_RTC
            {
                // read from the RTC each time; orange when the time cannot be relied on
                char t[48];
                bool answered, good = tk_rtc_text(t, sizeof t, &answered);
                if (answered) snprintf(b, sizeof b, "RTC %s", t);
                else snprintf(b, sizeof b, "RTC: no answer");
                // the same line, in turns of eight seconds: the time; two seconds whether the RTC battery holds, as
                // soon as that is known; two seconds the lithium battery, where a source for it answers
                char bat[48];
                bool has_bat = bat_text(bat, sizeof bat);
                int turn = now / configTICK_RATE_HZ % 8;
                if (has_bat && turn >= 6)
                    screen_line(APP_ROW_RTC, bat, C_FG);
                else if (answered && tk_battery() != CELL_UNKNOWN && turn >= 4 && turn < 6)
                    screen_line(APP_ROW_RTC, tk_battery_text(), tk_battery() == CELL_OK ? C_OK : C_DOT);
                else
                    screen_line(APP_ROW_RTC, b, good ? C_FG : C_DOT);
                feat_set("rtc", !answered ? "no answer" : good ? "ok" : "ok, not set");
                if (say && good) ESP_LOGI(TAG, "%s; %s", b, tk_battery_text());
                else if (say) ESP_LOGW(TAG, "%s; %s%s", b, tk_battery_text(), answered ? " - the clock must be set: factory settime" : "");
            }
#else
            if (say) {
                // no RTC, no line on the screen: the time a PC sent runs in the chip until the next restart
                char t[48];
                tk_local_text(t, sizeof t);
                ESP_LOGI(TAG, "clock %s (no RTC on this board)", t);
            }
#endif
            (void)say;
        }
        vTaskDelay(pdMS_TO_TICKS(15));
    }
}
