cmake_minimum_required(VERSION 3.20)
project(tiger_alm_bridge LANGUAGES CXX)

if(NOT CMAKE_CONFIGURATION_TYPES AND NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(TIGER_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../artifacts_windows_x64_msvc2022(1)")

add_library(tiger_alm_bridge SHARED tiger_alm_bridge.cpp)
target_include_directories(tiger_alm_bridge PRIVATE "${TIGER_ROOT}/include")
target_link_directories(tiger_alm_bridge PRIVATE "${TIGER_ROOT}/release/lib")
target_link_libraries(tiger_alm_bridge PRIVATE PTGrid_ALM)

set_target_properties(tiger_alm_bridge PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/bin"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${CMAKE_CURRENT_SOURCE_DIR}/bin"
)
