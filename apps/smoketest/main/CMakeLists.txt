# Target-XS - Smoketest app, main component
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "main.c" "guard.c" "hal.c" "disp.c" "touch.c" "font8x16.c"
                       INCLUDE_DIRS "." "${TGXS_GEN}"
                       REQUIRES devguard driver esp_lcd nvs_flash esp_psram spi_flash esp_driver_gpio esp_driver_spi esp_driver_i2c esp_driver_ledc)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers)
