# SPDX-License-Identifier: Apache-2.0
import argparse
import copy
import json
import os
import sys
import threading

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import integrate  # noqa: E402
import promote  # noqa: E402
import sdk  # noqa: E402
from integrate import Job, PipelineError, Result  # noqa: E402


def fake(failing=(), seen=None):
    def run(job):
        if seen is not None:
            seen.append(job.name)
        return Result("fail" if job.name in failing else "pass")
    return run


DIAMOND = [Job("d", ("b", "c")), Job("b", ("a",)), Job("c", ("a",)), Job("a")]


def test_dependencies_run_first():
    seen = []
    integrate.run_dag(DIAMOND, fake(seen=seen), 4)
    assert seen[0] == "a" and seen[-1] == "d"


def test_independent_jobs_run_at_the_same_time():
    gate = threading.Barrier(2, timeout=10)  # breaks if b and c run one after the other

    def run(job):
        if job.name in ("b", "c"):
            gate.wait()
        return Result("pass")
    assert all(r.status == "pass" for r in integrate.run_dag(DIAMOND, run, 2).values())


def test_failure_skips_dependents_only():
    res = integrate.run_dag(DIAMOND, fake(failing={"b"}), 2)
    assert [res[n].status for n in "abcd"] == ["pass", "fail", "pass", "skip"]


@pytest.mark.parametrize("jobs", [[Job("a", ("b",)), Job("b", ("a",))], [Job("a", ("nope",))]])
def test_bad_graph_is_refused(jobs):
    with pytest.raises(PipelineError):
        integrate.topo_order(jobs)


def test_runner_reports_failure_timeout_and_missing_program(tmp_path):
    run = integrate.subprocess_runner(tmp_path, tmp_path / "logs", timeout=1)
    assert run(Job("ok", cmds=((sys.executable, "-c", "pass"),))).status == "pass"
    assert run(Job("bad", cmds=((sys.executable, "-c", "raise SystemExit(3)"),))).status == "fail"
    slow = run(Job("slow", cmds=((sys.executable, "-c", "import time; time.sleep(30)"),)))
    assert slow.status == "fail" and slow.seconds < 10 and "timeout after" in open(slow.log).read()
    assert run(Job("gone", cmds=(("no-such-program",),))).status == "fail"


def test_pipeline_orders_components_for_both_compilers():
    jobs = integrate.pipeline_jobs(integrate.requirements(integrate.Path(ROOT)), ["gcc", "clang"])
    order = integrate.topo_order(jobs)
    for cc in ("gcc", "clang"):
        assert order.index(cc + ":comm-fw") < order.index(cc + ":control-fw") < order.index(cc + ":driver-if")
    assert set(promote.REQUIRED_LANES) <= set(order)
    subset = integrate.with_ancestors(jobs, ["gcc:control-fw"])
    assert sorted(j.name for j in subset) == ["api", "gcc:comm-fw", "gcc:control-fw"]


@pytest.mark.parametrize("bad", range(5))
def test_first_bad_commit(bad):
    commits = list(range(5))
    assert integrate.first_bad(commits, lambda c: c < bad) == bad


BASE = {"components": {"comm-fw": {"version": "1.2.0", "abi": 1, "api_hash": "a", "sha256": "s"}}}


def changed(**kw):
    m = copy.deepcopy(BASE)
    m["components"]["comm-fw"].update(kw)
    return m


@pytest.mark.parametrize("candidate,error", [
    (changed(version="1.1.0"), "went down"),
    (changed(api_hash="b"), "without a version bump"),
    (changed(abi=2, version="1.3.0"), "without a major version bump"),
    ({"components": {}}, "removed"),
])
def test_compare_rejects(candidate, error):
    assert any(error in e for e in integrate.compare(BASE, candidate)[0])


def test_compare_allows_a_fix_and_warns():
    errors, warnings, names = integrate.compare(BASE, changed(sha256="t"))
    assert errors == [] and names == ["comm-fw"] and len(warnings) == 1


def publish(tmp_path, repo, name, expect, epoch, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", str(epoch))
    m = tmp_path / (name + ".json")
    sdk.cmd_manifest(argparse.Namespace(out=str(m), repos=None, worktree=True))
    r = tmp_path / "results.json"
    r.write_text(json.dumps({"lanes": {n: {"status": "pass"} for n in promote.REQUIRED_LANES}}))
    pkg = tmp_path / "pkg.tar.gz"
    pkg.write_bytes(b"x")
    return promote.cmd_promote(argparse.Namespace(manifest=str(m), results=str(r), package=str(pkg),
                                                  repo=str(repo), expect_baseline=expect))


def test_second_job_cannot_replace_a_baseline_it_never_saw(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    assert publish(tmp_path, repo, "a", "", 1_000_000_000, monkeypatch) == 0
    first = promote.known_good(str(repo))
    # second job also started when there was no baseline
    assert publish(tmp_path, repo, "b", "", 1_100_000_000, monkeypatch) == 1
    assert promote.known_good(str(repo)) == first
    assert publish(tmp_path, repo, "c", first["sdk_version"], 1_200_000_000, monkeypatch) == 0
    assert integrate.load_baseline(repo)["sdk_version"] != first["sdk_version"]


def test_edited_baseline_is_detected(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    publish(tmp_path, repo, "a", "", 1_000_000_000, monkeypatch)
    path = repo / "sdk" / promote.known_good(str(repo))["sdk_version"] / "sdk-manifest.json"
    os.chmod(path, 0o644)
    path.write_text(path.read_text() + " ")
    with pytest.raises(PipelineError):
        integrate.load_baseline(repo)


def test_lock_blocks_a_second_holder(tmp_path):
    with promote.repo_lock(str(tmp_path)):
        with pytest.raises(TimeoutError):
            with promote.repo_lock(str(tmp_path), timeout=0.3):
                pass
