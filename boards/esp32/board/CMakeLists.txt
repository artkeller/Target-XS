# Target-XS - board: the start and the drivers of a board, built for one app on one board (TGXS_GEN)
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "start.c" "ring.c" "sound.c" "guard.c" "hal.c" "doze.c" "disp.c" "touch.c" "touch_cal.c" "cal_screen.c" "font8x16.c"
                       INCLUDE_DIRS "include" "${TGXS_GEN}"
                       PRIV_INCLUDE_DIRS "."
                       REQUIRES timekeep battery
                       PRIV_REQUIRES devguard options driver esp_driver_usb_serial_jtag esp_driver_uart app_update bootloader_support esp_partition esp_lcd nvs_flash esp_psram spi_flash esp_timer esp_driver_gpio esp_driver_spi esp_driver_i2c esp_driver_ledc)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers)
