# Target-XS - test app, main component
# Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
idf_component_register(SRCS "main.c" INCLUDE_DIRS "${GEN}" REQUIRES timekeep options battery nvs_flash esp_timer)
