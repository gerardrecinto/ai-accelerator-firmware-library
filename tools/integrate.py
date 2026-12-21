#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Known-good SDK integration: validate a commit against the last known-good SDK,
build it as a DAG with every compiler, then publish it or reject it.

  integrate.py run    [--commit REV] [--store DIR]   validate, build, publish or reject
  integrate.py repro  [--commit REV]                 build twice, compare checksums
  integrate.py demo                                  good change, bad change, recovery

Exit code: 0 published or unchanged, 1 rejected, 2 the pipeline itself could not run.
The gate (compare, promote) is this checkout's code. The build and tests are the candidate's.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import logging
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import promote  # noqa: E402
import sdk  # noqa: E402

log = logging.getLogger("integrate")

COMPILERS = {"gcc": ("gcc", "g++"), "clang": ("clang", "clang++")}
JOB_TIMEOUT = 900.0
GIT_TIMEOUT = 120.0
Manifest = Mapping[str, Any]


class PipelineError(RuntimeError):
    """The pipeline cannot run. Says nothing about the candidate."""


@dataclass(frozen=True)
class Job:
    name: str
    deps: tuple[str, ...] = ()
    cmds: tuple[tuple[str, ...], ...] = ()
    env: Mapping[str, str] = field(default_factory=dict)


@dataclass
class Result:
    status: str  # pass | fail | skip
    seconds: float = 0.0
    log: str = ""


Runner = Callable[[Job], Result]


# ---- DAG --------------------------------------------------------------------

def topo_order(jobs: Sequence[Job]) -> list[str]:
    """Job names, dependencies first. Raises on an unknown dependency or a cycle."""
    by_name = {j.name: j for j in jobs}
    order: list[str] = []
    state: dict[str, str] = {}

    def visit(name: str, path: tuple[str, ...]) -> None:
        if name not in by_name:
            raise PipelineError("unknown dependency %r" % name)
        if state.get(name) == "done":
            return
        if state.get(name) == "open":
            raise PipelineError("dependency cycle: %s" % " -> ".join((*path, name)))
        state[name] = "open"
        for dep in by_name[name].deps:
            visit(dep, (*path, name))
        state[name] = "done"
        order.append(name)

    for job in jobs:
        visit(job.name, ())
    return order


def run_dag(jobs: Sequence[Job], runner: Runner, workers: int) -> dict[str, Result]:
    """Run every job as soon as its dependencies pass. Dependents of a failure are skipped."""
    by_name = {j.name: j for j in jobs}
    waiting = topo_order(jobs)
    results: dict[str, Result] = {}
    running: dict[cf.Future[Result], str] = {}
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        while waiting or running:
            for name in list(waiting):
                deps = by_name[name].deps
                if any(d in results and results[d].status != "pass" for d in deps):
                    results[name] = Result("skip")
                    waiting.remove(name)
                elif all(d in results for d in deps):
                    running[pool.submit(runner, by_name[name])] = name
                    waiting.remove(name)
            if not running:
                continue
            done, _ = cf.wait(running, return_when=cf.FIRST_COMPLETED)
            for fut in done:
                name = running.pop(fut)
                results[name] = fut.result()
                log.info("%-4s %-22s %6.1fs", results[name].status, name, results[name].seconds)
    return {j.name: results[j.name] for j in jobs}


def subprocess_runner(cwd: Path, log_dir: Path, timeout: float = JOB_TIMEOUT) -> Runner:
    log_dir.mkdir(parents=True, exist_ok=True)

    def run(job: Job) -> Result:
        start = time.monotonic()
        path = log_dir / (job.name.replace(":", "-") + ".log")
        status = "pass"
        with open(path, "w") as out:
            for cmd in job.cmds:
                left = timeout - (time.monotonic() - start)
                try:
                    proc = subprocess.Popen([c.replace("{root}", str(cwd)) for c in cmd], cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                                            env={**os.environ, **job.env}, start_new_session=True)
                    code = proc.wait(timeout=max(left, 0.1))
                except subprocess.TimeoutExpired:
                    if os.name == "nt":
                        proc.kill()
                    else:
                        os.killpg(proc.pid, signal.SIGKILL)  # the whole build tree, not just the shell
                    proc.wait()
                    out.write("\ntimeout after %.0fs: %s\n" % (timeout, " ".join(cmd)))
                    code = -1
                except OSError as e:
                    out.write("cannot start %s: %s\n" % (cmd[0], e))
                    code = -1
                if code != 0:
                    status = "fail"
                    break
        return Result(status, round(time.monotonic() - start, 1), str(path))

    return run


def pipeline_jobs(requires: Mapping[str, Iterable[str]], compilers: Sequence[str]) -> list[Job]:
    """api gate, then each component per compiler in dependency order, then the test lanes."""
    lane = lambda n: (("tools/lanes.sh", n),)  # noqa: E731
    jobs = [Job("api", cmds=lane("api"))]
    for cc in compilers:
        env = dict(zip(("CC", "CXX"), COMPILERS[cc]))
        for comp, deps in requires.items():
            build = "build/int/%s/%s" % (cc, comp)
            jobs.append(Job(
                "%s:%s" % (cc, comp), ("api", *("%s:%s" % (cc, d) for d in sorted(deps))),
                (("cmake", "-S", "components/" + comp, "-B", build, "-G", "Ninja", "-DACCEL_BUILD_TESTS=ON",
                  "-DACCEL_DEPS_DIR={root}/components", "-DCMAKE_BUILD_TYPE=Debug"),
                 ("cmake", "--build", build), ("ctest", "--test-dir", build, "--output-on-failure")),
                env))
    built = lambda cc: tuple("%s:%s" % (cc, c) for c in requires)  # noqa: E731
    first = compilers[0]
    # "unit" is the build the package takes its libraries from
    jobs.append(Job("unit", built(first), lane("unit"), dict(zip(("CC", "CXX"), COMPILERS[first]))))
    for cc in compilers[1:]:
        build = "build/int/%s/all" % cc
        jobs.append(Job("unit:" + cc, built(cc),
                        (("cmake", "-S", ".", "-B", build, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Debug"),
                         ("cmake", "--build", build), ("ctest", "--test-dir", build, "--output-on-failure")),
                        dict(zip(("CC", "CXX"), COMPILERS[cc]))))
    jobs += [Job("asan", built(first), lane("asan")), Job("tsan", built(first), lane("tsan")),
             Job("qemu", ("%s:driver-if" % first,), lane("qemu"))]
    return jobs


def with_ancestors(jobs: Sequence[Job], names: Iterable[str]) -> list[Job]:
    by_name = {j.name: j for j in jobs}
    keep: set[str] = set()
    todo = list(names)
    while todo:
        name = todo.pop()
        if name not in keep:
            keep.add(name)
            todo.extend(by_name[name].deps)
    return [j for j in jobs if j.name in keep]


# ---- baseline ---------------------------------------------------------------

def git(repo: Path, *args: str) -> str:
    try:
        p = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise PipelineError("git %s: %s" % (args[0], e))
    if p.returncode != 0:
        raise PipelineError("git %s failed: %s" % (" ".join(args), p.stderr.strip()))
    return p.stdout.strip()


def is_ancestor(repo: Path, old: str, new: str) -> bool:
    p = subprocess.run(["git", "merge-base", "--is-ancestor", old, new], cwd=repo, capture_output=True,
                       timeout=GIT_TIMEOUT)
    return p.returncode == 0


def load_baseline(store: Path) -> Manifest | None:
    """The manifest of the last known-good SDK, checked against its SHA256SUMS."""
    entry = promote.known_good(str(store))
    if not entry:
        return None
    folder = store / "sdk" / entry["sdk_version"]
    try:
        sums = dict(line.split("  ", 1)[::-1] for line in (folder / "SHA256SUMS").read_text().splitlines())
        path = folder / "sdk-manifest.json"
        if sums.get("sdk-manifest.json") != promote.sha256(str(path)):
            raise PipelineError("baseline manifest %s does not match its checksum" % path)
        return json.loads(path.read_text())
    except (OSError, ValueError) as e:
        raise PipelineError("cannot read baseline %s: %s" % (entry["sdk_version"], e))


def compare(base: Manifest, cand: Manifest) -> tuple[list[str], list[str], list[str]]:
    """(errors, warnings, changed components) of a candidate against the known-good manifest."""
    errors: list[str] = []
    warnings: list[str] = []
    changed: list[str] = []
    for name, old in sorted(base["components"].items()):
        new = cand["components"].get(name)
        if new is None:
            errors.append("%s was removed" % name)
            continue
        old_v, new_v = sdk.parse_ver(old["version"]), sdk.parse_ver(new["version"])
        if old.get("sha256") != new.get("sha256"):
            changed.append(name)
            if old_v == new_v:
                warnings.append("%s sources changed but VERSION is still %s" % (name, new["version"]))
        if new_v < old_v:
            errors.append("%s version went down: %s -> %s" % (name, old["version"], new["version"]))
        if old["api_hash"] != new["api_hash"] and old_v == new_v:
            errors.append("%s public headers changed without a version bump" % name)
        if old["abi"] != new["abi"] and old_v[0] == new_v[0]:
            errors.append("%s ABI changed %s -> %s without a major version bump" % (name, old["abi"], new["abi"]))
    return errors, warnings, changed


# ---- regression isolation ---------------------------------------------------

def first_bad(commits: Sequence[str], passes: Callable[[str], bool]) -> str:
    """Binary search. commits are oldest first, the parent of commits[0] passes, commits[-1] fails."""
    lo, hi = 0, len(commits) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if passes(commits[mid]):
            lo = mid + 1
        else:
            hi = mid
    return commits[lo]


def remove_tree(path: Path) -> None:
    for p in [path, *path.rglob("*")]:
        if p.is_dir() and not p.is_symlink():
            p.chmod(p.stat().st_mode | stat.S_IWUSR)
    shutil.rmtree(path, ignore_errors=True)


def checkout(source: Path, commit: str, dest: Path) -> Path:
    git(source, "clone", "-q", "--no-hardlinks", str(source), str(dest))
    git(dest, "checkout", "-q", "--detach", commit)
    return dest


def isolate(source: Path, good: str, bad: str, jobs: Sequence[Job], work: Path, out: Path,
            workers: int) -> dict[str, Any]:
    """Which commit after `good` first breaks the failing jobs?"""
    commits = git(source, "rev-list", "--reverse", "--first-parent", "%s..%s" % (good, bad)).splitlines()

    def passes(sha: str) -> bool:
        d = work / ("bisect-" + sha[:12])
        if d.exists():
            remove_tree(d)
        checkout(source, sha, d)
        log.info("bisect: testing %s", sha[:8])
        res = run_dag(jobs, subprocess_runner(d, out / ("bisect-" + sha[:8])), workers)
        remove_tree(d)
        return all(r.status == "pass" for r in res.values())

    if not commits:
        return {"culprit": None, "note": "no commits between known-good and candidate"}
    if not passes(good):
        return {"culprit": None, "note": "known-good commit fails here too: toolchain or flaky test, not this change"}
    sha = first_bad(commits, passes)
    return {"culprit": sha, "subject": git(source, "log", "-1", "--format=%s", sha),
            "files": git(source, "show", "--name-only", "--format=", sha).split(),
            "commits_searched": len(commits), "recover": "git revert %s" % sha}


# ---- run --------------------------------------------------------------------

def requirements(tree: Path) -> dict[str, list[str]]:
    return {c: sorted(json.loads((tree / "components" / c / "component.json").read_text()).get("requires", {}))
            for c in sdk.COMPONENTS}


def check_tools(compilers: Sequence[str]) -> None:
    need = ["git", "cmake", "ctest", "ninja", "make", "arm-none-eabi-gcc", "arm-none-eabi-objcopy",
            "qemu-system-arm", *(COMPILERS[c][0] for c in compilers)]
    missing = [t for t in need if shutil.which(t) is None]
    if missing:
        raise PipelineError("missing tools: %s. Use the container instead: make integrate" % ", ".join(missing))


def tool(tree: Path, script: str, *args: str) -> None:
    """Run one of this checkout's tools against the candidate tree."""
    try:
        p = subprocess.run([sys.executable, str(TOOLS / script), *args], cwd=tree, timeout=JOB_TIMEOUT,
                           env={**os.environ, "ACCEL_ROOT": str(tree)}, capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        raise PipelineError("%s timed out" % script)
    if p.returncode != 0:
        raise PipelineError("%s failed: %s" % (script, (p.stderr or p.stdout).strip()[-2000:]))


def package(tree: Path, manifest: Path, out: Path) -> tuple[Path, Path]:
    tool(tree, "promote.py", "package", "--manifest", str(manifest), "--out", str(out),
         "--build", str(tree / "build" / "unit"), "--elf", str(tree / "build" / "qemu" / "hwtest.elf"))
    return next(out.glob("*.tar.gz")), next(out.glob("*.cdx.json"))


def integrate(source: Path, commit: str, store: Path, out_root: Path, compilers: Sequence[str],
              workers: int) -> int:
    commit = git(source, "rev-parse", "--verify", commit + "^{commit}")
    if git(source, "status", "--porcelain", "--untracked-files=no"):
        log.warning("uncommitted changes are ignored: only commit %s is tested", commit[:8])
    base = load_baseline(store)
    base_version = base["sdk_version"] if base else ""
    log.info("candidate %s, known-good %s", commit[:8], base_version or "none (first publish)")

    with tempfile.TemporaryDirectory(prefix="integrate-") as tmp:
        work = Path(tmp)
        tree = checkout(source, commit, work / "candidate")
        manifest_path = work / "sdk-manifest.json"
        tool(tree, "sdk.py", "manifest", "--out", str(manifest_path))
        cand = json.loads(manifest_path.read_text())
        version = cand["sdk_version"]
        if version == base_version:
            log.info("%s is already the known-good SDK, nothing to do", version)
            return 0
        out = out_root / version
        if out.exists():
            remove_tree(out)
        out.mkdir(parents=True)
        shutil.copy(manifest_path, out / "sdk-manifest.json")

        errors: list[str] = []
        base_commit = base.get("source_commit") if base else None
        if base:
            errors, warnings, changed = compare(base, cand)
            for w in warnings:
                log.warning(w)
            log.info("changed since known-good: %s", ", ".join(changed) or "no component sources")
            if base_commit and not is_ancestor(source, base_commit, commit):
                errors.append("candidate does not contain the known-good commit %s: rebase first" % base_commit[:8])
        if errors:
            promote.reject(str(store), version, errors)
            return 1

        jobs = pipeline_jobs(requirements(tree), compilers)
        results = run_dag(jobs, subprocess_runner(tree, out / "logs"), workers)
        (out / "results.json").write_text(json.dumps({"lanes": {n: asdict(r) for n, r in results.items()}}, indent=2))
        failed = [n for n, r in results.items() if r.status == "fail"]
        if failed:
            for n in failed:
                log.error("%s failed, last lines of %s:\n%s", n, results[n].log,
                          "\n".join(Path(results[n].log).read_text(errors="replace").splitlines()[-12:]))
            reasons = ["%s failed" % n for n in failed]
            if base_commit:
                report = isolate(source, base_commit, commit, with_ancestors(jobs, failed), work, out, workers)
                (out / "regression.json").write_text(json.dumps(report, indent=2) + "\n")
                if report["culprit"]:
                    reasons.append("first bad commit %s %s (%s)" % (report["culprit"][:8], report["subject"],
                                                                    report["recover"]))
                else:
                    reasons.append(report["note"])
            promote.reject(str(store), version, reasons)
            return 1

        tarball, sbom = package(tree, manifest_path, out)
        return promote.cmd_promote(argparse.Namespace(
            manifest=str(manifest_path), results=str(out / "results.json"), package=str(tarball),
            sbom=str(sbom), repo=str(store), source=str(source), expect_baseline=base_version))


def repro(source: Path, commit: str, compilers: Sequence[str], workers: int) -> int:
    """Build the same commit in two different folders and compare the package checksums."""
    commit = git(source, "rev-parse", "--verify", commit + "^{commit}")
    sums = []
    with tempfile.TemporaryDirectory(prefix="repro-") as tmp:
        for name in ("first", "second-longer-path"):
            tree = checkout(source, commit, Path(tmp) / name / "tree")
            jobs = with_ancestors(pipeline_jobs(requirements(tree), compilers[:1]), ["unit", "qemu"])
            res = run_dag(jobs, subprocess_runner(tree, Path(tmp) / name / "logs"), workers)
            if any(r.status != "pass" for r in res.values()):
                log.error("build failed, cannot compare")
                return 1
            manifest = Path(tmp) / name / "sdk-manifest.json"
            tool(tree, "sdk.py", "manifest", "--out", str(manifest))
            tarball, sbom = package(tree, manifest, Path(tmp) / name / "pkg")
            sums.append((promote.sha256(str(tarball)), promote.sha256(str(sbom))))
    log.info("package %s\n         %s", sums[0][0], sums[1][0])
    if sums[0] != sums[1]:
        log.error("NOT reproducible")
        return 1
    log.info("reproducible: identical package and SBOM from two folders")
    return 0


DEMO_PATCH = "02-ring-wrap-overflow"


def demo(source: Path, compilers: Sequence[str], workers: int) -> int:
    """Good change is published, a real bug is rejected and located, the revert is published."""
    with tempfile.TemporaryDirectory(prefix="demo-") as tmp:
        work = Path(tmp)
        repo = checkout(source, git(source, "rev-parse", "HEAD"), work / "repo")
        for k, v in (("user.name", "demo"), ("user.email", "demo@example.com"), ("commit.gpgsign", "false")):
            git(repo, "config", k, v)
        store, out = work / "store", work / "out"

        def commit(message: str, note: str = "") -> None:
            if note:
                with open(repo / "DEMO.md", "a") as f:
                    f.write(note + "\n")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", message)

        def step(title: str, expected: int) -> None:
            log.info("=== %s", title)
            got = integrate(repo, "HEAD", store, out, compilers, workers)
            if got != expected:
                raise PipelineError("demo step %r returned %d, expected %d" % (title, got, expected))

        step("1. publish the current commit as the first known-good", 0)
        good = promote.known_good(str(store))
        commit("docs: before the bug", "a harmless change")
        git(repo, "apply", str(source / "regress" / "patches" / (DEMO_PATCH + ".patch")))
        commit("comm-fw: tune ring wrap")
        bug = git(repo, "rev-parse", "HEAD")
        commit("docs: after the bug", "another harmless change")
        step("2. three new commits, one has a buffer overflow: rejected and located", 1)
        if promote.known_good(str(store)) != good:
            raise PipelineError("demo: known-good changed after a rejected candidate")
        report = json.loads(next(out.glob("*/regression.json")).read_text())
        if report["culprit"] != bug:
            raise PipelineError("demo: blamed %s instead of %s" % (report["culprit"], bug))
        git(repo, "revert", "--no-edit", bug)
        step("3. revert the culprit: published again", 0)
        log.info("demo passed: known-good went %s -> %s", good["sdk_version"],
                 promote.known_good(str(store))["sdk_version"])
        remove_tree(store)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "repro", "demo"])
    ap.add_argument("--source", type=Path, default=TOOLS.parent, help="git repo to integrate")
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--store", type=Path, help="published SDKs (default: <source>/artifacts/repo)")
    ap.add_argument("--out", type=Path, help="logs and reports (default: <source>/artifacts/integration)")
    ap.add_argument("--compilers", default="gcc,clang")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 2))
    a = ap.parse_args(argv)
    logging.basicConfig(format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S", level=logging.INFO,
                        stream=sys.stdout)
    compilers = a.compilers.split(",")
    source = a.source.resolve()
    try:
        unknown = [c for c in compilers if c not in COMPILERS]
        if unknown:
            raise PipelineError("unknown compiler %s, choose from %s" % (unknown, ", ".join(COMPILERS)))
        check_tools(compilers)
        if a.cmd == "demo":
            return demo(source, compilers, a.jobs)
        if a.cmd == "repro":
            return repro(source, a.commit, compilers, a.jobs)
        store = (a.store or source / "artifacts" / "repo").resolve()
        out = (a.out or source / "artifacts" / "integration").resolve()
        return integrate(source, a.commit, store, out, compilers, a.jobs)
    except (PipelineError, TimeoutError) as e:
        log.error("%s", e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
