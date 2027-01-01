# Target-XS - the look program, main component; the fingerprint is the analyzer's
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20261231 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "main.c" "panel.c" "nocache.c" "../../analyzer/main/fingerprint.c"
                       INCLUDE_DIRS "." "../../analyzer/main" "${TGXS_GEN}"
                       REQUIRES devguard esp_driver_gpio esp_driver_spi esp_driver_uart efuse)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers)
# the driver is linked after this component: keep the three functions for it
target_link_libraries(${COMPONENT_LIB} INTERFACE "-u esp_cache_get_alignment" "-u esp_cache_msync" "-u spi_flash_cache_enabled")
