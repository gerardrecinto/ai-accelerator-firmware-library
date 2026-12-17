#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
cd "$(dirname "$0")"
v=${1:-exercise}
python3 test.py "$v"; rc=$?
[ $rc -eq 0 ] && echo "MODULE 09 ($v): PASS" || echo "MODULE 09 ($v): FAIL"
exit $rc
