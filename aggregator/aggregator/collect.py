# SPDX-License-Identifier: Apache-2.0
"""Collect JSON reports from many workers at the same time.

Rules that make the result trustworthy:
  * every shared structure is touched under one lock
  * waiting on a worker has a deadline and a hung worker is reported, not hidden
  * one bad report (invalid JSON) never loses the others
  * the output does not depend on which worker finished first
"""
import json
import threading
import time

from .models import from_dict


class Collector:
    def __init__(self):
        self._lock = threading.Lock()  # one lock, created once, shared by all threads
        self._reports = {}   # worker -> parsed report
        self._errors = {}    # worker -> reason
        self.received = 0

    def submit(self, worker, raw):
        try:
            report = json.loads(raw)
            if not isinstance(report.get("results"), list):
                raise ValueError("no results list")
        except (ValueError, AttributeError) as e:
            with self._lock:
                self._errors[worker] = "bad report: %s" % e
            return
        with self._lock:
            self._reports[worker] = report
            self.received += 1

    def mark(self, worker, reason):
        with self._lock:
            self._errors.setdefault(worker, reason)

    def snapshot(self):
        with self._lock:
            return dict(self._reports), dict(self._errors)


def collect(workers, timeout):
    """workers: {name: callable returning a JSON string}. Returns a Collector.

    All workers run at once. We wait until one shared deadline; any thread still
    alive after it is recorded as timed out. Threads are daemons so a stuck
    worker cannot keep the process alive.
    """
    c = Collector()

    def run(name, fn):
        try:
            c.submit(name, fn())
        except Exception as e:  # a crashing worker is a result, not a crash of ours
            c.mark(name, "worker raised %s" % type(e).__name__)

    threads = {n: threading.Thread(target=run, args=(n, f), daemon=True, name="w-" + n)
               for n, f in workers.items()}
    for t in threads.values():
        t.start()
    deadline = time.monotonic() + timeout
    for n in sorted(threads):
        threads[n].join(max(0.0, deadline - time.monotonic()))
        if threads[n].is_alive():
            c.mark(n, "timed out after %.1fs" % timeout)
    return c


def dedupe(results):
    """One result per (suite, name, device): the highest attempt wins.

    Ties (same attempt reported twice) break on worker name so the answer is stable.
    """
    best = {}
    for r in results:
        cur = best.get(r.key)
        if cur is None or (r.attempt, r.worker) > (cur.attempt, cur.worker):
            best[r.key] = r
    return [best[k] for k in sorted(best)]


def aggregate(collector):
    reports, errors = collector.snapshot()
    results = []
    for worker in sorted(reports):
        for d in reports[worker]["results"]:
            results.append(from_dict(d, worker))
    final = dedupe(results)
    counts = {}
    for r in final:
        counts[r.status] = counts.get(r.status, 0) + 1
    failures = [r for r in final if r.status == "fail"]
    return {
        "workers_ok": sorted(reports),
        "workers_failed": {k: errors[k] for k in sorted(errors)},
        "total": len(final),
        "counts": {k: counts[k] for k in sorted(counts)},
        "first_failure": ("%s/%s@%s" % failures[0].key) if failures else None,
        "results": [r.__dict__ for r in final],
    }
