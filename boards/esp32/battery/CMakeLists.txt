# Target-XS - battery: the lithium battery, by an input of the board or by a gauge
# Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "battery.c" INCLUDE_DIRS "include" REQUIRES esp_adc esp_timer log)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
