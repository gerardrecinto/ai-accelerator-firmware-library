# SPDX-License-Identifier: Apache-2.0
import json
import os
import stat
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import promote  # noqa: E402
import sdk  # noqa: E402


@pytest.fixture
def manifest(tmp_path):
    out = tmp_path / "m.json"
    sdk.cmd_manifest(type("A", (), {"out": str(out), "repos": None, "worktree": True}))
    return out


def good_results():
    return {"lanes": {l: {"status": "pass"} for l in promote.REQUIRED_LANES}}


def run_promote(tmp_path, manifest, results, repo):
    r = tmp_path / "results.json"
    r.write_text(json.dumps(results))
    pkg = tmp_path / "pkg.tar.gz"
    pkg.write_bytes(b"payload")
    return promote.cmd_promote(type("A", (), {"manifest": str(manifest), "results": str(r),
                                              "package": str(pkg), "repo": str(repo)}))


def test_version_ranges():
    assert sdk.in_range("1.2.0", ">=1.0.0,<2.0.0")
    assert not sdk.in_range("2.0.0", ">=1.0.0,<2.0.0")
    assert not sdk.in_range("0.9.9", ">=1.0.0")
    with pytest.raises(ValueError):
        sdk.in_range("1.0.0", "~1.0")


def test_api_hash_ignores_comments_and_whitespace():
    a = {"include/x.h": b"/* c */ int  f(void);\n"}
    b = {"include/x.h": b"int f(void); // other note\n"}
    c = {"include/x.h": b"int f(int);\n"}
    assert sdk.api_hash_of(a) == sdk.api_hash_of(b)
    assert sdk.api_hash_of(a) != sdk.api_hash_of(c)


def test_current_tree_is_compatible(manifest):
    assert sdk.verify(json.loads(manifest.read_text())) == []


def test_abi_mismatch_is_caught(manifest):
    m = json.loads(manifest.read_text())
    m["components"]["comm-fw"]["version"] = "2.0.0"
    problems = sdk.verify(m)
    assert any("comm-fw" in p for p in problems)


def test_missing_component_is_caught(manifest):
    m = json.loads(manifest.read_text())
    del m["components"]["driver-if"]
    assert sdk.verify(m) == ["missing component driver-if"]


def test_promote_then_immutable(tmp_path, manifest):
    repo = tmp_path / "repo"
    assert run_promote(tmp_path, manifest, good_results(), repo) == 0
    version = json.loads(manifest.read_text())["sdk_version"]
    assert json.loads((repo / "last-known-good.json").read_text())["sdk_version"] == version
    published = repo / "sdk" / version
    assert not os.access(published / "SHA256SUMS", os.W_OK) or os.geteuid() == 0
    assert (published / "SHA256SUMS").read_text().count("\n") == 4
    # same version again is refused and does not change last-known-good
    assert run_promote(tmp_path, manifest, good_results(), repo) == 1


def test_failed_lane_keeps_last_known_good(tmp_path, manifest):
    repo = tmp_path / "repo"
    assert run_promote(tmp_path, manifest, good_results(), repo) == 0
    before = (repo / "last-known-good.json").read_text()
    m = json.loads(manifest.read_text())
    m["sdk_version"] = "2099.01.01-deadbeef"
    manifest.write_text(json.dumps(m))
    bad = good_results()
    bad["lanes"]["qemu"]["status"] = "fail"
    assert run_promote(tmp_path, manifest, bad, repo) == 1
    assert (repo / "last-known-good.json").read_text() == before
    assert (repo / "rejected" / "2099.01.01-deadbeef.json").exists()
    assert not (repo / "sdk" / "2099.01.01-deadbeef").exists()


def test_incompatible_manifest_is_not_promoted(tmp_path, manifest):
    repo = tmp_path / "repo"
    m = json.loads(manifest.read_text())
    m["components"]["control-fw"]["version"] = "3.0.0"
    manifest.write_text(json.dumps(m))
    assert run_promote(tmp_path, manifest, good_results(), repo) == 1
    assert not (repo / "last-known-good.json").exists()
