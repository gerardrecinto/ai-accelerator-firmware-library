# SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:  # eq and hash come from the fields: equal values are equal objects
    suite: str
    name: str
    status: str


def dedupe(results):
    seen = set()
    out = []
    for r in results:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def count_passes(results):
    return sum(1 for r in results if r.status == "pass")
