# Target-XS - the app's own sources: every .c and .cpp in its main/, and the sources its manifest names
# Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
set(src "")
if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    file(GLOB src CONFIGURE_DEPENDS "${TGXS_APP_DIR}/main/*.c" "${TGXS_APP_DIR}/main/*.cpp")
    include("${TGXS_GEN}/app.cmake")            # TGXS_APP_SOURCES, TGXS_APP_INCLUDES, from "sources:"
endif()
set(req board timekeep battery)
if(DEFINED ENV{TGXS_UI_LVGL})
    list(APPEND req lvgl_port)
endif()
idf_component_register(SRCS ${src} ${TGXS_APP_SOURCES} INCLUDE_DIRS "${TGXS_APP_DIR}/main" ${TGXS_APP_INCLUDES} "${TGXS_GEN}" REQUIRES ${req})
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers)
