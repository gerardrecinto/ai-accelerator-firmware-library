#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Show which exercises are still broken. Run it after each fix.

  python3 aggregator/check_exercises.py            your fixes
  python3 aggregator/check_exercises.py --solutions  reference solutions (CI uses this)
"""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
target = "solutions" if "--solutions" in sys.argv else "exercises"
env = dict(os.environ, EX_TARGET=target)
names = ["ex1_race", "ex2_locking", "ex3_join", "ex4_identity", "ex5_dedupe", "ex6_nondeterminism"]
broken = 0
for n in names:
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                        os.path.join(here, "exercises", "test_exercises.py"), "-k", "test_" + n],
                       capture_output=True, text=True, env=env)
    ok = p.returncode == 0
    broken += not ok
    print("%-22s %s" % (n, "fixed" if ok else "still broken"))
print("%d of %d %s" % (len(names) - broken, len(names), "pass in " + target))
sys.exit(1 if target == "solutions" and broken else 0)  # CI: reference solutions must all pass
