cmake_minimum_required(VERSION 3.16)
project(ai_accelerator_firmware_library C CXX)

include(cmake/accel_options.cmake)
set(ACCEL_BUILD_TESTS ON)
set(ACCEL_DEPS_DIR ${CMAKE_CURRENT_LIST_DIR}/components)
enable_testing()

add_subdirectory(components/comm-fw)
add_subdirectory(components/control-fw)
add_subdirectory(components/driver-if)
add_subdirectory(components/host-os-layer)

# simulated-hardware tests on the host: same source that runs on QEMU
add_executable(hwtest_host tests/hw/hwtests.c tests/hw/main_host.c)
target_include_directories(hwtest_host PRIVATE tests/hw)
target_link_libraries(hwtest_host accel_driver)
add_test(NAME hw_sim_host COMMAND hwtest_host)
set_tests_properties(hw_sim_host PROPERTIES ENVIRONMENT "ACCEL_QUIET=1")

# cross-component integration tests
find_package(GTest REQUIRED)
add_executable(test_integration tests/integration/test_integration.cpp)
target_link_libraries(test_integration accel_host GTest::gtest GTest::gtest_main)
add_test(NAME integration COMMAND test_integration)
