# Target-XS - the look program: pictures on a display nobody can ask, for a person to look at. Runs in the RAM only
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20261231 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
cmake_minimum_required(VERSION 3.16)
if(NOT DEFINED TGXS_GEN)
    message(FATAL_ERROR "TGXS_GEN not set: build with build.sh --look")
endif()
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../devguard")
set(COMPONENTS main esptool_py)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
set(PROJECT_VER "P1V1R20")
project(look)
