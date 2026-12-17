# SPDX-License-Identifier: Apache-2.0
"""Result records for the aggregator."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    """One test outcome from one device.

    frozen + eq=True gives value equality and a hash, so Results can go in sets
    and dict keys. Identity (is) is never the right comparison for these.
    """
    suite: str
    name: str
    device: str
    status: str  # pass | fail | skip | timeout
    attempt: int = 1
    worker: str = ""
    ms: int = 0

    @property
    def key(self):
        # the same test on a different suite or device is a different test
        return (self.suite, self.name, self.device)


def from_dict(d, worker=""):
    return Result(suite=d["suite"], name=d["name"], device=d["device"], status=d["status"],
                  attempt=int(d.get("attempt", 1)), worker=d.get("worker", worker), ms=int(d.get("ms", 0)))
