#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# -O2 and no sanitizers: the bug only exists once the optimizer is on.
set -uo pipefail
cd "$(dirname "$0")"
v=${1:-exercise}
out=$(mktemp)
${CC:-gcc} -std=gnu11 -O2 -Wall -Wextra test.c "$v/impl.c" -o "$out" || exit 1
timeout 5 "$out"; rc=$?
rm -f "$out"
if [ $rc -eq 124 ]; then echo "timed out after 5s: wait_for_irq() never saw the flag change (the optimizer kept it in a register)"; fi
[ $rc -eq 0 ] && echo "MODULE 05 ($v): PASS" || echo "MODULE 05 ($v): FAIL (rc=$rc)"
exit $rc
