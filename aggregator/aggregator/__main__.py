# SPDX-License-Identifier: Apache-2.0
"""python -m aggregator [--workers N] [--timeout S] [--binary PATH] [--out FILE]

With --binary, every worker runs that program (for example build/unit/hwtest_host)
and the [PASS]/[FAIL] lines become results. Without it, workers are synthetic.
"""
import argparse
import functools
import json
import sys

from . import worker
from .collect import aggregate, collect


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--timeout", type=float, default=3.0)
    ap.add_argument("--binary")
    ap.add_argument("--hang", type=int, default=-1, help="make worker N hang (demo of a stuck board)")
    ap.add_argument("--out")
    a = ap.parse_args()
    ws = {}
    for i in range(a.workers):
        name = "lab-%02d" % i
        if a.binary:
            ws[name] = functools.partial(worker.run_binary, a.binary, name)
        else:
            ws[name] = functools.partial(worker.synthetic, name, i, delay=0.05 * (a.workers - i), hang=(i == a.hang))
    rep = aggregate(collect(ws, a.timeout))
    text = json.dumps(rep, indent=2, sort_keys=True)
    if a.out:
        open(a.out, "w").write(text + "\n")
    print("workers ok: %d, failed: %d, results: %d, %s" % (len(rep["workers_ok"]), len(rep["workers_failed"]),
                                                          rep["total"], rep["counts"]))
    for w, why in rep["workers_failed"].items():
        print("  %s: %s" % (w, why))
    return 1 if rep["counts"].get("fail") or rep["workers_failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
