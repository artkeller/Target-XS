// Target-XS - board: asleep for a moment - light sleep, and what ends it
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The chip sleeps a quarter of a second at a time, then looks at touch, motion sensor and BOOT key (idle.c does). Where a pin
// tells at once - the touch controller's interrupt line, the BOOT key - it wakes the chip by itself. So a line that stays
// silent on some board costs a quarter of a second, not the way back.
#include <stdio.h>
#include "driver/gpio.h"
#include "esp_sleep.h"
#include "hal.h"
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"
#else
#include "driver/uart.h"
#endif

static bool s_dark;                             // the display sleeps: its lines are free

// Nothing else drives the key's pin, or what drives it sleeps (on some boards it is a data line of the display)
static bool boot_ready(void) {
    static bool set;
    if (DEV_BOOT_SHARED && !s_dark) return set = false;
    if (!set) {
        gpio_config_t g = {.pin_bit_mask = 1ULL << DEV_BOOT_GPIO, .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE};
        set = gpio_config(&g) == ESP_OK;
        esp_rom_delay_us(20);
    }
    return set;
}

bool boot_pressed(void) { return boot_ready() && gpio_get_level(DEV_BOOT_GPIO) == 0; }

void doze_begin(void) {
    bl_set(0);
    tgxs_wait(10);
#if DEV_BL_GPIO_PWM
    gpio_hold_en(DEV_BL_PIN);                   // dark, whatever the clocks of the light do meanwhile
#endif
    disp_sleep();
    s_dark = true;
}

bool doze_end(void) {
    boot_ready();                               // after a display that took the pin back it is set up anew
    s_dark = false;
    bool ok = disp_wake();
    tk_again();
#if DEV_BL_GPIO_PWM
    gpio_hold_dis(DEV_BL_PIN);
#endif
    return ok;
}

// the other level than now wakes; a line that rests high and one that rests low are both right
#if defined(DEV_TOUCH_INT) && DEV_TOUCH_INT >= 0
#define TOUCH_TELLS 1
#endif
#if TOUCH_TELLS
static void watch(int pin) { gpio_wakeup_enable(pin, gpio_get_level(pin) ? GPIO_INTR_LOW_LEVEL : GPIO_INTR_HIGH_LEVEL); }
#endif

bool doze(int ms, bool touch, bool boot) {
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    // a PC at the chip's own USB: asleep it would lose the board. Dark is enough there, a cable brings the current
    if (usb_serial_jtag_is_connected()) {
        tgxs_wait(ms < 50 ? ms : 50);
        return false;
    }
#endif
    fflush(stdout);
    esp_sleep_enable_timer_wakeup((uint64_t)ms * 1000);
#if TOUCH_TELLS
    if (touch) watch(DEV_TOUCH_INT);
#endif
    boot = boot && boot_ready();
    if (boot) gpio_wakeup_enable(DEV_BOOT_GPIO, GPIO_INTR_LOW_LEVEL);
    esp_sleep_enable_gpio_wakeup();
#if !CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    uart_set_wakeup_threshold(UART_NUM_0, 3);   // the PC speaks: factory settime, factory log
    esp_sleep_enable_uart_wakeup(UART_NUM_0);
#endif
    esp_light_sleep_start();
    bool pc = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_UART;
#if TOUCH_TELLS
    if (touch) gpio_wakeup_disable(DEV_TOUCH_INT);
#endif
    if (boot) gpio_wakeup_disable(DEV_BOOT_GPIO);
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);
    tgxs_wait(10);                              // the other tasks have their turn, the watchdog sees that all is well
    return pc;
}
