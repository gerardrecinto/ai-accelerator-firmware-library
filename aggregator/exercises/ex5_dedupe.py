# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 5: incorrect test-result deduplication.
Rules: the same test is (suite, name, device). If it was retried, the highest
attempt wins. Two different tests that share a name are NOT duplicates."""


def dedupe(results):
    best = {}
    for r in results:
        key = r["name"]
        if key not in best:
            best[key] = r
    return list(best.values())
