# Target-XS - devguard: recognise a board from its device-file guard, shared by the Smoketest app and the analyzer
# Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
set(req esp_driver_gpio esp_driver_spi esp_driver_i2c log)
if(NOT CONFIG_APP_BUILD_TYPE_PURE_RAM_APP)
    list(APPEND req spi_flash esp_psram)
endif()
idf_component_register(SRCS "devguard.c" INCLUDE_DIRS "include" REQUIRES ${req})
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
