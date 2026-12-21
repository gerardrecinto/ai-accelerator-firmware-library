# Build options shared by every host build.
#   -DACCEL_SANITIZE=address,undefined   (or thread)
#   -DACCEL_COVERAGE=gcc | llvm
set(ACCEL_SANITIZE "" CACHE STRING "sanitizers, comma separated")
set(ACCEL_COVERAGE "" CACHE STRING "gcc or llvm")

if(ACCEL_SANITIZE)
  add_compile_options(-fsanitize=${ACCEL_SANITIZE} -fno-omit-frame-pointer -fno-sanitize-recover=all)
  add_link_options(-fsanitize=${ACCEL_SANITIZE})
endif()
# keep the checkout path out of binaries so two checkouts build identical files
# (not for coverage builds: the report tools need the real paths)
if(NOT ACCEL_COVERAGE)
  get_filename_component(accel_root "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
  add_compile_options(-ffile-prefix-map=${accel_root}=.)
endif()
if(ACCEL_COVERAGE STREQUAL "gcc")
  add_compile_options(--coverage -O0)
  add_link_options(--coverage)
elseif(ACCEL_COVERAGE STREQUAL "llvm")
  add_compile_options(-fprofile-instr-generate -fcoverage-mapping -O0)
  add_link_options(-fprofile-instr-generate)
endif()
