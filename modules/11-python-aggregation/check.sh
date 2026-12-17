#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
cd "$(dirname "$0")/../../aggregator"
if [ "${1:-exercise}" = solution ]; then python3 check_exercises.py --solutions; else python3 check_exercises.py; fi
rc=$?
if [ "${1:-exercise}" = exercise ]; then
  EX_TARGET=exercises python3 -m pytest -q -p no:cacheprovider exercises >/dev/null 2>&1 && rc=0 || rc=1
fi
[ $rc -eq 0 ] && echo "MODULE 11 (${1:-exercise}): PASS" || echo "MODULE 11 (${1:-exercise}): FAIL"
exit $rc
