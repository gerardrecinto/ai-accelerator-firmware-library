# SPDX-License-Identifier: Apache-2.0
"""Graders for the six exercises.

  pytest aggregator/exercises            grades YOUR fixes in exercises/
  EX_TARGET=solutions pytest ...         grades the reference solutions

Each test fails until the matching exercise file is fixed.
"""
import importlib.util
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.environ.get("EX_TARGET", "exercises")


def load(name):
    path = os.path.join(HERE, "..", TARGET, name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_ex1_race():
    assert load("ex1_race").count_parallel(8, 200) == 1600


def test_ex2_locking():
    assert load("ex2_locking").total_parallel(8, 200) == 1600


def test_ex3_join():
    m = load("ex3_join")
    fns = [lambda: "a", lambda: (time.sleep(3), "stuck")[1], lambda: "c"]
    t0 = time.monotonic()
    rep = m.run_workers(fns, 0.4)
    assert time.monotonic() - t0 < 1.5
    assert sorted(rep.results) == ["a", "c"]
    assert rep.timed_out == [1]


def test_ex4_identity():
    m = load("ex4_identity")
    a = m.Result("hw", "relu", "pass")
    b = m.Result("hw", "relu", "pa" + "ss")
    c = m.Result("hw", "dot", "".join(["p", "ass"]))
    assert len(m.dedupe([a, b, c])) == 2
    assert m.count_passes([a, b, c]) == 3


def test_ex5_dedupe():
    m = load("ex5_dedupe")
    rows = [
        {"suite": "hw", "name": "t1", "device": "d0", "attempt": 1, "status": "fail"},
        {"suite": "hw", "name": "t1", "device": "d0", "attempt": 2, "status": "pass"},
        {"suite": "smoke", "name": "t1", "device": "d0", "attempt": 1, "status": "pass"},
        {"suite": "hw", "name": "t1", "device": "d1", "attempt": 1, "status": "fail"},
    ]
    out = m.dedupe(rows)
    assert len(out) == 3
    mine = [r for r in out if r["suite"] == "hw" and r["device"] == "d0"]
    assert [r["status"] for r in mine] == ["pass"]


def test_ex6_nondeterminism():
    m = load("ex6_nondeterminism")

    def res(n, status):
        return {"suite": "hw", "name": n, "device": "d", "status": status}

    # the slowest worker has the smallest name: finish order is the reverse of name order
    reports = {"w1": (0.15, [res("a", "pass"), res("b", "fail")]),
               "w2": (0.08, [res("c", "fail")]),
               "w3": (0.01, [res("d", "pass")])}
    first = m.aggregate(reports)
    assert first["workers"] == ["w1", "w2", "w3"]
    assert [r["name"] for r in first["results"]] == ["a", "b", "c", "d"]
    assert first["first_failure"] == "b"
    assert m.aggregate(reports) == first
