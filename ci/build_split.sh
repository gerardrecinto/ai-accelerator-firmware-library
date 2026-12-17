#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build and test from independent repositories, at the SHAs pinned in a manifest.
#   ci/build_split.sh REPOS_DIR MANIFEST WORKSPACE
# Layout it creates (the same shape the monorepo has, so the sdk CMake works unchanged):
#   WORKSPACE/            <- the sdk repo
#   WORKSPACE/components/<name>/   <- each component repo checked out at its pinned SHA
set -euo pipefail
REPOS=$(cd "${1:?repos dir}" && pwd); MANIFEST=$(cd "$(dirname "${2:?manifest}")" && pwd)/$(basename "$2"); WS=${3:?workspace}
rm -rf "$WS"
git clone -q "$REPOS/sdk" "$WS"
mkdir -p "$WS/components"
for c in comm-fw control-fw driver-if host-os-layer; do
    sha=$(python3 -c "import json,sys;print(json.load(open('$MANIFEST'))['components']['$c']['sha'])")
    git clone -q "$REPOS/$c" "$WS/components/$c"
    git -C "$WS/components/$c" checkout -q "$sha"
    echo "$c @ ${sha:0:8}"
done
cd "$WS"
# 1. every component builds and tests alone, with its dependencies beside it
for c in comm-fw control-fw driver-if host-os-layer; do
    cmake -S "components/$c" -B "build/solo-$c" -G Ninja -DACCEL_BUILD_TESTS=ON \
          -DACCEL_DEPS_DIR="$WS/components" >/dev/null
    cmake --build "build/solo-$c" >/dev/null
    ctest --test-dir "build/solo-$c" --output-on-failure | tail -3
done
# 2. the integrated SDK
tools/lanes.sh unit
