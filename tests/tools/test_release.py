# SPDX-License-Identifier: Apache-2.0
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import release  # noqa: E402


def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.name", "t")
    git(tmp_path, "config", "user.email", "t@example.com")
    (tmp_path / "a").write_text("1")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "one")
    return tmp_path


def test_tag_then_same_commit_is_noop(repo):
    sha = git(repo, "rev-parse", "HEAD")
    assert release.apply_tag("comm-fw/v1.0.0", str(repo), sha, "m", False).startswith("tagged")
    assert release.apply_tag("comm-fw/v1.0.0", str(repo), sha, "m", False).startswith("exists")


def test_tag_is_never_moved(repo):
    first = git(repo, "rev-parse", "HEAD")
    release.apply_tag("sdk/x", str(repo), first, "m", False)
    (repo / "a").write_text("2")
    git(repo, "commit", "-qam", "two")
    with pytest.raises(SystemExit):
        release.apply_tag("sdk/x", str(repo), git(repo, "rev-parse", "HEAD"), "m", False)


def test_dry_run_changes_nothing(repo):
    release.apply_tag("t/v1", str(repo), "HEAD", "m", True)
    assert git(repo, "tag") == ""


def test_plan_names():
    m = {"sdk_version": "2026.1.1-ab", "components": {"comm-fw": {"version": "1.2.0", "sha": "x"}}}
    names = [p[0] for p in release.plan_tags(m)]
    assert names == ["comm-fw/v1.2.0", "sdk/2026.1.1-ab"]
