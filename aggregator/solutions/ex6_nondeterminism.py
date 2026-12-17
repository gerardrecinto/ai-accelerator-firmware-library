# SPDX-License-Identifier: Apache-2.0
import time
from concurrent.futures import ThreadPoolExecutor


def aggregate(reports):
    def fetch(name):
        delay, results = reports[name]
        time.sleep(delay)
        return results

    names = sorted(reports)  # fixed order, independent of thread timing
    with ThreadPoolExecutor(max_workers=len(names)) as ex:
        per_worker = list(ex.map(fetch, names))  # map keeps input order
    out = [r for results in per_worker for r in results]
    out.sort(key=lambda r: (r["suite"], r["name"], r["device"]))
    first_fail = next((r["name"] for r in out if r["status"] == "fail"), None)
    return {"workers": names, "results": out, "first_failure": first_fail}
