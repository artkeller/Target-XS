// Target-XS - the board's lithium battery: voltage, and where it is going
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "battery.h"
#include <stdio.h>
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_timer.h"

#define NONE_MV 2500            // no lithium cell is this low and alive

static const char* TAG = "battery";
static adc_oneshot_unit_handle_t s_unit;
static adc_cali_handle_t s_cali;
static adc_channel_t s_chan;
static int s_factor;
static volatile uint8_t s_gauge;
static bat_read16_t s_read;
static tr_t s_trend;
static float s_sum;
static int s_count, s_mv = -1, s_soc = -1, s_rate;
static int64_t s_next, s_step;

bool bat_adc(int gpio, int factor_x1000) {
    adc_unit_t unit;
    if (adc_oneshot_io_to_channel(gpio, &unit, &s_chan) != ESP_OK) return false;
    adc_oneshot_unit_init_cfg_t uc = {.unit_id = unit};
    adc_oneshot_chan_cfg_t cc = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT};
    if (adc_oneshot_new_unit(&uc, &s_unit) != ESP_OK || adc_oneshot_config_channel(s_unit, s_chan, &cc) != ESP_OK) return false;
#if ADC_CALI_SCHEME_CURVE_FITTING_SUPPORTED
    adc_cali_curve_fitting_config_t k = {.unit_id = unit, .chan = s_chan, .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT};
    esp_err_t e = adc_cali_create_scheme_curve_fitting(&k, &s_cali);
#else
    adc_cali_line_fitting_config_t k = {.unit_id = unit, .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT};
    esp_err_t e = adc_cali_create_scheme_line_fitting(&k, &s_cali);
#endif
    if (e != ESP_OK) { ESP_LOGW(TAG, "the chip has no ADC calibration (%s): no voltage", esp_err_to_name(e)); return false; }
    s_factor = factor_x1000;
    return true;
}

void bat_gauge(uint8_t addr, bat_read16_t read) {
    if (addr == s_gauge) return;
    s_read = read;
    s_gauge = addr;
    s_mv = s_soc = -1;
    s_trend.n = s_count = 0;            // another source, another curve
    s_sum = 0;
}

static bool from_gauge(int* mv) {
    uint16_t v, soc, rate;
    uint8_t a = s_gauge;
    if (!a || !s_read(a, 0x02, &v) || !s_read(a, 0x04, &soc) || !s_read(a, 0x16, &rate)) return false;
    *mv = max17048_mv(v);
    s_soc = max17048_soc(soc);
    s_rate = max17048_rate(rate);
    return true;
}

static bool from_adc(int* mv) {
    if (!s_factor) return false;
    int sum = 0;
    for (int i = 0; i < 32; i++) {
        int raw, m;
        if (adc_oneshot_read(s_unit, s_chan, &raw) != ESP_OK || adc_cali_raw_to_voltage(s_cali, raw, &m) != ESP_OK) return false;
        sum += m;
    }
    *mv = (int)((int64_t)sum * s_factor / 32000);
    return true;
}

void bat_tick(void) {
    int64_t now = esp_timer_get_time();
    if (now < s_next) return;
    s_next = now + 500000;
    int mv;
    if (!from_gauge(&mv)) {
        s_soc = -1;                     // a gauge without a battery is silent
        if (!from_adc(&mv)) { s_mv = -1; return; }
    }
    if (mv < NONE_MV) { s_mv = 0; s_trend.n = s_count = 0; s_sum = 0; return; }
    s_mv = s_mv > 0 ? (3 * s_mv + mv + 2) / 4 : mv;
    s_sum += mv;
    s_count++;
    if (now >= s_step) {
        s_step = now + TR_STEP_S * 1000000LL;
        tr_add(&s_trend, s_sum / s_count);
        s_sum = 0;
        s_count = 0;
    }
}

bool bat_text(char* out, int n) {
    static const char* const W[] = {"measuring", "steady", "charging", "discharging"};
    int mv = s_mv, soc = s_soc, rate = s_rate;
    if (mv < 0) return false;
    if (mv == 0) { snprintf(out, n, "BAT not connected"); return true; }
    int cv = (mv + 5) / 10;
    if (soc >= 0) {
        int a = rate < 0 ? -rate : rate;
        snprintf(out, n, "BAT %d.%02d V %d%% %c%d.%d%%/h", cv / 100, cv % 100, soc, rate < 0 ? '-' : '+', a / 10, a % 10);
        return true;
    }
    float slope, blur;
    trend_t t = tr_judge(&s_trend, &slope, &blur);
    int k = snprintf(out, n, "BAT %d.%02d V %s", cv / 100, cv % 100, W[t]);
    // the time left only where the curve of a lithium cell goes down for good: below 3.7 V, to 3.3 V
    if (t == TR_FALLING && mv < 3700 && mv > 3300 && k > 0 && k < n) snprintf(out + k, n - k, " ~%d h", (int)((mv - 3300) / -slope + 0.5f));
    return true;
}
