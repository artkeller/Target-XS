// Target-XS - board: the start of every app, the state of its parts, its few settings
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "devoptions.h"
#include "esp_heap_caps.h"
#include "esp_image_format.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "options.h"
#include "tgxs_worker.h"

static const char* TAG = "tgxs";
static char s_check[112];
static bool s_touch;

int64_t tgxs_ms(void) { return esp_timer_get_time() / 1000; }
void tgxs_wait(int ms) { vTaskDelay(pdMS_TO_TICKS(ms)); }
void tgxs_restart(void) { esp_restart(); }

tgxs_mem_t tgxs_mem(void) {
    static size_t size, used;
    if (!size) {                                    // the image does not change while it runs
        const esp_partition_t* p = esp_ota_get_running_partition();
        const esp_partition_pos_t pos = {p->address, p->size};
        esp_image_metadata_t m;
        if (esp_image_get_metadata(&pos, &m) == ESP_OK) used = m.image_len;
        size = p->size;
    }
    return (tgxs_mem_t){heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT), heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
                        heap_caps_get_free_size(MALLOC_CAP_SPIRAM), heap_caps_get_largest_free_block(MALLOC_CAP_SPIRAM), size, used};
}

// ---- the worker: on the second core, above the idle task and below the system's own ----------------------------
static TaskHandle_t s_worker;
static void (*s_work)(void);
static int s_work_stack;

static void worker(void* arg) {
    s_work();
    ESP_LOGI(TAG, "the worker has ended; %u of %d bytes of its stack never used", (unsigned)uxTaskGetStackHighWaterMark(NULL), s_work_stack);
    s_worker = NULL;
    vTaskDelete(NULL);
}

bool tgxs_worker(void (*fn)(void), int stack) {
    if (s_work) return false;
    s_work = fn;
    s_work_stack = stack;
    if (xTaskCreatePinnedToCore(worker, "worker", stack, NULL, 5, &s_worker, 1) == pdPASS) return true;
    ESP_LOGE(TAG, "not enough memory for a worker with %d bytes of stack", stack);
    s_work = NULL;
    return false;
}

// ---- parts a user added: the profile the analyzer made, or "options?" on the console makes anew --------
static bool opt_read(uint8_t addr, uint8_t reg, uint16_t* v) {
#if DEV_I2C
    return hal_i2c_word(addr, reg, v);
#else
    return false;               // never asked: no address to try on such a board
#endif
}
static void options_use(const opt_profile_t* p) {
    const opt_entry_t* g = opt_find(p, "max17048");
    bat_gauge(g ? g->addr : 0, opt_read);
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
static void options_start(void) {
    static opt_profile_t p;
    char l[200];
    if (opt_load(&p)) {
        options_use(&p);
        opt_line(&p, DEV_ID, l, sizeof l);
        ESP_LOGI(TAG, "added parts, from the profile: %s", l + 14);
    } else ESP_LOGI(TAG, "added parts: no profile yet - 'factory options' makes one");
    tk_command("options?", options_check);
}

// ---- the dynamic side: what each built-in part does now --------------------------------------------
typedef struct { const char *name, *grade, *state; } part_t;
static part_t s_part[APP_FEATS_N > 0 ? APP_FEATS_N : 1];

static void part_set(const char* name, const char* state) {
    for (int i = 0; i < APP_FEATS_N; i++)
        if (strcmp(s_part[i].name, name) == 0) s_part[i].state = state;
}

const char* tgxs_part(const char* name) {
    for (int i = 0; i < APP_FEATS_N; i++)
        if (strcmp(s_part[i].name, name) == 0) return s_part[i].state;
    return "not built in";
}

static void parts_log(void) {
    char b[400];
    int n = snprintf(b, sizeof b, "features:");
    for (int i = 0; i < APP_FEATS_N && n < (int)sizeof b; i++)
        n += snprintf(b + n, sizeof b - n, "%s %s %s (%s)", i ? "," : "", s_part[i].name, s_part[i].state, s_part[i].grade);
    if (n < (int)sizeof b) snprintf(b + n, sizeof b - n, "; left out: %s", APP_LEFT_OUT);
    ESP_LOGI(TAG, "%s", b);
}

// The main task's stack: how much of it was never used (FreeRTOS fills it with a pattern at start). Its size is set
// from these numbers, not from an estimate.
static void stack_log(const char* when) {
    ESP_LOGI(TAG, "stack: %u of %d bytes never used (%s); free memory: %u, at least %u", (unsigned)uxTaskGetStackHighWaterMark(NULL),
             CONFIG_ESP_MAIN_TASK_STACK_SIZE, when, (unsigned)esp_get_free_heap_size(), (unsigned)esp_get_minimum_free_heap_size());
    TaskHandle_t w = s_worker;
    if (w) ESP_LOGI(TAG, "worker stack: %u of %d bytes never used", (unsigned)uxTaskGetStackHighWaterMark(w), s_work_stack);
#if APP_FEAT_SOUND
    snd_stack_log(TAG);
#endif
}

#if APP_FEAT_RTC
static void rtc_state(void) {
    char t[48];
    bool answered, good = tk_rtc_text(t, sizeof t, &answered);
    part_set("rtc", !answered ? "no answer" : good ? "ok" : "ok, not set");
}
#endif

const char* tgxs_start(void) {
    ESP_LOGI(TAG, "TGXS app: %s %s, Target-XS %s, magic %s, board %s (%s)", APP_NAME, APP_VERSION, TGXS_VERSION, TGXS_MAGIC, DEV_ID, DEV_STATUS);
    ESP_LOGI(TAG, "%s", APP_COPYRIGHT);
    ESP_LOGI(TAG, "layout: verdict %s, %d approved deviations, %d open, judged by %s", APP_ERGO_VERDICT, APP_ERGO_APPROVED, APP_ERGO_OPEN, APP_ERGO_GOVERNANCE);
    static const struct { const char *name, *grade; } feats[] = APP_FEATS;
    for (int i = 0; i < APP_FEATS_N; i++) s_part[i] = (part_t){feats[i].name, feats[i].grade, "not tried"};
    // parts of the board, not a driver's business: nothing to try
    part_set("psram", "ok");
    guard_result_t g = guard_run();
    if (!g.ok) {
        // not the board this build is for: drive nothing, say why, again and again
        for (;;) {
            ESP_LOGE(TAG, "%s %s for %s: board check failed: %s - nothing is driven", APP_NAME, APP_VERSION, DEV_ID, g.reason);
            if (guard_diag()[0]) ESP_LOGW(TAG, "panel answers: %s", guard_diag());
            stack_log("after the board check");
            tgxs_wait(5000);
        }
    }
    snprintf(s_check, sizeof s_check, "%s", g.reason);
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        // the NVS partition holds data this layout cannot read (from the app that was there before)
        ESP_LOGW(TAG, "NVS not readable (%s): nothing is kept over a restart - 'factory recal' empties it", esp_err_to_name(e));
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
    options_start();
#if APP_FEAT_BATTERY
    part_set("battery", bat_adc(DEV_BAT_ADC_GPIO, DEV_BAT_FACTOR_X1000) ? "ok" : "no answer");
#endif
    // before the touch calibration, which waits for a finger: the clock can be set meanwhile
#if APP_FEAT_RTC
    static const tk_rtc_t rtc = {rtc_regs_read, rtc_regs_write};
    tk_start(DEV_ID, TGXS_VERSION, &rtc, power);
    rtc_state();
#else
    tk_start(DEV_ID, TGXS_VERSION, NULL, power);
#endif
    bl_init();
    bl_set(0);
#if DEV_BL_GPIO_PWM
    part_set("backlight", "not readable");
    part_set("backlight_dim", "not readable");
#else
    part_set("backlight", exp ? "ok" : "no answer");     // an expander bit: the expander answered or not
#endif
#if APP_FEAT_SOUND
    snd_init();
#if DEV_SOUND_BUZZER_EXPANDER
    part_set("sound", exp ? "ok" : "no answer");
#else
    part_set("sound", "not readable");
#endif
#endif
#if APP_FEAT_LED
    led_init();
    part_set("led", "not readable");
#endif
    if (!disp_init()) {
        part_set("display", "no answer");
        parts_log();
        for (;;) {
            ESP_LOGE(TAG, "%s %s for %s: board check passed, but the display did not start", APP_NAME, APP_VERSION, DEV_ID);
            tgxs_wait(5000);
        }
    }
    part_set("display", "ok");
    s_touch = touch_init();
    part_set("touch", s_touch ? "ok" : "no answer");
    part_set("multitouch", s_touch ? "ok" : "no answer");
#if DEV_TOUCH_CALIBRATE
    if (s_touch) {
        bl_set(100);
        touch_calibrate();
        disp_fill(0, 0, DEV_DISP_W, DEV_DISP_H, 0);
        bl_set(0);
    }
#endif
#if APP_FEAT_IMU
    part_set("imu", imu_init() ? "ok" : "no answer");
#endif
#if APP_FEAT_PSRAM
    // the drivers have their internal memory now; from here on everything goes into the PSRAM first
    heap_caps_malloc_extmem_enable(0);
#endif
    bl_touched = false;
    parts_log();
    stack_log("after the board check and the start of every part");
    tgxs_mem_t mem = tgxs_mem();
    ESP_LOGI(TAG, "app: %u of %u KB of its partition; free: %u KB inside, %u KB PSRAM", (unsigned)(mem.app_used / 1024), (unsigned)(mem.app_size / 1024),
             (unsigned)(mem.free / 1024), (unsigned)(mem.psram_free / 1024));
    return s_check;
}

void tgxs_care(void) {
    static int64_t next;
    bat_tick();
    if (tgxs_ms() < next) return;
    // repeated, so that a PC that connects late (after the reset) still sees the verdict
    next = tgxs_ms() + 5000;
#if APP_FEAT_RTC
    rtc_state();
#endif
    ESP_LOGI(TAG, "%s %s status: %s, display %dx%d up, touch %s", APP_NAME, APP_VERSION, s_check, DEV_DISP_W, DEV_DISP_H, s_touch ? "yes" : "no answer");
    parts_log();
    stack_log("running");
    char t[96];
    if (s_touch) {
        touch_stats(t, sizeof t);
        ESP_LOGI(TAG, "%s", t);
    }
    if (bat_text(t, sizeof t)) ESP_LOGI(TAG, "%s", t);
    bool good = tk_local_text(t, sizeof t);
#if APP_FEAT_RTC
    ESP_LOGI(TAG, "clock %s; %s%s", t, tk_battery_text(), good ? "" : " - the clock must be set");
#else
    ESP_LOGI(TAG, "clock %s (no RTC on this board)%s", t, good ? "" : " - the clock must be set");
#endif
}

// ---- the app's few settings: NVS, apart from ours ------------------------------------------------------
#define APP_SPACE "app_" APP_NAME

static nvs_handle_t space(nvs_open_mode_t mode) {
    nvs_handle_t h = 0;
    char n[16];
    snprintf(n, sizeof n, "%.15s", APP_SPACE);
    return nvs_open(n, mode, &h) == ESP_OK ? h : 0;
}

bool tgxs_load(const char* key, void* value, size_t size) {
    nvs_handle_t h = space(NVS_READONLY);
    if (!h) return false;
    size_t n = 0;
    bool ok = nvs_get_blob(h, key, NULL, &n) == ESP_OK && n == size && nvs_get_blob(h, key, value, &n) == ESP_OK;
    nvs_close(h);
    return ok;
}

bool tgxs_save(const char* key, const void* value, size_t size) {
    nvs_handle_t h = space(NVS_READWRITE);
    if (!h) return false;
    bool ok = nvs_set_blob(h, key, value, size) == ESP_OK && nvs_commit(h) == ESP_OK;      // NVS itself skips an equal value
    nvs_close(h);
    return ok;
}
