#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -uo pipefail
cd "$(dirname "$0")"
v=${1:-exercise}
out=$(mktemp -d)
gcc -std=c11 -c caller.c -o "$out/caller.o" || exit 1
g++ -std=c++17 -g -Wall -Wextra -fsanitize=address,undefined -fno-sanitize-recover=all -I"$v" \
    test.cpp "$v/impl.cpp" "$out/caller.o" -o "$out/t" 2>&1 | head -20
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "MODULE 07 ($v): FAIL (does not build yet)"; rm -rf "$out"; exit 1; }
timeout 20 "$out/t"; rc=$?
rm -rf "$out"
[ $rc -eq 0 ] && echo "MODULE 07 ($v): PASS" || echo "MODULE 07 ($v): FAIL (rc=$rc)"
exit $rc
