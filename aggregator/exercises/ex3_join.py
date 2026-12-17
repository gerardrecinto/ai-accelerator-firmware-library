# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 3: thread join timeout.
run_workers must return the finished results AND the indexes of workers that did
not finish in time. A stuck board must not block us and must not vanish silently.
Hint: what does join(timeout) return, and how do you find out it gave up?"""
import threading
from collections import namedtuple

Report = namedtuple("Report", "results timed_out")


def run_workers(fns, timeout):
    results = []
    threads = []
    for fn in fns:
        t = threading.Thread(target=lambda f=fn: results.append(f()), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join(timeout)
    return Report(results, [])
