# Target-XS - board analyzer, main component
# Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "main.c" "fingerprint.c"
                       INCLUDE_DIRS "." "${TGXS_GEN}"
                       REQUIRES devguard timekeep options nvs_flash esp_driver_gpio spi_flash esp_psram efuse)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
