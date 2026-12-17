# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 6: nondeterministic aggregation.
Same inputs must give byte-identical output on every run, whatever order the
workers finish in. Today the output order follows the thread timing."""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def aggregate(reports):
    """reports: {worker: (delay_seconds, [result dicts])}"""
    def fetch(name):
        delay, results = reports[name]
        time.sleep(delay)
        return name, results

    out = []
    workers = []
    with ThreadPoolExecutor(max_workers=len(reports)) as ex:
        futs = [ex.submit(fetch, n) for n in reports]
        for f in as_completed(futs):
            name, results = f.result()
            workers.append(name)
            out.extend(results)
    first_fail = next((r["name"] for r in out if r["status"] == "fail"), None)
    return {"workers": workers, "results": out, "first_failure": first_fail}
