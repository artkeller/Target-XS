// Target-XS - the clock of a board: holds UTC, shows local time, takes the time from a PC
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "timekeep.h"
#include <stdio.h>
#include <string.h>
#include <sys/time.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "localtime.h"
#include "nvs.h"
#include "pcf85063.h"
#include "timelink.h"
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#else
#include "driver/uart.h"
#include "hal/uart_ll.h"
#include "driver/uart_vfs.h"
#endif

#define TASK_STACK 5120         // the clock line reports what was never used of it
#define NVS_SPACE "tgxs_time"

typedef struct {
    char zone[TZ_NAME_MAX];     // "" as long as no PC has named one
    char rule[TZ_RULE_MAX];
    char iana[8];
    uint8_t fixed;
} zone_t;

static const char* TAG = "clock";
static const char *s_board, *s_app;
static const tk_rtc_t* s_rtc;
static zone_t s_zone;
static bool s_kept, s_have;     // the zone is in NVS; the chip's own clock is set
static cell_t s_cell;
static int64_t s_off = -1;       // seconds the clock went on without this service before this start
static tk_power_t s_power;
static int s_was = -1;          // the offset (minutes, + 10000) the RTC held at the start, or -1
static SemaphoreHandle_t s_lock;
static const char* s_cmd;
static void (*s_fn)(void);

static void lock(void) { xSemaphoreTake(s_lock, portMAX_DELAY); }
static void unlock(void) { xSemaphoreGive(s_lock); }

// ---- the zone ------------------------------------------------------------------------------------------
// The board's own database counts, unless the PC's is newer and the board's does not list the zone's changes.
static bool offset_at(int64_t utc, int* min) {
    if (!s_zone.zone[0]) return false;
    if ((strcmp(s_zone.iana, TZ_IANA) <= 0 || tz_has_list(s_zone.zone)) && tz_offset(s_zone.zone, utc, min)) return true;
    return tz_rule_offset(s_zone.rule, utc, min);
}

static void zone_load(void) {
    nvs_handle_t h;
    size_t n = sizeof s_zone;
    if (nvs_open(NVS_SPACE, NVS_READONLY, &h) != ESP_OK) return;
    zone_t z;
    if (nvs_get_blob(h, "zone", &z, &n) == ESP_OK && n == sizeof z) {
        z.zone[sizeof z.zone - 1] = z.rule[sizeof z.rule - 1] = z.iana[sizeof z.iana - 1] = 0;
        s_zone = z;
        s_kept = true;
    }
    nvs_close(h);
}

static bool zone_save(void) {
    nvs_handle_t h;
    if (nvs_open(NVS_SPACE, NVS_READWRITE, &h) != ESP_OK) return false;
    bool ok = nvs_set_blob(h, "zone", &s_zone, sizeof s_zone) == ESP_OK && nvs_commit(h) == ESP_OK;
    nvs_close(h);
    return ok;
}

static void cell_load(void) {
    nvs_handle_t h;
    size_t n = sizeof s_cell;
    if (nvs_open(NVS_SPACE, NVS_READONLY, &h) != ESP_OK) return;
    if (nvs_get_blob(h, "cell", &s_cell, &n) != ESP_OK || n != sizeof s_cell) memset(&s_cell, 0, sizeof s_cell);
    nvs_close(h);
}

static void cell_save(void) {
    nvs_handle_t h;
    if (nvs_open(NVS_SPACE, NVS_READWRITE, &h) != ESP_OK) return;
    if (nvs_set_blob(h, "cell", &s_cell, sizeof s_cell) == ESP_OK) nvs_commit(h);
    nvs_close(h);
}

// ---- the RTC and the chip's own clock ------------------------------------------------------------------
static const char* rtc_state(int64_t* raw, int64_t* utc, int* off) {
    uint8_t b[PCF_LEN];
    *raw = *utc = 0;
    if (!s_rtc) return "none";
    if (!s_rtc->read(PCF_REG, b, PCF_LEN)) return "no_answer";
    switch (pcf_decode(b, raw, utc, off)) {
        case PCF_STOPPED: return "stopped";
        case PCF_FOREIGN: return "foreign";
        case PCF_LOCAL: return "local";
        default: return *utc < TZ_SINCE ? "old" : "ok";
    }
}

static bool rtc_write(int64_t utc) {
    uint8_t w[1 + PCF_LEN], b[PCF_LEN];
    int64_t raw, back;
    int off;
    pcf_encode(utc, w);
    return s_rtc->write(w, sizeof w) && s_rtc->read(PCF_REG, b, PCF_LEN) && pcf_decode(b, &raw, &back, &off) == PCF_OK &&
           back >= utc && back <= utc + 2;
}

static void stamp(void) {
    int64_t raw, utc;
    int off;
    uint8_t w[1 + CELL_LEN];
    if (strcmp(rtc_state(&raw, &utc, &off), "ok") != 0) return;
    cell_stamp(utc, w);
    s_rtc->write(w, sizeof w);
}

cell_state_t tk_battery(void) { return s_rtc ? (cell_state_t)s_cell.cell : CELL_UNKNOWN; }

const char* tk_battery_text(void) {
    static const char* const T[] = {"RTC battery not judged yet", "RTC battery ok", "RTC battery missing or empty"};
    return T[tk_battery()];
}

static void clock_set(int64_t utc) {
    struct timeval tv = {.tv_sec = (time_t)utc};
    settimeofday(&tv, NULL);
    s_have = true;
}

// asleep the chip counts the time with an oscillator that is not a clock: the RTC knows better
void tk_again(void) {
    int64_t raw, utc;
    int off = 0;
    if (!s_rtc) return;
    lock();
    if (strcmp(rtc_state(&raw, &utc, &off), "ok") == 0) clock_set(utc);
    unlock();
}

int64_t tk_now(void) { return s_have ? (int64_t)time(NULL) : 0; }

const char* tk_zone(void) { return s_zone.zone; }

bool tk_local(tk_time_t* t) {
    int64_t now = tk_now();
    int off = 0;
    memset(t, 0, sizeof *t);
    if (!now) return false;
    lock();
    if (!offset_at(now, &off)) off = 0;
    unlock();
    tk_split(now, off, t);
    return true;
}

bool tk_local_text(char* out, int n) {
    int64_t t = tk_now();
    if (!t) { snprintf(out, n, "--:--:-- factory settime"); return false; }
    int off = 0;
    lock();
    bool z = offset_at(t, &off);
    unlock();
    tl_local(t, z, off, out, n);
    return true;
}

bool tk_rtc_text(char* out, int n, bool* answered) {
    int64_t raw, utc;
    int off = 0;
    lock();
    const char* st = rtc_state(&raw, &utc, &off);
    bool ok = strcmp(st, "ok") == 0, z = ok && offset_at(utc, &off);
    unlock();
    *answered = strcmp(st, "no_answer") != 0;
    if (ok) tl_local(utc, z, off, out, n);
    else if (strcmp(st, "foreign") == 0) {
        tl_local(raw, false, 0, out, n);
        char* u = strstr(out, "UTC");
        if (u) snprintf(u, n - (u - out), "zone?");
    } else snprintf(out, n, "--:--:-- factory settime");
    return ok;
}

// ---- the lines for the PC ------------------------------------------------------------------------------
static void say_clock(void) {
    int64_t raw, utc;
    int off = 0;
    char was[12] = "-";
    lock();
    const char* st = rtc_state(&raw, &utc, &off);
    if (s_was >= 0) snprintf(was, sizeof was, "%+d", s_was - 10000);
    printf("TGXS clock: board=%s app=%s rtc=%s raw=%lld utc=%lld zone=%s fixed=%d kept=%d iana=%s was=%s battery=%s off=%lld stack=%u\n", s_board, s_app,
           st, (long long)raw, (long long)tk_now(), s_zone.zone[0] ? s_zone.zone : "-", s_zone.fixed, s_kept, TZ_IANA, was,
           !s_rtc ? "-" : s_cell.cell == CELL_OK ? "ok" : s_cell.cell == CELL_BAD ? "missing" : "unknown", (long long)s_off,
           (unsigned)uxTaskGetStackHighWaterMark(NULL));
    unlock();
}

static void take(const tl_cmd_t* c) {
    lock();
    clock_set(c->utc);                                  // first: the line was sent when this second began
    const char* rtc = !s_rtc ? "none" : rtc_write(c->utc) ? "set" : "no_answer";
    if (strcmp(rtc, "set") == 0) {
        cell_t old = s_cell;
        s_cell.was_set = 1;
        s_cell.armed = s_power != TK_POWER_UNKNOWN;
        stamp();
        if (memcmp(&old, &s_cell, sizeof old) != 0) cell_save();
    }
    if (c->mode != TL_PC || !s_zone.fixed || !s_zone.zone[0]) {
        zone_t z = {.fixed = c->mode == TL_FIX};
        strcpy(z.zone, c->zone);
        strcpy(z.rule, c->rule);
        strcpy(z.iana, c->iana);
        if (!s_kept || memcmp(&z, &s_zone, sizeof z) != 0) {        // flash is written only when something changed
            s_zone = z;
            s_kept = zone_save();
        }
    }
    int off = 0;
    bool z = offset_at(c->utc, &off);
    char t[40];
    tl_local(c->utc, z, off, t, sizeof t);
    t[10] = 'T';
    memmove(t + 19, t + 20, strlen(t + 20) + 1);        // no blanks in a value
    printf("TGXS settime: ok rtc=%s utc=%lld zone=%s fixed=%d kept=%d local=%s\n", rtc, (long long)c->utc, s_zone.zone, s_zone.fixed, s_kept, t);
    unlock();
}

static void console_init(void) {
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    usb_serial_jtag_driver_config_t c = {.rx_buffer_size = 512, .tx_buffer_size = 1024};
    usb_serial_jtag_driver_install(&c);
    usb_serial_jtag_vfs_use_driver();
#else
    // What the PC sent before now is dropped, so that the first word it hears is a whole one. (A character in the first
    // seconds makes the EMULATOR hang here until its watchdog strikes: its fault, see tests/stress_start.py)
    uart_dev_t* hw = UART_LL_GET_HW(UART_NUM_0);
    uart_ll_disable_intr_mask(hw, UART_LL_INTR_MASK);
    uart_ll_rxfifo_rst(hw);
    uart_ll_clr_intsts_mask(hw, UART_LL_INTR_MASK);
    uart_driver_install(UART_NUM_0, 512, 0, 0, NULL, 0);
    uart_vfs_dev_use_driver(UART_NUM_0);
#endif
}

static void task(void* arg) {
    static char line[TL_LINE_MAX];
    static tl_cmd_t cmd;
    int len = 0;
    TickType_t t = xTaskGetTickCount();
    say_clock();                                        // from here: its line names the stack of this task
    for (;;) {
        char c;
        if (xTaskGetTickCount() - t >= pdMS_TO_TICKS(CELL_STAMP_S * 1000)) {
            t = xTaskGetTickCount();
            lock();
            stamp();
            unlock();
        }
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
        if (usb_serial_jtag_read_bytes(&c, 1, pdMS_TO_TICKS(1000)) != 1) continue;
#else
        if (uart_read_bytes(UART_NUM_0, &c, 1, pdMS_TO_TICKS(1000)) != 1) continue;
#endif
        if (c != '\n' && c != '\r') {
            if (len < (int)sizeof line) line[len++] = c;            // a longer line is dropped at its end
            continue;
        }
        if (len > 0 && len < (int)sizeof line) {
            line[len] = 0;
            tl_parse(line, &cmd);
            if (s_cmd && strcmp(line, s_cmd) == 0) s_fn();
            else if (cmd.kind == TL_ASK) say_clock();
            else if (cmd.kind == TL_SET) take(&cmd);
            else if (cmd.kind == TL_BAD) printf("TGXS settime: refused: %s\n", cmd.why);
        }
        len = 0;
    }
}

void tk_command(const char* line, void (*fn)(void)) {
    s_fn = fn;
    s_cmd = line;
}

void tk_start(const char* board, const char* app, const tk_rtc_t* rtc, tk_power_t power) {
    s_board = board;
    s_app = app;
    s_rtc = rtc;
    s_power = power;
    s_lock = xSemaphoreCreateMutex();
    zone_load();
    cell_load();
    int64_t raw, utc;
    int off = 0;
    const char* st = rtc_state(&raw, &utc, &off);
    if (rtc) {
        uint8_t a[CELL_LEN];
        bool runs = strcmp(st, "ok") == 0 || strcmp(st, "local") == 0;
        if (runs && rtc->read(CELL_REG, a, CELL_LEN)) s_off = cell_gap(a, utc);
        if (cell_judge(&s_cell, strcmp(st, "stopped") == 0, runs, s_off, power)) cell_save();
        ESP_LOGI(TAG, "%s", tk_battery_text());
    }
    if (strcmp(st, "local") == 0) {
        // set to local time by an earlier release: the same moment, as UTC
        bool ok = rtc_write(utc);
        ESP_LOGI(TAG, "the RTC held local time (%+d min): %s", off, ok ? "now UTC" : "could not be rewritten");
        if (ok) { s_was = off + 10000; st = utc < TZ_SINCE ? "old" : "ok"; }
    }
    if (strcmp(st, "ok") == 0) clock_set(utc);
    else ESP_LOGW(TAG, "this board has no time: set it from a PC with 'factory settime'");
    stamp();
    console_init();
    xTaskCreate(task, "clock", TASK_STACK, NULL, 2, NULL);
}
