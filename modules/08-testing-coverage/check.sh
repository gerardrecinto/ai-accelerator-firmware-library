#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Builds frame.c with gcov instrumentation, runs your tests, requires 100% of its lines.
set -uo pipefail
cd "$(dirname "$0")"
v=${1:-exercise}
out=$(mktemp -d)
cp ../../components/comm-fw/src/frame.c "$out/"
here=$PWD
( cd "$out" && gcc -std=c11 -g -O0 --coverage -I"$here/../../components/comm-fw/include" -c frame.c -o frame.o \
  && gcc -std=c11 -g -O0 --coverage -I"$here/../../components/comm-fw/include" "$here/$v/test_frame_extra.c" frame.o -o t ) \
  || { rm -rf "$out"; exit 1; }
( cd "$out" && ./t ) ; rc=$?
pct=$(cd "$out" && gcov -n frame.c 2>/dev/null | awk '/frame.c/{f=1} f&&/Lines executed/{gsub("Lines executed:","");print $1; exit}')
echo "line coverage of frame.c: ${pct:-unknown}"
rm -rf "$out"
if [ $rc -ne 0 ]; then echo "MODULE 08 ($v): FAIL (a test failed)"; exit 1; fi
if [ "${pct%.*}" != "100" ]; then echo "MODULE 08 ($v): FAIL (coverage below 100%, add the missing tests)"; exit 1; fi
echo "MODULE 08 ($v): PASS"
