# Target-XS - board analyzer: which board of the database is this? One image per chip target.
# Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
cmake_minimum_required(VERSION 3.16)
if(NOT DEFINED TGXS_GEN)
    message(FATAL_ERROR "TGXS_GEN not set: build with build.sh --analyzers")
endif()
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../devguard" "${CMAKE_CURRENT_LIST_DIR}/../timekeep" "${CMAKE_CURRENT_LIST_DIR}/../options")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
set(PROJECT_VER "P1V1R15")
project(analyzer)
