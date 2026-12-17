#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Regression isolation for the SDK.

Given a known-good baseline revision and a set of patches, this tool

  1. proves the baseline is green,
  2. validates every patch on its own (patches run in parallel),
  3. runs every combination of patches to look for interactions,
  4. rebuilds a commit history with the patches mixed in and uses git bisect,
     repeatedly, to pin every culprit commit,
  5. writes a report with the failing lane, the first failing line and the
     exact commands to reproduce each failure.

  regress/isolate.py --baseline HEAD --out regress/report
"""
import argparse
import concurrent.futures as cf
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import run_lanes  # noqa: E402

SINGLE_LANES = ["api", "unit", "asan", "tsan", "qemu"]
# most specific first: a sanitizer report says more than "a test failed"
SIGNATURES = [
    (r"(AddressSanitizer: [^\n]+)", "asan"),
    (r"(ThreadSanitizer: (?:data race|lock-order-inversion|heap-use-after-free)[^\n]*)", "tsan"),
    (r"(runtime error: [^\n]+)", "ubsan"),
    (r"(API CHANGED in [^\n]+)", "api"),
    (r"(\[FAIL\] [^\n]+)", "hwtest"),
    (r"(HARDFAULT|UNEXPECTED EXCEPTION)", "fault"),
    (r"(timeout after [^\n]+)", "timeout"),
    (r"(\d+ - \w+ \((?:Failed|Subprocess aborted|SEGFAULT|Timeout)[^)]*\))", "ctest"),
    (r"(\[\s+FAILED\s+\][^\n]+)", "test"),
]


def git(*args, cwd, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def clone_at(rev, dest, source=ROOT):
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", source, dest], check=True)
    git("checkout", "-q", rev, cwd=dest)
    return dest


def apply_patches(repo, ids):
    for pid in ids:
        git("apply", os.path.join(ROOT, "regress", "patches", pid + ".patch"), cwd=repo)


def signature(log_path):
    """(priority, text) of the most specific failure line in a lane log."""
    try:
        text = open(log_path, errors="replace").read()
    except OSError:
        return (99, "log missing")
    for prio, (rx, kind) in enumerate(SIGNATURES):
        m = re.search(rx, text)
        if m:
            return (prio, "%s: %s" % (kind, m.group(1).strip()[:140]))
    return (98, "failed, no recognised signature (see log)")


def first_failure(log_path):
    return signature(log_path)[1]


def best_signature(lane_results):
    """The most specific signature across the failing lanes of one run."""
    sigs = [(r["priority"], r["first_failure"]) for r in lane_results.values() if r["status"] == "fail"]
    return min(sigs)[1] if sigs else ""


def run_set(rev, ids, lanes, jobs, tag, workdir):
    d = clone_at(rev, os.path.join(workdir, tag))
    apply_patches(d, ids)
    res = run_lanes.run(lanes, cwd=d, jobs=jobs)
    out = {}
    for lane, r in res.items():
        prio, text = signature(r["log"]) if r["status"] == "fail" else (99, "")
        out[lane] = {"status": r["status"], "seconds": r["seconds"], "priority": prio, "first_failure": text}
    return out


def tool_versions():
    def first(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()[0]
        except Exception:
            return "not installed"
    return {"gcc": first(["gcc", "--version"]), "clang": first(["clang", "--version"]),
            "arm-none-eabi-gcc": first(["arm-none-eabi-gcc", "--version"]),
            "qemu": first(["qemu-system-arm", "--version"]), "cmake": first(["cmake", "--version"])}


def make_history(rev, patch_ids, dest):
    """Baseline + a mixed-up sequence of commits. Returns (repo, base_sha, list of (sha, subject))."""
    clone_at(rev, dest)
    base = git("rev-parse", "HEAD", cwd=dest).stdout.strip()
    git("config", "user.name", "history", cwd=dest)
    git("config", "user.email", "history@example.com", cwd=dest)
    order = []
    benign = 0
    for i, pid in enumerate(patch_ids):
        benign += 1
        order.append(("note", benign))
        order.append(("patch", pid))
    order.append(("note", benign + 1))
    commits = []
    for kind, val in order:
        if kind == "note":
            with open(os.path.join(dest, "CHANGELOG.md"), "a") as f:
                f.write("- housekeeping %d\n" % val)
            git("add", "-A", cwd=dest)
            msg = "docs: housekeeping %d" % val
        else:
            apply_patches(dest, [val])
            git("add", "-A", cwd=dest)
            msg = "apply %s" % val
        git("commit", "-q", "-m", msg, cwd=dest)
        commits.append((git("rev-parse", "HEAD", cwd=dest).stdout.strip(), msg))
    return dest, base, commits


def predicate(repo, excluded, lanes):
    """True if the tree at the current commit passes.

    Known culprits are reverse-applied first so the next bisect round looks for a
    different bug. Commits older than a culprit do not contain it: its reverse
    patch does not apply there, and nothing needs to be undone.
    """
    for diff in excluded:
        check = subprocess.run(["git", "apply", "-R", "--check", "-"], input=diff, text=True, cwd=repo,
                               capture_output=True)
        if check.returncode == 0:
            subprocess.run(["git", "apply", "-R", "-"], input=diff, text=True, cwd=repo, check=True)
    res = run_lanes.run(lanes, cwd=repo, jobs=4)
    ok = all(r["status"] == "pass" for r in res.values())
    git("checkout", "-q", "--", ".", cwd=repo)
    return ok


def bisect_once(repo, good, bad, excluded, lanes):
    git("bisect", "reset", cwd=repo, check=False)
    git("bisect", "start", bad, good, cwd=repo)
    steps = 0
    while True:
        cur = git("rev-parse", "HEAD", cwd=repo).stdout.strip()
        ok = predicate(repo, excluded, lanes)
        steps += 1
        verdict = "good" if ok else "bad"
        out = git("bisect", verdict, cwd=repo).stdout
        if "is the first bad commit" in out:
            first = out.split()[0]
            git("bisect", "reset", "-q", cwd=repo, check=False)
            return first, steps
        if steps > 40:
            git("bisect", "reset", "-q", cwd=repo, check=False)
            return None, steps


def find_all_culprits(repo, base, head, lanes):
    culprits, steps_total = [], 0
    excluded = []
    for _ in range(10):
        git("checkout", "-q", head, cwd=repo)
        if predicate(repo, excluded, lanes):
            break
        sha, steps = bisect_once(repo, base, head, excluded, lanes)
        steps_total += steps
        if not sha:
            break
        git("checkout", "-q", head, cwd=repo)
        culprits.append(sha)
        excluded.append(git("diff", sha + "^", sha, cwd=repo).stdout)
    git("checkout", "-q", head, cwd=repo)
    return culprits, steps_total


def interactions(singles, combos):
    """A lane failing for a set where none of its members fail that lane alone."""
    found = []
    for key, res in combos.items():
        members = key.split("+")
        for lane, r in res.items():
            if r["status"] == "fail" and not any(singles[m][lane]["status"] == "fail" for m in members
                                                 if lane in singles[m]):
                found.append({"patches": members, "lane": lane, "first_failure": r["first_failure"]})
    masked = []
    for key, res in combos.items():
        members = key.split("+")
        for lane, r in res.items():
            if r["status"] == "pass" and any(singles[m][lane]["status"] == "fail" for m in members
                                             if lane in singles[m]):
                masked.append({"patches": members, "lane": lane})
    return found, masked


def write_report(out, rep):
    json.dump(rep, open(out + ".json", "w"), indent=2)
    L = ["# Regression isolation report", "",
         "Baseline: `%s`" % rep["baseline"], "",
         "Toolchain: " + "; ".join("%s" % v for v in rep["tools"].values()), "",
         "## Single patch validation", "",
         "| patch | component | bug class | failing lanes | first failing line |", "|---|---|---|---|---|"]
    for p in rep["patches"]:
        s = rep["singles"][p["id"]]
        failing = [l for l, r in s.items() if r["status"] == "fail"]
        first = best_signature(s)
        L.append("| %s | %s | %s | %s | `%s` |" % (p["id"], p["component"], p["bug"], ", ".join(failing) or "none",
                                                   first.replace("|", "/")))
    L += ["", "## Combinations", "", "%d combinations run. Lane failures not explained by any single member: %s" %
          (len(rep["combos"]), "none observed" if not rep["interactions"] else len(rep["interactions"])), ""]
    for i in rep["interactions"]:
        L.append("- %s fails %s: `%s`" % ("+".join(i["patches"]), i["lane"], i["first_failure"]))
    if rep["masked"]:
        L.append("Lanes that pass in a combination although a member fails them alone: %d (a fault hiding another)" %
                 len(rep["masked"]))
    L += ["", "## git bisect on a mixed history", "",
          "History (oldest first):", ""]
    for sha, msg in rep["history"]:
        L.append("- `%s` %s" % (sha[:8], msg))
    L += ["", "Culprits found in %d bisect steps:" % rep["bisect_steps"], ""]
    for c in rep["culprits"]:
        L.append("- `%s` %s" % (c["sha"][:8], c["subject"]))
    L += ["", "## Reproduce", "", "```", "docker run --rm -v $PWD:/work aiafl:dev bash -c \\",
          "  'regress/repro.sh 03-board-post-unlocked tsan'", "```", ""]
    open(out + ".md", "w").write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default="HEAD")
    ap.add_argument("--out", default=os.path.join(HERE, "report"))
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--skip-combos", action="store_true")
    a = ap.parse_args()
    patches = json.load(open(os.path.join(HERE, "patches.json")))
    ids = [p["id"] for p in patches]
    rev = git("rev-parse", a.baseline, cwd=ROOT).stdout.strip()
    work = tempfile.mkdtemp(prefix="isolate-")
    try:
        print("baseline %s" % rev[:8])
        base_res = run_set(rev, [], SINGLE_LANES, 4, "baseline", work)
        if any(r["status"] != "pass" for r in base_res.values()):
            print("baseline is not green, nothing to compare against:")
            for l, r in base_res.items():
                print("  %-6s %s %s" % (l, r["status"], r["first_failure"]))
            return 2
        print("baseline green on %s" % ", ".join(SINGLE_LANES))

        singles = {}
        with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            futs = {pid: ex.submit(run_set, rev, [pid], SINGLE_LANES, 2, "single-" + pid, work) for pid in ids}
            for pid, f in futs.items():
                singles[pid] = f.result()
        for p in patches:
            bad = [l for l, r in singles[p["id"]].items() if r["status"] == "fail"]
            exp = set(p.get("expect_lanes", []))
            ok = exp <= set(bad) <= exp | set(p.get("flaky_lanes", []))
            note = "" if ok else "   (expected %s)" % ",".join(sorted(exp))
            print("%-34s fails: %s%s" % (p["id"], ",".join(bad) or "none", note))

        combos = {}
        if not a.skip_combos:
            subsets = [c for n in range(2, len(ids) + 1) for c in itertools.combinations(ids, n)]
            with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
                futs = {"+".join(c): ex.submit(run_set, rev, list(c), SINGLE_LANES, 2, "combo-%d" % i, work)
                        for i, c in enumerate(subsets)}
                for k, f in futs.items():
                    combos[k] = f.result()
            print("ran %d combinations" % len(combos))
        inter, masked = interactions(singles, combos)

        hist_dir, base_sha, commits = make_history(rev, ids, os.path.join(work, "history"))
        culprits_sha, steps = find_all_culprits(hist_dir, base_sha, commits[-1][0], ["api", "unit", "asan", "tsan", "qemu"])
        subj = dict(commits)
        culprits = [{"sha": s, "subject": subj.get(s, "?")} for s in culprits_sha]
        print("bisect: %d culprits in %d steps" % (len(culprits), steps))
        for c in culprits:
            print("  %s %s" % (c["sha"][:8], c["subject"]))

        rep = {"baseline": rev, "tools": tool_versions(), "patches": patches, "singles": singles,
               "combos": combos, "interactions": inter, "masked": masked,
               "history": commits, "culprits": culprits, "bisect_steps": steps}
        write_report(a.out, rep)
        print("wrote %s.md and %s.json" % (a.out, a.out))
        found = {c["subject"].replace("apply ", "") for c in culprits}
        return 0 if found == set(ids) else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
