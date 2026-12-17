#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build and unit-test one component on its own, with ASan+UBSan.
#   ci/component_build.sh comm-fw
set -euo pipefail
cd "$(dirname "$0")/.."
c=${1:?component name}
d=build/comp-$c
cmake -S "components/$c" -B "$d" -G Ninja -DACCEL_BUILD_TESTS=ON -DACCEL_DEPS_DIR="$PWD/components" \
      -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS="-fsanitize=address,undefined" \
      -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined" -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address,undefined" >/dev/null
cmake --build "$d" >/dev/null
ctest --test-dir "$d" --output-on-failure
