# SPDX-License-Identifier: Apache-2.0
def dedupe(results):
    best = {}
    for r in results:
        key = (r["suite"], r["name"], r["device"])
        cur = best.get(key)
        if cur is None or r["attempt"] > cur["attempt"]:
            best[key] = r
    return [best[k] for k in sorted(best)]
