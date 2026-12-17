# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 09: write the gate that stops an incompatible SDK from being promoted.

components = {name: {"version": "1.2.0", "abi": 1, "requires": {dep: {"abi": 1, "min": "1.0.0", "max": "2.0.0"}}}}
max is exclusive. Return a list of problem strings, empty list = compatible.

Rules:
  1. a required component that is missing from the set is a problem
  2. a dependency whose abi differs from the required abi is a problem
  3. a dependency whose version is below min or at/above max is a problem
  4. a dependency cycle is a problem (a build order does not exist)
Each problem string must mention the component that has the problem.
"""


def parse(v):
    return tuple(int(x) for x in v.split("."))


def check_compat(components):
    return []  # TODO
