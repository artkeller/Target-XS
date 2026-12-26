# Target-XS - board analyzer, main component
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "main.c"
                       INCLUDE_DIRS "." "${TGXS_GEN}"
                       REQUIRES devguard esp_driver_uart esp_driver_usb_serial_jtag vfs)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
