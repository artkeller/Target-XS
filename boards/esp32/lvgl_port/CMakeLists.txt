# Target-XS - LVGL on a board; LVGL itself is fetched by build.sh, pinned to one commit
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
file(GLOB fonts "${CMAKE_CURRENT_LIST_DIR}/../../../ui/fonts/*.c")
idf_component_register(SRCS "lvgl_port.c" "flow.c" "shows.c" "away.c" "back.c" "idle.c" ${fonts}
                       INCLUDE_DIRS "include" "../../../ui/fonts"
                       PRIV_INCLUDE_DIRS "../board"
                       REQUIRES lvgl board)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter)
if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    include("${TGXS_GEN}/app.cmake")            # TGXS_APP_SIGNS: the app draws signs (LV_SYMBOL_...); 0 leaves their fonts out
    target_compile_definitions(${COMPONENT_LIB} PRIVATE TGXS_SIGNS=${TGXS_APP_SIGNS})
endif()
