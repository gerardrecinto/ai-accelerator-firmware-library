#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# CI guard for the learning modules: every reference solution passes and
# every exercise is still broken, so a learner always has something to fix.
cd "$(dirname "$0")/.."
bad=0
for m in modules/[0-9][0-9]-*; do
  n=${m#modules/}; n=${n%%-*}
  if modules/check.sh "$n" solution >/tmp/sol.$$ 2>&1; then s=ok; else s=BROKEN; bad=1; fi
  if modules/check.sh "$n" exercise >/tmp/ex.$$ 2>&1; then e="PASSES (should be broken)"; bad=1; else e=broken; fi
  printf "module %s  solution: %-6s exercise: %s\n" "$n" "$s" "$e"
  [ "$s" = BROKEN ] && tail -5 /tmp/sol.$$
done
rm -f /tmp/sol.$$ /tmp/ex.$$
exit $bad
