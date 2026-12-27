# Target-XS - board analyzer, main component
# Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "main.c"
                       INCLUDE_DIRS "." "${TGXS_GEN}"
                       REQUIRES devguard timekeep options nvs_flash)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
