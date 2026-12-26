// Target-XS - Smoketest app: shows that a board is what its device file says, and that each part moves
// Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One program for every board in the database; what it drives comes from the generated devcfg.h, and what
// is built in at all from devapp.h: tgxs matched apps/smoketest/requires.yaml against the device file
// (static). Display, backlight and touch are required; sound, LED, motion sensor and RTC are built in only
// where the board has them - there is no code and no screen line for a part the board lacks.
// At start each built-in part is tried once (dynamic) and reported: ok, no answer, or not readable.
//   - board check first (guard.c); if it fails, nothing is driven and the reason goes to the serial log;
//   - colour bars with names, board name, version and test status, a marker in each corner;
//   - a dot that follows the finger, with its coordinates (resistive panels: the four corners once, kept in NVS);
//   - backlight ramp at start, the RGB LED cycling, a beep at start and on each touch (where sound is on);
//   - one line each for the motion sensor and the RTC, read only, where they are built in.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"
#include "nvs.h"
#include "nvs_flash.h"

static const char* TAG = "smoketest";
static const char* COPYRIGHT = "(C) 2026 Thomas Walloschke, secon trust consult";

#define W DEV_DISP_W
#define H DEV_DISP_H
static int S;                // text scale
static int LH;               // line height
static int BAR_Y0, BAR_Y1;   // the colour bar area, where the dot moves

static const uint16_t BAR_C[8] = {RGB565(255, 255, 255), RGB565(255, 255, 0), RGB565(0, 255, 255), RGB565(0, 255, 0),
                                  RGB565(255, 0, 255), RGB565(255, 0, 0), RGB565(0, 0, 255), RGB565(0, 0, 0)};
static const char* BAR_N[8] = {"W", "Y", "C", "G", "M", "R", "B", "K"};
#define C_BG RGB565(24, 28, 36)
#define C_FG RGB565(230, 230, 230)
#define C_DIM RGB565(140, 150, 160)
#define C_OK RGB565(80, 220, 120)
#define C_DOT RGB565(255, 128, 0)

static int bar_x(int i) { return i * W / 8; }

// Repaint the bar area inside a rectangle (to take the dot away again), labels included.
static void bars_repaint(int x, int y, int w, int h) {
    if (y < BAR_Y0) { h -= BAR_Y0 - y; y = BAR_Y0; }
    if (y + h > BAR_Y1) h = BAR_Y1 - y;
    if (h <= 0) return;
    bool label = false;
    for (int i = 0; i < 8; i++) {
        int a = bar_x(i), b = bar_x(i + 1);
        int l = x > a ? x : a, r = x + w < b ? x + w : b;
        if (r > l) disp_fill(l, y, r - l, h, BAR_C[i]);
    }
    if (y < BAR_Y0 + 4 + LH) label = true;
    if (label)
        for (int i = 0; i < 8; i++) {
            uint16_t fg = i < 4 ? RGB565(0, 0, 0) : RGB565(255, 255, 255);
            disp_text(bar_x(i) + (bar_x(i + 1) - bar_x(i) - 8 * S) / 2, BAR_Y0 + 4, BAR_N[i], fg, BAR_C[i], S);
        }
}

static void line(int row_from_bottom, const char* s, uint16_t fg) {
    int y = H - (row_from_bottom + 1) * LH - 2;
    char buf[128];
    int cols = W / (8 * S);
    snprintf(buf, sizeof buf, "%-*.*s", cols, cols, s);
    disp_text(0, y, buf, fg, C_BG, S);
}

static int copyright_lines(void) { return (int)strlen(COPYRIGHT) * 8 * S <= W ? 1 : 2; }

static void corners(void) {
    int L = 14 * S, t = 2 * S;
    disp_fill(0, 0, L, t, RGB565(255, 0, 0));           disp_fill(0, 0, t, L, RGB565(255, 0, 0));
    disp_fill(W - L, 0, L, t, RGB565(0, 255, 0));       disp_fill(W - t, 0, t, L, RGB565(0, 255, 0));
    disp_fill(0, H - t, L, t, RGB565(0, 128, 255));     disp_fill(0, H - L, t, L, RGB565(0, 128, 255));
    disp_fill(W - L, H - t, L, t, RGB565(255, 255, 255)); disp_fill(W - t, H - L, t, L, RGB565(255, 255, 255));
}

static void draw_static(const guard_result_t* g) {
    disp_fill(0, 0, W, H, C_BG);
    char b[96];
    int cols = W / (8 * S);
    snprintf(b, sizeof b, "%.*s", cols - 2, DEV_NAME);
    disp_text(8 * S, 2, b, C_FG, C_BG, S);
    snprintf(b, sizeof b, "Target-XS %s  %s", TGXS_VERSION, DEV_STATUS);
    disp_text(8 * S, 2 + LH, b, C_DIM, C_BG, S);
    snprintf(b, sizeof b, "%.*s", cols - 2, g->reason);
    disp_text(8 * S, 2 + 2 * LH, b, C_OK, C_BG, S);
    bars_repaint(0, BAR_Y0, W, BAR_Y1 - BAR_Y0);
    int cl = copyright_lines();
    if (cl == 1) line(0, COPYRIGHT, C_DIM);
    else { line(1, "(C) 2026 Thomas Walloschke,", C_DIM); line(0, "secon trust consult", C_DIM); }
    corners();
}

// ---- resistive touch: three crosses, values kept in NVS --------------------------------------------
#if DEV_TOUCH_CALIBRATE
// a mark in a corner: an L of two bars, 20 pixels long and 4 wide, pointing into the corner
static void corner_mark(int x, int y, uint16_t c) {
    int L = 20, t = 4;
    int x0 = x == 0 ? 0 : W - L, y0 = y == 0 ? 0 : H - L;
    disp_fill(x0, y == 0 ? 0 : H - t, L, t, c);
    disp_fill(x == 0 ? 0 : W - t, y0, t, L, c);
}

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
    // tag: display size and mirroring, plus the calibration's own format (5 since P1V1R17: four corners)
    const int32_t tag = (5 << 28) | (DEV_DISP_W << 16) | (DEV_DISP_H << 4) | (DEV_DISP_MIRROR_X << 1) | DEV_DISP_MIRROR_Y;
    int32_t cal[7] = {0};
    size_t len = sizeof cal;
    // NVS namespace "devdb" kept from ESP32-DeviceDB, the predecessor: boards keep their calibration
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
    // (P1V1R15/16 used three crosses a tenth inward: edges then ended 5-15 pixels short.)
    const int cx[4] = {0, W - 1, W - 1, 0}, cy[4] = {0, 0, H - 1, H - 1};
    const char* name[4] = {"top left", "top right", "bottom right", "bottom left"};
    int r[4][2];
    ESP_LOGI(TAG, "touch calibration: tap the four corners");
    disp_fill(0, 0, W, H, C_BG);
    disp_text(8, H / 2 - 8 * S, "tap the corner", C_FG, C_BG, S);
    disp_text(8, H / 2 + 12 * S, "(stylus, right into it)", C_DIM, C_BG, S);
    for (int i = 0; i < 4; i++) {
        corner_mark(cx[i], cy[i], C_DOT);
        disp_text(8, H / 2 + 60 * S, "                    ", C_FG, C_BG, S);
        disp_text(8, H / 2 + 60 * S, name[i], C_FG, C_BG, S);
        while (!wait_tap(&r[i][0], &r[i][1])) {
            disp_text(8, H / 2 + 36 * S, "again, a bit firmer ", C_FG, C_BG, S);
        }
        disp_text(8, H / 2 + 36 * S, "                    ", C_FG, C_BG, S);
        corner_mark(cx[i], cy[i], C_OK);         // green: taken
#if APP_FEAT_SOUND
        if (DEV_SOUND_DEFAULT_ON) snd_beep(20);
#endif
        vTaskDelay(pdMS_TO_TICKS(250));
        corner_mark(cx[i], cy[i], C_BG);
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
        ESP_LOGW(TAG, "NVS not readable (%s): touch calibration is not kept", esp_err_to_name(e));
    }
#if DEV_I2C
    hal_i2c_init();
#endif
    bool exp = hal_exp_init();
#if DEV_EXP_TCA9554 || DEV_EXP_CH422G
    ESP_LOGI(TAG, "expander %s", exp ? "set up" : "DID NOT ANSWER - backlight and resets on it will not work");
#else
    (void)exp;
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
    // one layout for every board, scaled by the shorter side: text twice as large from 480 pixels on.
    // Lines above the copyright: the outputs, touch, then one line per built-in sensor.
    S = (W < H ? W : H) >= 480 ? 2 : 1;
    LH = 16 * S + 2;
    const int ROW_OUT = copyright_lines(), ROW_TOUCH = ROW_OUT + 1;
#if APP_FEAT_IMU
    const int ROW_IMU = ROW_TOUCH + 1;
#endif
#if APP_FEAT_RTC
    const int ROW_RTC = ROW_TOUCH + 1 + APP_FEAT_IMU;
#endif
    const int rows = 2 + APP_FEAT_IMU + APP_FEAT_RTC;
    BAR_Y0 = 3 * LH + 6;
    BAR_Y1 = H - (rows + copyright_lines()) * LH - 6;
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
        char t[64];
        bool not_set = false;
        bool rtc = rtc_read(t, sizeof t, false, &not_set);
        feat_set("rtc", !rtc ? "no answer" : not_set ? "ok, not set" : "ok");
        if (rtc) ESP_LOGI(TAG, "RTC %s%s", t, not_set ? " (not set: the clock stopped since it was set)" : "");
    }
#endif
    feat_log();
    stack_log("after the board check and the start of every part");
    draw_static(&g);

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
    line(ROW_OUT, b, C_FG);
    line(ROW_TOUCH, touch ? "touch: put a finger on the bars" : "touch: no answer", C_FG);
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
                if (dx >= 0) bars_repaint(dx, dy, dsz, dsz);
                disp_fill(cx, cy, dsz, dsz, C_DOT);
                dx = cx;
                dy = cy;
            }
            snprintf(b, sizeof b, "touch x %d y %d", x, y);
            line(ROW_TOUCH, b, C_FG);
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
#if APP_FEAT_IMU
            {
                float ax, ay, az;
                if (imu && imu_read(&ax, &ay, &az)) snprintf(b, sizeof b, "IMU %+.2f %+.2f %+.2f g", ax, ay, az);
                else snprintf(b, sizeof b, "IMU: no answer");
                line(ROW_IMU, b, C_FG);
                if (say) ESP_LOGI(TAG, "%s", b);
            }
#endif
#if APP_FEAT_RTC
            {
                char t[64];
                bool not_set = false, got = rtc_read(t, sizeof t, true, &not_set);
                // on the screen the short zone (it fits 30 columns); a stopped clock shows in orange
                if (got) snprintf(b, sizeof b, "RTC %s", t);
                else snprintf(b, sizeof b, "RTC: no answer");
                line(ROW_RTC, b, got && !not_set ? C_FG : C_DOT);
                if (say && rtc_read(t, sizeof t, false, &not_set))
                    ESP_LOGI(TAG, "RTC %s%s", t, not_set ? " (not set)" : "");
                else if (say)
                    ESP_LOGI(TAG, "RTC: no answer");
            }
#endif
            (void)say;
        }
        vTaskDelay(pdMS_TO_TICKS(15));
    }
}
