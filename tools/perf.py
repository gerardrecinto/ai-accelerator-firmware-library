#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run bench_kernels and compare to a baseline, the same way build-board does.

  tools/perf.py run  BIN OUT.json [RUNS]
  tools/perf.py diff BASELINE.json NEW.json [--max-pct 25]

diff exits 1 when a model got more than max-pct slower at p50 or p95, lost that much
throughput, or is missing from the new file. The numbers come from a model of the
engine on the host CPU, so use them to catch a slower patch, not to quote speed.
"""
import json
import subprocess
import sys


def load(path):
    return {(r["model"], r["framework"]): r for r in json.load(open(path))["results"]}


def diff(base, new, max_pct):
    problems = []
    for key, b in base.items():
        n = new.get(key)
        if n is None:
            problems.append(f"{key[0]}: in the baseline but not measured")
            continue
        for f in ("p50_ms", "p95_ms"):
            if b[f] > 0 and (n[f] - b[f]) / b[f] * 100 > max_pct:
                problems.append(f"{key[0]}: {f} {n[f]} is {(n[f] - b[f]) / b[f] * 100:.1f}% over baseline {b[f]}")
        if b["throughput"] > 0 and (b["throughput"] - n["throughput"]) / b["throughput"] * 100 > max_pct:
            problems.append(f"{key[0]}: throughput {n['throughput']} is {(b['throughput'] - n['throughput']) / b['throughput'] * 100:.1f}% under baseline {b['throughput']}")
    return problems


def main(argv):
    if len(argv) >= 4 and argv[1] == "run":
        runs = argv[4] if len(argv) > 4 else "500"
        r = subprocess.run([argv[2], runs], capture_output=True, text=True, env={"ACCEL_QUIET": "1"})
        if r.returncode:
            print(r.stderr, file=sys.stderr)
            return r.returncode
        json.loads(r.stdout)
        open(argv[3], "w").write(r.stdout)
        print(f"wrote {argv[3]}")
        return 0
    if len(argv) >= 4 and argv[1] == "diff":
        max_pct = float(argv[argv.index("--max-pct") + 1]) if "--max-pct" in argv else 25.0
        problems = diff(load(argv[2]), load(argv[3]), max_pct)
        for p in problems:
            print(p)
        print(f"{len(problems)} problem(s)")
        return 1 if problems else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
