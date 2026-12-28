# Target-XS - timekeep: the clock of a board and the time zone database
# Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "timekeep.c" "timelink.c" "localtime.c" "tz.c" "tz_data.c"
                       INCLUDE_DIRS "include"
                       REQUIRES nvs_flash esp_driver_uart esp_driver_usb_serial_jtag vfs log)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers)
