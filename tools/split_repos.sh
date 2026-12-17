#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Turn the monorepo into independent Git repositories, keeping history.
#   tools/split_repos.sh OUTDIR
# Result: OUTDIR/{comm-fw,control-fw,driver-if,host-os-layer,sdk}
# The first four are the components. `sdk` holds everything else: tests, tools,
# CMake, the QEMU platform, the Jenkinsfiles and the SDK manifest.
set -euo pipefail
OUT=${1:?usage: split_repos.sh OUTDIR}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$OUT"
cd "$ROOT"
git diff --quiet && git diff --cached --quiet || { echo "commit your changes first: subtree split reads commits" >&2; exit 1; }

for c in comm-fw control-fw driver-if host-os-layer; do
    rm -rf "$OUT/$c"
    git subtree split -q --prefix="components/$c" -b "split/$c" >/dev/null
    git init -q -b main "$OUT/$c"
    git -C "$OUT/$c" fetch -q "$ROOT" "split/$c"
    git -C "$OUT/$c" reset -q --hard FETCH_HEAD
    git branch -q -D "split/$c"
    echo "$c: $(git -C "$OUT/$c" rev-list --count HEAD) commits, head $(git -C "$OUT/$c" rev-parse --short HEAD)"
done

rm -rf "$OUT/sdk"
git init -q -b main "$OUT/sdk"
git archive HEAD | tar -x -C "$OUT/sdk" --exclude='components'
rm -rf "$OUT/sdk/components"
git -C "$OUT/sdk" add -A
git -C "$OUT/sdk" commit -q -m "sdk repo: tests, tools, platform, CI, manifest"
echo "sdk: $(git -C "$OUT/sdk" rev-parse --short HEAD)"
