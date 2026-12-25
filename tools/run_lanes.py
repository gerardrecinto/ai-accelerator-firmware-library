#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run CI lanes (in parallel where they do not share a build dir) and write results.json.

  run_lanes.py --lanes api,unit,asan,tsan,qemu --jobs 4 --out artifacts/results.json
"""
import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time

DEFAULT = "api,unit,asan,tsan,gcov,llvm,tidy,cppcheck,qemu,matrix"


def run_lane(lane, cwd, log_dir):
    t0 = time.time()
    os.makedirs(log_dir, exist_ok=True)
    log = os.path.join(log_dir, lane + ".log")
    env = dict(os.environ, OUT=os.path.join(cwd, "artifacts"))
    with open(log, "w") as f:
        p = subprocess.run(["tools/lanes.sh", lane], cwd=cwd, stdout=f, stderr=subprocess.STDOUT, env=env)
    return {"lane": lane, "status": "pass" if p.returncode == 0 else "fail",
            "seconds": round(time.time() - t0, 1), "log": log}


def run(lanes, cwd=".", jobs=4, log_dir=None):
    log_dir = log_dir or os.path.join(cwd, "artifacts", "logs")
    results = {}
    with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = [ex.submit(run_lane, l, cwd, log_dir) for l in lanes]
        for f in futs:
            r = f.result()
            results[r["lane"]] = r  # insertion order = requested order, not finish order
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lanes", default=DEFAULT)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--out", default="artifacts/results.json")
    a = ap.parse_args()
    res = run(a.lanes.split(","), a.cwd, a.jobs)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump({"lanes": res}, open(a.out, "w"), indent=2)
    for l, r in res.items():
        print("%-9s %-5s %6.1fs  %s" % (l, r["status"], r["seconds"], r["log"] if r["status"] == "fail" else ""))
    return 0 if all(r["status"] == "pass" for r in res.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
