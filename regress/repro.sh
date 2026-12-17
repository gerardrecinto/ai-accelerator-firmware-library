#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Reproduce one regression: baseline + one patch + one lane.
#   regress/repro.sh 03-board-post-unlocked tsan [baseline-rev]
set -euo pipefail
PATCH=${1:?patch id}; LANE=${2:?lane}; REV=${3:-HEAD}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git clone -q --no-hardlinks "$ROOT" "$TMP/w"
git -C "$TMP/w" checkout -q "$REV"
git -C "$TMP/w" apply "$ROOT/regress/patches/$PATCH.patch"
cd "$TMP/w"
echo "baseline $(git rev-parse --short HEAD) + $PATCH, lane $LANE"
tools/lanes.sh "$LANE"
