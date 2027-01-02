# Target-XS - test app: added parts and the battery with a stand-in gauge, for the emulator only
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
cmake_minimum_required(VERSION 3.16)
set(L "${CMAKE_CURRENT_LIST_DIR}/../../boards/esp32")
set(EXTRA_COMPONENT_DIRS "${L}/timekeep" "${L}/options" "${L}/battery")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
set(PROJECT_VER "P1V1R20")
project(options_app)
