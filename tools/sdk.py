#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""SDK manifest tooling: pin component SHAs, check compatibility, hash the API.

  sdk.py api-hash <component>              print the normalized public header hash
  sdk.py api-check                         fail if a header changed without re-recording
  sdk.py api-record <component>            write the current hash into component.json
  sdk.py manifest --out FILE [--repos DIR] pin the current commit of every component
  sdk.py verify FILE                       check the pins are a compatible set
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

# ACCEL_ROOT lets trusted tooling run against another checkout (tools/integrate.py)
ROOT = os.path.abspath(os.environ.get("ACCEL_ROOT") or os.path.join(os.path.dirname(__file__), ".."))
COMPONENTS = ["comm-fw", "control-fw", "driver-if", "host-os-layer"]
WORKTREE = "WORKTREE"


def sh(*args, cwd=ROOT):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def read_tree(repo, sha, prefix):
    """{relative path: bytes} for files under prefix at sha ('WORKTREE' = disk)."""
    files = {}
    if sha == WORKTREE:
        base = os.path.join(repo, prefix)
        for d, _, names in os.walk(base):
            for n in names:
                p = os.path.join(d, n)
                files[os.path.relpath(p, base)] = open(p, "rb").read()
        return files
    names = sh("git", "ls-tree", "-r", "--name-only", sha, "--", prefix or ".", cwd=repo).splitlines()
    for n in names:
        raw = subprocess.run(["git", "show", "%s:%s" % (sha, n)], cwd=repo, capture_output=True, check=True).stdout
        files[os.path.relpath(n, prefix) if prefix else n] = raw
    return files


def normalize(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return re.sub(r"\s+", " ", src).strip()


def api_hash_of(files):
    h = hashlib.sha256()
    # names use "/" in the hash so a Windows checkout (backslashes) gives the same value as Linux
    posix = {n.replace(os.sep, "/"): n for n in files}
    for name in sorted(n for n in posix if n.startswith("include/")):
        h.update(name.encode())
        h.update(normalize(files[posix[name]].decode()).encode())
    return h.hexdigest()[:16]


def tree_hash_of(files):
    h = hashlib.sha256()
    for name, data in sorted((n.replace(os.sep, "/"), d) for n, d in files.items()):
        h.update(("%s\0%d\0" % (name, len(data))).encode())
        h.update(data)
    return h.hexdigest()


def comp_prefix(repo_mode, name):
    return "" if repo_mode == "multirepo" else "components/%s" % name


def load_component(repo, sha, prefix):
    files = read_tree(repo, sha, prefix)
    meta = json.loads(files["component.json"])
    version = files["VERSION"].decode().strip()
    return meta, version, files


def parse_ver(v):
    return tuple(int(x) for x in v.split("."))


def in_range(version, spec):
    ok = True
    for part in spec.split(","):
        m = re.match(r"^(>=|<=|<|>|==)(\d+\.\d+\.\d+)$", part.strip())
        if not m:
            raise ValueError("bad version spec %r" % spec)
        op, v = m.group(1), parse_ver(m.group(2))
        cur = parse_ver(version)
        ok &= {">=": cur >= v, "<=": cur <= v, "<": cur < v, ">": cur > v, "==": cur == v}[op]
    return ok


def cmd_api_hash(a):
    files = read_tree(ROOT, WORKTREE, comp_prefix("monorepo", a.component))
    print(api_hash_of(files))


def cmd_api_check(_a):
    bad = 0
    for c in COMPONENTS:
        meta, _, files = load_component(ROOT, WORKTREE, comp_prefix("monorepo", c))
        now = api_hash_of(files)
        if now != meta["api_hash"]:
            bad += 1
            print("API CHANGED in %s: recorded %s, headers now hash to %s" % (c, meta["api_hash"], now))
            print("  bump version/abi and run: tools/sdk.py api-record %s" % c)
    if not bad:
        print("api-check: all %d components match their recorded API hash" % len(COMPONENTS))
    return 1 if bad else 0


def cmd_api_record(a):
    p = os.path.join(ROOT, "components", a.component, "component.json")
    meta = json.load(open(p))
    meta["api_hash"] = api_hash_of(read_tree(ROOT, WORKTREE, comp_prefix("monorepo", a.component)))
    json.dump(meta, open(p, "w"), indent=2)
    open(p, "a").write("\n")
    print("recorded", meta["api_hash"])


def cmd_manifest(a):
    mode = "multirepo" if a.repos else "monorepo"
    comps = {}
    times = []
    for c in COMPONENTS:
        repo = os.path.join(a.repos, c) if a.repos else ROOT
        if a.worktree:
            sha = WORKTREE
        else:
            path = "." if a.repos else "components/%s" % c
            sha = sh("git", "log", "-1", "--format=%H", "--", path, cwd=repo)
        meta, version, files = load_component(repo, sha, comp_prefix(mode, c))
        times.append(int(sh("git", "log", "-1", "--format=%ct", "HEAD" if sha == WORKTREE else sha, cwd=repo)))
        comps[c] = {"repo": repo if a.repos else "monorepo:components/%s" % c, "sha": sha,
                    "version": version, "abi": meta["abi"], "api_hash": api_hash_of(files),
                    "requires": meta.get("requires", {}), "sha256": tree_hash_of(files)}
    body = {"mode": mode, "components": comps}
    if not a.repos:
        # platform, tests and tools are build inputs too, so the whole commit identifies the SDK
        body["source_commit"] = sh("git", "rev-parse", "HEAD")
        times.append(int(sh("git", "log", "-1", "--format=%ct", "HEAD")))
    # date from the commits, not the clock: the same sources always give the same version
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH") or max(times))
    now = datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc)
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:8]
    out = {"sdk_version": "%s-%s" % (now.strftime("%Y.%m.%d"), digest),
           "created": now.strftime("%Y-%m-%dT%H:%M:%SZ"), **body}
    json.dump(out, open(a.out, "w"), indent=2)
    open(a.out, "a").write("\n")
    print("wrote %s  sdk_version=%s" % (a.out, out["sdk_version"]))


def verify(manifest, repo_root=None):
    """Return a list of problems, empty if the pinned set is compatible."""
    repo_root = repo_root or ROOT
    problems = []
    mode = manifest["mode"]
    comps = manifest["components"]
    for c in COMPONENTS:
        if c not in comps:
            problems.append("missing component %s" % c)
    if problems:
        return problems
    loaded = {}
    for c in COMPONENTS:
        pin = comps[c]
        repo = pin["repo"] if mode == "multirepo" else repo_root
        try:
            meta, version, files = load_component(repo, pin["sha"], comp_prefix(mode, c))
        except Exception as e:  # unreadable pin
            problems.append("%s: cannot read pinned sha %s (%s)" % (c, pin["sha"][:8], e))
            continue
        loaded[c] = (meta, version)
        if version != pin["version"]:
            problems.append("%s: manifest says %s but VERSION at the pinned sha is %s" % (c, pin["version"], version))
        if "sha256" in pin and pin["sha256"] != tree_hash_of(files):
            problems.append("%s: source checksum does not match the pinned sha" % c)
        now = api_hash_of(files)
        if now != meta["api_hash"]:
            problems.append("%s: public headers changed without re-recording the API hash (recorded %s, now %s)"
                            % (c, meta["api_hash"], now))
        if now != pin["api_hash"]:
            problems.append("%s: pinned api_hash %s does not match headers at that sha (%s)" % (c, pin["api_hash"], now))
    for c, (meta, version) in loaded.items():
        for dep, need in meta.get("requires", {}).items():
            if dep not in loaded:
                problems.append("%s requires unknown component %s" % (c, dep))
                continue
            dmeta, dver = loaded[dep]
            if dmeta["abi"] != need["abi"]:
                problems.append("%s needs %s ABI %d but the pinned %s has ABI %d"
                                % (c, dep, need["abi"], dep, dmeta["abi"]))
            if not in_range(dver, need["version"]):
                problems.append("%s needs %s %s but the pinned version is %s" % (c, dep, need["version"], dver))
    return problems


def cmd_verify(a):
    m = json.load(open(a.manifest))
    problems = verify(m)
    if problems:
        print("manifest %s is NOT compatible:" % m.get("sdk_version", "?"))
        for p in problems:
            print("  - " + p)
        return 1
    print("manifest %s: %d components compatible" % (m["sdk_version"], len(m["components"])))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("api-hash"); p.add_argument("component"); p.set_defaults(fn=cmd_api_hash)
    p = sub.add_parser("api-check"); p.set_defaults(fn=cmd_api_check)
    p = sub.add_parser("api-record"); p.add_argument("component"); p.set_defaults(fn=cmd_api_record)
    p = sub.add_parser("manifest"); p.add_argument("--out", required=True)
    p.add_argument("--repos", help="directory holding one checkout per component (multi-repo mode)")
    p.add_argument("--worktree", action="store_true", help="pin the working tree instead of commits")
    p.set_defaults(fn=cmd_manifest)
    p = sub.add_parser("verify"); p.add_argument("manifest"); p.set_defaults(fn=cmd_verify)
    a = ap.parse_args()
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
