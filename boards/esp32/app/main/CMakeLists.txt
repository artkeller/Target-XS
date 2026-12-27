# Target-XS - the app's own sources: every .c in its main/
# Version: P1V1R9 | Magic: TGXS-P1V1R9-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
set(src "")
if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    file(GLOB src CONFIGURE_DEPENDS "${TGXS_APP_DIR}/main/*.c")
endif()
set(req board timekeep battery)
if(DEFINED ENV{TGXS_UI_LVGL})
    list(APPEND req lvgl_port)
endif()
idf_component_register(SRCS ${src} INCLUDE_DIRS "${TGXS_APP_DIR}/main" "${TGXS_GEN}" REQUIRES ${req})
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers)
