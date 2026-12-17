# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 4: identity versus equality.
Two reports of the same test must collapse to one, and passes must be counted
even when the status string was built at run time. Look at `in` and `is`."""


class Result:
    def __init__(self, suite, name, status):
        self.suite = suite
        self.name = name
        self.status = status


def dedupe(results):
    seen = []
    for r in results:
        if r not in seen:
            seen.append(r)
    return seen


def count_passes(results):
    return sum(1 for r in results if r.status is "pass")  # noqa: F632
