// Target-XS - board: sound - patterns, played by a task so that nobody waits for them
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "hal.h"

#if APP_FEAT_SOUND
#include "driver/gpio.h"
#if DEV_SOUND_DAC
#include "driver/dac_cosine.h"
#endif

#define STEPS 64
#define SOUND_STACK 3072    // boards/esp32/app/stacks.yaml
static snd_step_t s_next[STEPS];            // the pattern to play next
static int s_next_n;
static bool s_playing;
static SemaphoreHandle_t s_lock;            // around the three above
static TaskHandle_t s_task;

void snd_stack_log(const char* tag) {
    if (s_task) ESP_LOGI(tag, "sound stack: %u of %d bytes never used", (unsigned)uxTaskGetStackHighWaterMark(s_task), SOUND_STACK);
}

bool snd_default_on(void) { return DEV_SOUND_DEFAULT_ON; }

#if DEV_SOUND_DAC
static dac_cosine_handle_t s_dac;
static void amp(bool on) {
#if DEV_SOUND_AMP_PIN >= 0                      // else the amplifier has no switch
    gpio_set_level(DEV_SOUND_AMP_PIN, DEV_SOUND_AMP_ACTIVE_LOW ? !on : on);
#else
    (void)on;
#endif
}

static void tone_open(void) {
    dac_cosine_config_t cfg = {.chan_id = DEV_SOUND_DAC_GPIO == 25 ? DAC_CHAN_0 : DAC_CHAN_1, .freq_hz = 2000,
                               .clk_src = DAC_COSINE_CLK_SRC_DEFAULT, .offset = 0, .phase = DAC_COSINE_PHASE_0,
                               .atten = DAC_COSINE_ATTEN_DB_6, .flags.force_set_freq = false};
    if (dac_cosine_new_channel(&cfg, &s_dac) != ESP_OK) s_dac = NULL;
    amp(s_dac != NULL);
}
static void tone(bool on) {
    if (!s_dac) return;
    if (on) dac_cosine_start(s_dac);
    else dac_cosine_stop(s_dac);
}
static void tone_close(void) {
    amp(false);
    if (s_dac) dac_cosine_del_channel(s_dac);
    s_dac = NULL;
}
#else
static void tone_open(void) {}
static void tone(bool on) { hal_exp_set(DEV_SOUND_EXP_BIT, on); }
static void tone_close(void) {}
#endif

// wait, but not longer than until an urgent pattern cuts in; true: it did
static bool cut_in(int ms) { return ms > 0 && ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(ms)) > 0; }

static bool play(const snd_step_t* p) {
    if (p->on_ms) {
        int f = p->flutter_ms ? (p->flutter_ms < DEV_SOUND_MIN_STEP_MS ? DEV_SOUND_MIN_STEP_MS : p->flutter_ms) : 0;
        bool on = true, cut = false;
        tone(true);
        for (int left = p->on_ms; left > 0 && !cut;) {
            int k = f && f < left ? f : left;
            cut = cut_in(k);
            left -= k;
            if (left > 0 && !cut) tone(on = !on);
        }
        if (on) tone(false);
        if (cut) return true;
    }
    return cut_in(p->off_ms);
}

static void sound_task(void* arg) {
    static snd_step_t now[STEPS];
    for (;;) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        for (;;) {
            xSemaphoreTake(s_lock, portMAX_DELAY);
            int n = s_next_n;
            memcpy(now, s_next, n * sizeof now[0]);
            s_next_n = 0;
            s_playing = n > 0;
            ulTaskNotifyTake(pdTRUE, 0);        // the call for this pattern is answered; the next one cuts in
            xSemaphoreGive(s_lock);
            if (!n) break;
            tone_open();
            for (int i = 0; i < n && !play(&now[i]); i++) {}
            tone_close();
        }
    }
}

void snd_init(void) {
#if DEV_SOUND_DAC && DEV_SOUND_AMP_PIN >= 0
    gpio_config_t c = {.pin_bit_mask = 1ULL << DEV_SOUND_AMP_PIN, .mode = GPIO_MODE_OUTPUT};
    gpio_set_level(DEV_SOUND_AMP_PIN, DEV_SOUND_AMP_ACTIVE_LOW ? 1 : 0);    // amplifier off first
    gpio_config(&c);
    amp(false);
#endif
    s_lock = xSemaphoreCreateMutex();
    if (xTaskCreate(sound_task, "sound", SOUND_STACK, NULL, 6, &s_task) != pdPASS) ESP_LOGE("sound", "not enough memory for the sound task");
}

bool snd_pattern(const snd_step_t* steps, int n, bool urgent) {
    if (!s_task || n < 1) return false;
    if (n > STEPS) n = STEPS;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    bool take = urgent || (!s_playing && !s_next_n);
    if (take) {
        memcpy(s_next, steps, n * sizeof steps[0]);
        s_next_n = n;
        xTaskNotifyGive(s_task);
    }
    xSemaphoreGive(s_lock);
    return take;
}

void snd_beep(int ms) {
    snd_step_t one = {(uint16_t)ms, 0, 0};
    snd_pattern(&one, 1, false);
}
#endif
