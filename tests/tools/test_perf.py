# SPDX-License-Identifier: Apache-2.0
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import perf  # noqa: E402


def res(p50, p95, tp, model="relu-64"):
    return {"model": model, "framework": "accel-sim-host", "p50_ms": p50, "p95_ms": p95, "throughput": tp}


def idx(*rows):
    return {(r["model"], r["framework"]): r for r in rows}


def test_same_numbers_pass():
    assert perf.diff(idx(res(1, 2, 1000)), idx(res(1, 2, 1000)), 25) == []


def test_slower_p50_and_lost_throughput_are_reported():
    out = perf.diff(idx(res(1.0, 2.0, 1000)), idx(res(1.5, 2.0, 700)), 25)
    assert any("p50_ms" in p for p in out) and any("throughput" in p for p in out)


def test_unmeasured_baseline_model_is_a_problem():
    assert perf.diff(idx(res(1, 2, 1000), res(1, 2, 1000, "matvec-8x16")), idx(res(1, 2, 1000)), 25) == ["matvec-8x16: in the baseline but not measured"]


def test_small_noise_inside_the_limit_passes():
    assert perf.diff(idx(res(1.0, 2.0, 1000)), idx(res(1.2, 2.2, 900)), 25) == []


def test_file_format_matches_build_board(tmp_path):
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"results": [res(1, 2, 3)]}))
    assert list(perf.load(str(p))) == [("relu-64", "accel-sim-host")]
