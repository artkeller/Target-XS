# Target-XS - Smoketest app (one program for every board; the board comes from TGXS_GEN)
# Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
cmake_minimum_required(VERSION 3.16)
if(NOT DEFINED TGXS_GEN)
    message(FATAL_ERROR "TGXS_GEN not set: build with build.sh <device-id>")
endif()
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../../boards/esp32/devguard")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
set(PROJECT_VER "P1V1R1")
project(smoketest)
