// Target-XS - board: I2C, expander, backlight, sound, LED and the read-only sensors
// Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdio.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"
#if DEV_I2C
#include "driver/i2c_master.h"
#include "freertos/semphr.h"
#endif
#if APP_FEAT_SOUND && DEV_SOUND_DAC
#include "driver/dac_cosine.h"
#endif


// ---- I2C ------------------------------------------------------------------------------------------
#if DEV_I2C
static i2c_master_bus_handle_t s_bus;
static bool s_i2c;
static SemaphoreHandle_t s_devs;         // the list below: the app and the clock service both use the bus

bool hal_i2c_init(void) {
    if (s_i2c) return true;
    s_devs = xSemaphoreCreateMutex();
    i2c_master_bus_config_t bc = {.i2c_port = I2C_NUM_0, .sda_io_num = DEV_I2C_SDA, .scl_io_num = DEV_I2C_SCL,
                                  .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
                                  .flags.enable_internal_pullup = false};
    s_i2c = i2c_new_master_bus(&bc, &s_bus) == ESP_OK;
    return s_i2c;
}

bool hal_i2c_probe(uint8_t addr) { return s_i2c && i2c_master_probe(s_bus, addr, 50) == ESP_OK; }

static i2c_master_dev_handle_t dev_listed(uint8_t addr) {
    static uint8_t addrs[12];
    static i2c_master_dev_handle_t devs[12];
    static int n;
    for (int i = 0; i < n; i++)
        if (addrs[i] == addr) return devs[i];
    if (n == 12) return NULL;
    i2c_device_config_t dc = {.dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = addr, .scl_speed_hz = DEV_I2C_HZ};
    if (i2c_master_bus_add_device(s_bus, &dc, &devs[n]) != ESP_OK) return NULL;
    addrs[n] = addr;
    return devs[n++];
}
static i2c_master_dev_handle_t dev_for(uint8_t addr) {
    xSemaphoreTake(s_devs, portMAX_DELAY);
    i2c_master_dev_handle_t d = dev_listed(addr);
    xSemaphoreGive(s_devs);
    return d;
}

bool hal_i2c_read(uint8_t addr, uint8_t reg, uint8_t* buf, int n) {
    i2c_master_dev_handle_t d = s_i2c ? dev_for(addr) : NULL;
    return d && i2c_master_transmit_receive(d, &reg, 1, buf, n, 100) == ESP_OK;
}

bool hal_i2c_write(uint8_t addr, const uint8_t* buf, int n) {
    i2c_master_dev_handle_t d = s_i2c ? dev_for(addr) : NULL;
    return d && i2c_master_transmit(d, buf, n, 100) == ESP_OK;
}
bool hal_i2c_word(uint8_t addr, uint8_t reg, uint16_t* v) {
    uint8_t b[2];
    if (!hal_i2c_probe(addr) || !hal_i2c_read(addr, reg, b, 2)) return false;
    *v = (uint16_t)(b[0] << 8 | b[1]);
    return true;
}
bool hal_i2c_read16(uint8_t addr, uint16_t reg, uint8_t* buf, int n) {
    i2c_master_dev_handle_t d = s_i2c ? dev_for(addr) : NULL;
    uint8_t r[2] = {(uint8_t)(reg >> 8), (uint8_t)reg};
    return d && i2c_master_transmit_receive(d, r, 2, buf, n, 100) == ESP_OK;
}
#endif

// ---- the display's SPI bus, started once (board check, display and a shared touch controller use it) ----
#if DEV_DISP_SPI
#include "driver/spi_master.h"
bool hal_spi_bus(int max_transfer) {
    static bool up;
    if (up) return true;
    spi_bus_config_t bc = {.mosi_io_num = DEV_SPI_MOSI, .miso_io_num = DEV_SPI_MISO, .sclk_io_num = DEV_SPI_SCLK,
                           .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = max_transfer};
    up = spi_bus_initialize(DEV_SPI_HOST, &bc, SPI_DMA_CH_AUTO) == ESP_OK;
    return up;
}
#else
bool hal_spi_bus(int max_transfer) { (void)max_transfer; return false; }
#endif

// ---- expander -------------------------------------------------------------------------------------
#if DEV_EXP_TCA9554 || DEV_EXP_CH422G
static uint8_t s_exio;
#endif

#if DEV_EXP_TCA9554
// TCA9554: register 1 output levels, register 3 direction (1 = input). Levels first, then directions.
bool hal_exp_cold(void) {
    uint8_t c = 0;
    return hal_i2c_read(DEV_EXP_ADDR, 3, &c, 1) && c == 0xFF;       // all pins inputs: nobody has set it up
}
bool hal_exp_init(void) {
    s_exio = DEV_EXP_IDLE;
    uint8_t a[2] = {1, s_exio}, b[2] = {3, (uint8_t)~DEV_EXP_OUT_MASK};
    return hal_i2c_write(DEV_EXP_ADDR, a, 2) && hal_i2c_write(DEV_EXP_ADDR, b, 2);
}
void hal_exp_set(int bit, bool high) {
    s_exio = high ? (uint8_t)(s_exio | (1 << bit)) : (uint8_t)(s_exio & ~(1 << bit));
    uint8_t a[2] = {1, s_exio};
    hal_i2c_write(DEV_EXP_ADDR, a, 2);
}
#elif DEV_EXP_CH422G
// CH422G: its "registers" are I2C addresses. 0x24 system (bit 0: EXIO0-7 are outputs), 0x38 EXIO levels.
// The open-drain register (0x23, OD0-OD3 = DO0/DO1 of the 4.3B) is never written.
static bool ch422g_io(void) { uint8_t v = s_exio; return hal_i2c_write(0x38, &v, 1); }
bool hal_exp_init(void) {
    s_exio = DEV_EXP_IDLE;
    uint8_t sys = 0x01;
    return hal_i2c_write(0x24, &sys, 1) && ch422g_io();
}
void hal_exp_set(int bit, bool high) {
    s_exio = high ? (uint8_t)(s_exio | (1 << bit)) : (uint8_t)(s_exio & ~(1 << bit));
    ch422g_io();
}
#else
bool hal_exp_init(void) { return true; }
void hal_exp_set(int bit, bool high) { (void)bit; (void)high; }
#endif

// ---- backlight ------------------------------------------------------------------------------------
void bl_init(void) {
#if DEV_BL_GPIO_PWM
    ledc_timer_config_t tc = {.speed_mode = LEDC_LOW_SPEED_MODE, .duty_resolution = LEDC_TIMER_10_BIT,
                              .timer_num = LEDC_TIMER_0, .freq_hz = 5000, .clk_cfg = LEDC_AUTO_CLK};
    ledc_timer_config(&tc);
    ledc_channel_config_t cc = {.gpio_num = DEV_BL_PIN, .speed_mode = LEDC_LOW_SPEED_MODE, .channel = LEDC_CHANNEL_0,
                                .timer_sel = LEDC_TIMER_0, .duty = 0, .flags.output_invert = DEV_BL_ACTIVE_HIGH ? 0 : 1};
    ledc_channel_config(&cc);
#endif
}

void bl_set(int percent) {
    if (percent < 0) percent = 0;
    if (percent > 100) percent = 100;
#if DEV_BL_GPIO_PWM
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, (uint32_t)(percent * 1023 / 100));
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
#else
    hal_exp_set(DEV_BL_EXP_BIT, DEV_BL_ACTIVE_HIGH ? percent > 0 : percent == 0);
#endif
}

bool bl_dimmable(void) { return DEV_BL_GPIO_PWM; }

// ---- sound (built in only where the board has it) ------------------------------------------------
#if APP_FEAT_SOUND
#if DEV_SOUND_DAC
static void amp(bool on) { gpio_set_level(DEV_SOUND_AMP_PIN, DEV_SOUND_AMP_ACTIVE_LOW ? !on : on); }
#endif

void snd_init(void) {
#if DEV_SOUND_DAC
    gpio_config_t c = {.pin_bit_mask = 1ULL << DEV_SOUND_AMP_PIN, .mode = GPIO_MODE_OUTPUT};
    gpio_set_level(DEV_SOUND_AMP_PIN, DEV_SOUND_AMP_ACTIVE_LOW ? 1 : 0);    // amplifier off first
    gpio_config(&c);
    amp(false);
#endif
}

bool snd_default_on(void) { return DEV_SOUND_DEFAULT_ON; }

void snd_beep(int ms) {
#if DEV_SOUND_BUZZER_EXPANDER
    hal_exp_set(DEV_SOUND_EXP_BIT, true);
    vTaskDelay(pdMS_TO_TICKS(ms));
    hal_exp_set(DEV_SOUND_EXP_BIT, false);
#elif DEV_SOUND_DAC
    dac_cosine_handle_t h;
    dac_cosine_config_t cfg = {.chan_id = DEV_SOUND_DAC_GPIO == 25 ? DAC_CHAN_0 : DAC_CHAN_1, .freq_hz = 2000,
                               .clk_src = DAC_COSINE_CLK_SRC_DEFAULT, .offset = 0, .phase = DAC_COSINE_PHASE_0,
                               .atten = DAC_COSINE_ATTEN_DB_6, .flags.force_set_freq = false};
    if (dac_cosine_new_channel(&cfg, &h) != ESP_OK) return;
    amp(true);
    dac_cosine_start(h);
    vTaskDelay(pdMS_TO_TICKS(ms));
    dac_cosine_stop(h);
    amp(false);
    dac_cosine_del_channel(h);
#endif
}
#endif

// ---- LED (built in only where the board has one) ---------------------------------------------------
#if APP_FEAT_LED
void led_init(void) {
    gpio_config_t c = {.pin_bit_mask = (1ULL << DEV_LED_R) | (1ULL << DEV_LED_G) | (1ULL << DEV_LED_B), .mode = GPIO_MODE_OUTPUT};
    gpio_config(&c);
    led_set(0, 0, 0);
}

void led_set(int r, int g, int b) {
    gpio_set_level(DEV_LED_R, DEV_LED_ACTIVE_LOW ? !r : r);
    gpio_set_level(DEV_LED_G, DEV_LED_ACTIVE_LOW ? !g : g);
    gpio_set_level(DEV_LED_B, DEV_LED_ACTIVE_LOW ? !b : b);
}
#endif

// ---- sensors, read only (built in only where the board has them) -----------------------------------
#if APP_FEAT_IMU
static uint8_t s_imu;
bool imu_init(void) {
    static const uint8_t addrs[] = DEV_QMI8658_ADDRS;
    for (unsigned i = 0; i < sizeof addrs; i++) {
        uint8_t who = 0;
        if (hal_i2c_read(addrs[i], 0x00, &who, 1) && who == 0x05) {
            // the accelerometer only: auto-increment, +-4 g at about 21 Hz, gyroscope off
            uint8_t c1[2] = {0x02, 0x40}, c2[2] = {0x03, 0x1D}, c7[2] = {0x08, 0x01};
            hal_i2c_write(addrs[i], c1, 2);
            hal_i2c_write(addrs[i], c2, 2);
            hal_i2c_write(addrs[i], c7, 2);
            s_imu = addrs[i];
            return true;
        }
    }
    return false;
}
bool imu_read(float* x, float* y, float* z) {
    uint8_t b[6];
    if (!s_imu || !hal_i2c_read(s_imu, 0x35, b, 6)) return false;
    *x = (int16_t)(b[0] | b[1] << 8) / 8192.0f;
    *y = (int16_t)(b[2] | b[3] << 8) / 8192.0f;
    *z = (int16_t)(b[4] | b[5] << 8) / 8192.0f;
    return true;
}
#endif

#if APP_FEAT_RTC
bool rtc_regs_read(uint8_t reg, uint8_t* buf, int n) { return hal_i2c_read(DEV_PCF85063_ADDR, reg, buf, n); }
bool rtc_regs_write(const uint8_t* buf, int n) { return hal_i2c_write(DEV_PCF85063_ADDR, buf, n); }
#endif
