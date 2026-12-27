# Target-XS - devguard: recognise a board from its device-file guard, shared by the Smoketest app and the analyzer
# Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "devguard.c"
                       INCLUDE_DIRS "include"
                       REQUIRES esp_driver_gpio esp_driver_spi esp_driver_i2c spi_flash esp_psram log)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
