# SPDX-License-Identifier: Apache-2.0
import functools
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aggregator import Result, aggregate, collect, dedupe, worker  # noqa: E402


def make_workers(n, **kw):
    return {"lab-%02d" % i: functools.partial(worker.synthetic, "lab-%02d" % i, i, delay=0.01 * (n - i), **kw)
            for i in range(n)}


def test_all_workers_collected_and_counted():
    c = collect(make_workers(8), timeout=5)
    reports, errors = c.snapshot()
    assert len(reports) == 8 and not errors
    assert c.received == 8


def test_hung_worker_is_reported_and_does_not_block():
    ws = make_workers(4)
    ws["lab-hang"] = functools.partial(worker.synthetic, "lab-hang", 99, hang=True)
    t0 = time.monotonic()
    c = collect(ws, timeout=0.5)
    assert time.monotonic() - t0 < 3
    rep = aggregate(c)
    assert "timed out" in rep["workers_failed"]["lab-hang"]
    assert len(rep["workers_ok"]) == 4


def test_bad_json_does_not_lose_other_reports():
    ws = make_workers(3)
    ws["lab-bad"] = functools.partial(worker.synthetic, "lab-bad", 7, garbage=True)
    rep = aggregate(collect(ws, timeout=5))
    assert "bad report" in rep["workers_failed"]["lab-bad"]
    assert len(rep["workers_ok"]) == 3


def test_crashing_worker_is_recorded():
    def boom():
        raise RuntimeError("board on fire")
    ws = make_workers(2)
    ws["lab-boom"] = boom
    rep = aggregate(collect(ws, timeout=5))
    assert rep["workers_failed"]["lab-boom"] == "worker raised RuntimeError"


def test_retry_replaces_failure_and_suites_stay_separate():
    r = [Result("hw", "t1", "d0", "fail", 1), Result("hw", "t1", "d0", "pass", 2),
         Result("smoke", "t1", "d0", "pass", 1), Result("hw", "t1", "d1", "fail", 1)]
    out = dedupe(r)
    assert len(out) == 3
    assert [x.status for x in out if x.key == ("hw", "t1", "d0")] == ["pass"]


def test_dedupe_uses_equality_not_identity():
    a = Result("hw", "t", "d", "pass", 1, "w1")
    b = Result("hw", "t", "d", "pass", 1, "w1")
    assert a is not b and a == b and len({a, b}) == 1
    assert len(dedupe([a, b])) == 1


def test_output_is_identical_whatever_order_workers_finish():
    outs = set()
    for shuffle in range(6):
        ws = {"lab-%02d" % i: functools.partial(worker.synthetic, "lab-%02d" % i, i,
                                                delay=0.005 * ((i * 7 + shuffle) % 6)) for i in range(6)}
        outs.add(json.dumps(aggregate(collect(ws, timeout=5)), sort_keys=True))
    assert len(outs) == 1


def test_parse_hwtest_lines():
    txt = "noise\n[PASS] relu 64 bytes\n[FAIL] hang gives timeout\nHWTEST: 1/2 passed\n"
    got = worker.parse_hwtest_output(txt, "dev0")
    assert [(g["name"], g["status"]) for g in got] == [("relu 64 bytes", "pass"), ("hang gives timeout", "fail")]
