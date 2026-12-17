# SPDX-License-Identifier: Apache-2.0
import threading
import time
from collections import namedtuple

Report = namedtuple("Report", "results timed_out")


def run_workers(fns, timeout):
    slots = [None] * len(fns)
    lock = threading.Lock()

    def run(i, f):
        value = f()
        with lock:
            slots[i] = (value,)  # wrapped so a worker returning None still counts as done

    threads = [threading.Thread(target=run, args=(i, f), daemon=True) for i, f in enumerate(fns)]
    for t in threads:
        t.start()
    deadline = time.monotonic() + timeout  # one shared deadline, not timeout per thread
    for t in threads:
        t.join(max(0.0, deadline - time.monotonic()))
    timed_out = [i for i, t in enumerate(threads) if t.is_alive()]
    with lock:
        results = [s[0] for s in slots if s is not None]
    return Report(results, timed_out)
