# Target-XS - Smoketest app (one program for every board; the board comes from TGXS_GEN)
# Version: P1V1R8 | Magic: TGXS-P1V1R8-20261226 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
cmake_minimum_required(VERSION 3.16)
if(NOT DEFINED TGXS_GEN)
    message(FATAL_ERROR "TGXS_GEN not set: build with build.sh <device-id>")
endif()
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../../boards/esp32/devguard" "${CMAKE_CURRENT_LIST_DIR}/../../boards/esp32/timekeep"
                         "${CMAKE_CURRENT_LIST_DIR}/../../boards/esp32/options" "${CMAKE_CURRENT_LIST_DIR}/../../boards/esp32/battery")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
set(PROJECT_VER "P1V1R8")
project(smoketest)
