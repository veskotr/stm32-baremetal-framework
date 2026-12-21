cmake_minimum_required(VERSION 3.20)

project(stm32c0_minimal C ASM)

set(HSS_BOARD_PATHS "${CMAKE_CURRENT_LIST_DIR}/../boards" CACHE STRING "HSS board search paths" FORCE)

add_subdirectory("../.." hss_framework_build)

hss_add_firmware(stm32c0_minimal
        BOARD stm32c011j6_minimal
        src/main.c
)
