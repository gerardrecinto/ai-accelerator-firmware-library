cmake_minimum_required(VERSION 3.16)
project(accel_comm C)
set(CMAKE_C_STANDARD 11)

add_library(accel_comm STATIC src/ringbuf.c src/queues.c src/frame.c src/dma.c)
target_include_directories(accel_comm PUBLIC include)
target_compile_options(accel_comm PRIVATE -Wall -Wextra -Werror)

if(ACCEL_BUILD_TESTS)
  find_library(CMOCKA cmocka REQUIRED)
  add_executable(test_comm tests/test_comm.c)
  target_link_libraries(test_comm accel_comm ${CMOCKA})
  add_test(NAME comm_unit COMMAND test_comm)
endif()
