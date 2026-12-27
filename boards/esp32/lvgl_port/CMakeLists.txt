# Target-XS - LVGL on a board; LVGL itself is fetched by build.sh, pinned to one commit
# Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
file(GLOB fonts "${CMAKE_CURRENT_LIST_DIR}/../../../ui/fonts/*.c")
idf_component_register(SRCS "lvgl_port.c" ${fonts}
                       INCLUDE_DIRS "include" "../../../ui/fonts"
                       PRIV_INCLUDE_DIRS "../board"
                       REQUIRES lvgl board)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-unused-parameter)
