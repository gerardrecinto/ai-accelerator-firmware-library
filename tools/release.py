#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tags and release branches for components and the SDK.

Naming:
  component tag   <component>/v<version>       e.g. comm-fw/v1.0.0   (at the pinned component SHA)
  SDK tag         sdk/<sdk_version>            e.g. sdk/2026.12.17-ab12cd34
  release branch  release/<major>.<minor>      cut from the pinned SHAs, bug fixes only

  release.py tag    --manifest M [--repos DIR] [--dry-run]
  release.py branch --manifest M --name release/1.0 [--repos DIR] [--dry-run]

Tags are never moved: if a tag exists at a different commit the tool stops.
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def git(repo, *args, check=True):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=check)


def repo_of(manifest, name, repos):
    return os.path.join(repos, name) if repos else ROOT


def plan_tags(m, repos=None):
    plan = [("%s/v%s" % (n, c["version"]), repo_of(m, n, repos), c["sha"], "component %s %s" % (n, c["version"]))
            for n, c in m["components"].items()]
    sdk_repo = os.path.join(repos, "sdk") if repos else ROOT
    plan.append(("sdk/%s" % m["sdk_version"], sdk_repo, "HEAD", "SDK %s" % m["sdk_version"]))
    return plan


def apply_tag(tag, repo, sha, msg, dry):
    existing = git(repo, "rev-parse", "-q", "--verify", "refs/tags/%s^{commit}" % tag, check=False)
    want = git(repo, "rev-parse", sha).stdout.strip()
    if existing.returncode == 0:
        if existing.stdout.strip() == want:
            return "exists   %s (same commit, nothing to do)" % tag
        raise SystemExit("refusing: tag %s already points at %s, not %s" % (tag, existing.stdout.strip()[:8], want[:8]))
    if not dry:
        git(repo, "tag", "-a", tag, want, "-m", msg)
    return "%s %s -> %s" % ("would tag" if dry else "tagged   ", tag, want[:8])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("tag", "branch"):
        p = sub.add_parser(n)
        p.add_argument("--manifest", required=True)
        p.add_argument("--repos")
        p.add_argument("--dry-run", action="store_true")
        if n == "branch":
            p.add_argument("--name", required=True)
    a = ap.parse_args()
    m = json.load(open(a.manifest))
    if a.cmd == "tag":
        for tag, repo, sha, msg in plan_tags(m, a.repos):
            print(apply_tag(tag, repo, sha, msg, a.dry_run))
    else:
        if not a.name.startswith("release/"):
            raise SystemExit("branch name must look like release/<major>.<minor>")
        for n, c in m["components"].items():
            repo = repo_of(m, n, a.repos)
            if git(repo, "rev-parse", "-q", "--verify", "refs/heads/" + a.name, check=False).returncode == 0:
                print("exists   %s in %s" % (a.name, n))
                continue
            if not a.dry_run:
                git(repo, "branch", a.name, c["sha"])
            print("%s %s in %s at %s" % ("would cut" if a.dry_run else "cut      ", a.name, n, c["sha"][:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
