#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Grade one module.
#   modules/check.sh 01              your code in 01-*/exercise
#   modules/check.sh 01 solution     the reference solution
# A module may bring its own check.sh. Otherwise test.c is compiled with
# <variant>/impl.c and run under ASan + UBSan.
set -uo pipefail
cd "$(dirname "$0")"
m=$(ls -d "${1:?module number, e.g. 01}"-* 2>/dev/null | head -1) || true
[ -n "${m:-}" ] || { echo "no module starting with $1"; exit 2; }
variant=${2:-exercise}
if [ -x "$m/check.sh" ]; then exec "$m/check.sh" "$variant"; fi
flags=""; [ -f "$m/flags" ] && flags=$(cat "$m/flags")
CC=${CC:-gcc}
out=$(mktemp)
$CC -std=c11 -g -Wall -Wextra -fsanitize=address,undefined -fno-sanitize-recover=all \
    -I../components/comm-fw/include -I../components/control-fw/include -I"$m/$variant" \
    "$m/test.c" "$m/$variant/impl.c" $flags -o "$out" 2>&1 | head -30
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "does not compile yet"; rm -f "$out"; exit 1; }
timeout 20 "$out"; rc=$?
rm -f "$out"
[ $rc -eq 0 ] && echo "MODULE $1 ($variant): PASS" || echo "MODULE $1 ($variant): FAIL (rc=$rc)"
exit $rc
