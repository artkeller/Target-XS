# Target-XS - the ESP-IDF project around any app: an app brings requires.yaml and main/, no build files
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
# Called by build.sh, which sets TGXS_APP_DIR, TGXS_APP_NAME, TGXS_APP_VERSION, TGXS_GEN and TGXS_LVGL ("" without LVGL).
cmake_minimum_required(VERSION 3.16)
if(NOT DEFINED TGXS_GEN OR NOT DEFINED TGXS_APP_DIR)
    message(FATAL_ERROR "build with build.sh [--app <name or folder>] <board>")
endif()
set(L "${CMAKE_CURRENT_LIST_DIR}/..")
set(EXTRA_COMPONENT_DIRS "${L}/devguard" "${L}/timekeep" "${L}/options" "${L}/battery" "${L}/board")
if(TGXS_LVGL)
    list(APPEND EXTRA_COMPONENT_DIRS "${TGXS_LVGL}" "${L}/lvgl_port")
endif()
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# no paths of this machine in the image: the same sources give the same image in any folder
get_filename_component(TGXS_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)
include("${TGXS_GEN}/app.cmake")
set(maps "${TGXS_ROOT}=/TGXS" "${TGXS_APP_DIR}=/APP" "${TGXS_GEN}=/GEN")
set(n 0)
foreach(d ${TGXS_APP_INCLUDES})
    math(EXPR n "${n} + 1")
    list(APPEND maps "${d}=/SRC${n}")
endforeach()
foreach(p ${maps})
    idf_build_set_property(COMPILE_OPTIONS "-fmacro-prefix-map=${p}" APPEND)
    idf_build_set_property(COMPILE_OPTIONS "-fdebug-prefix-map=${p}" APPEND)
endforeach()
set(PROJECT_VER "${TGXS_APP_VERSION}")
project(${TGXS_APP_NAME})
