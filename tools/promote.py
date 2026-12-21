#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Gate, package and publish an SDK candidate. Keeps the last known-good SDK.

  promote.py package  --manifest M --out DIR --build build/unit --elf build/qemu/hwtest.elf
  promote.py promote  --manifest M --results R --package P --repo artifacts/repo [--sbom S]

A candidate is promoted only if every lane passed and the manifest is a
compatible set. Published versions are immutable: never overwritten. Publishing
holds a lock, and --expect-baseline refuses to replace a known-good that moved.
"""
import argparse
import contextlib
import gzip
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time

sys.path.insert(0, os.path.dirname(__file__))
import sdk  # noqa: E402

REQUIRED_LANES = ["api", "unit", "asan", "tsan", "qemu"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def make_sbom(m, root):
    """CycloneDX 1.5: the four components, their dependencies and every packaged file."""
    comps = [{"type": "library", "bom-ref": n, "name": n, "version": c["version"],
              "licenses": [{"license": {"id": "Apache-2.0"}}],
              "hashes": [{"alg": "SHA-256", "content": c["sha256"]}],
              "properties": [{"name": "git:commit", "value": c["sha"]}]}
             for n, c in sorted(m["components"].items())]
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for n in sorted(fn):
            rel = os.path.relpath(os.path.join(dp, n), root).replace(os.sep, "/")
            comps.append({"type": "file", "bom-ref": rel, "name": rel,
                          "hashes": [{"alg": "SHA-256", "content": sha256(os.path.join(dp, n))}]})
    deps = [{"ref": n, "dependsOn": sorted(c.get("requires", {}))} for n, c in sorted(m["components"].items())]
    deps.insert(0, {"ref": "accel-sdk", "dependsOn": sorted(m["components"])})
    return {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
            "metadata": {"timestamp": m["created"],
                         "component": {"type": "library", "bom-ref": "accel-sdk", "name": "accel-sdk",
                                       "version": m["sdk_version"]}},
            "components": comps, "dependencies": deps}


def add_to_tar(t, path, arcname):
    """Fixed mtime, owner and mode so the same inputs give the same bytes."""
    ti = t.gettarinfo(path, arcname=arcname)
    ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, "", ""
    ti.mode = 0o755 if ti.isdir() or path.endswith(".elf") else 0o644
    if ti.isreg():
        with open(path, "rb") as f:
            t.addfile(ti, f)
    else:
        t.addfile(ti)


def cmd_package(a):
    m = json.load(open(a.manifest))
    name = "accel-sdk-%s" % m["sdk_version"]
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, name + ".tar.gz")
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, name)
        for c in sdk.COMPONENTS:
            inc = os.path.join(sdk.ROOT, "components", c, "include")
            shutil.copytree(inc, os.path.join(root, "include"), dirs_exist_ok=True)
        os.makedirs(os.path.join(root, "lib"))
        for lib in subprocess.run(["find", a.build, "-name", "libaccel_*.a"], capture_output=True,
                                  text=True).stdout.split():
            shutil.copy(lib, os.path.join(root, "lib"))
        if a.elf and os.path.exists(a.elf):
            os.makedirs(os.path.join(root, "firmware"))
            shutil.copy(a.elf, os.path.join(root, "firmware", "hwtest.elf"))
            subprocess.run([a.objcopy, "-O", "binary", a.elf, os.path.join(root, "firmware", "hwtest.bin")],
                           check=True)
        shutil.copy(a.manifest, os.path.join(root, "sdk-manifest.json"))
        sbom = os.path.join(a.out, name + ".cdx.json")
        atomic_write(sbom, make_sbom(m, root))
        shutil.copy(sbom, os.path.join(root, "sbom.cdx.json"))
        # gzip stores a timestamp and file name in its header: pin both
        with open(out, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, \
                tarfile.open(fileobj=gz, mode="w") as t:
            for dp, dn, fn in os.walk(root):
                dn.sort()
                for n in sorted(fn) + [""]:
                    p = os.path.join(dp, n) if n else dp
                    add_to_tar(t, p, os.path.relpath(p, tmp))
    print("packaged", out, sha256(out)[:16])


def atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)  # readers see the old or the new file, never half of one


@contextlib.contextmanager
def repo_lock(repo, timeout=60.0):
    """One publisher at a time. The OS drops the lock if the process dies."""
    os.makedirs(repo, exist_ok=True)
    with open(os.path.join(repo, ".lock"), "a+") as f:
        deadline = time.monotonic() + timeout
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise TimeoutError("another job holds the lock on %s" % repo)
                time.sleep(0.2)
        try:
            yield
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def known_good(repo):
    """The last-known-good entry, or None."""
    p = os.path.join(repo, "last-known-good.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def reject(repo, version, reasons):
    d = os.path.join(repo, "rejected")
    os.makedirs(d, exist_ok=True)
    atomic_write(os.path.join(d, version + ".json"), {"sdk_version": version, "reasons": reasons})
    print("REJECTED %s" % version)
    for r in reasons:
        print("  - " + r)
    lkg = os.path.join(repo, "last-known-good.json")
    if os.path.exists(lkg):
        print("last known-good stays: " + json.load(open(lkg))["sdk_version"])
    return 1


def cmd_promote(a):
    with repo_lock(a.repo):
        return publish(a)


def publish(a):
    m = json.load(open(a.manifest))
    version = m["sdk_version"]
    results = json.load(open(a.results))["lanes"]
    os.makedirs(a.repo, exist_ok=True)
    reasons = ["manifest: " + p for p in sdk.verify(m, getattr(a, "source", None))]
    for lane in REQUIRED_LANES:
        st = results.get(lane, {}).get("status", "missing")
        if st != "pass":
            reasons.append("lane %s is %s" % (lane, st))
    expect = getattr(a, "expect_baseline", None)
    current = (known_good(a.repo) or {}).get("sdk_version", "")
    if expect is not None and expect != current:
        reasons.append("baseline moved: validated against %s, known-good is now %s. Run again"
                       % (expect or "none", current or "none"))
    if reasons:
        return reject(a.repo, version, reasons)

    dest = os.path.join(a.repo, "sdk", version)
    if os.path.exists(dest):
        return reject(a.repo, version, ["version %s is already published and immutable" % version])
    # fill a staging folder, then rename: a crash never leaves a half published version
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    staging = tempfile.mkdtemp(prefix=".staging-", dir=os.path.dirname(dest))
    files = {}
    sources = [(a.package, os.path.basename(a.package)), (a.manifest, "sdk-manifest.json"),
               (a.results, "results.json")]
    if getattr(a, "sbom", None):
        sources.append((a.sbom, "sbom.cdx.json"))
    for src, name in sources:
        shutil.copy(src, os.path.join(staging, name))
        files[name] = sha256(os.path.join(staging, name))
    release = {"sdk_version": version, "source_commit": m.get("source_commit"), "baseline": current or None,
               "components": {c: {k: v[k] for k in ("sha", "version", "abi", "requires", "sha256") if k in v}
                              for c, v in m["components"].items()},
               "artifacts": dict(files)}
    atomic_write(os.path.join(staging, "release-manifest.json"), release)
    files["release-manifest.json"] = sha256(os.path.join(staging, "release-manifest.json"))
    with open(os.path.join(staging, "SHA256SUMS"), "w") as f:
        for n, h in sorted(files.items()):
            f.write("%s  %s\n" % (h, n))
    os.chmod(staging, 0o755)
    os.rename(staging, dest)
    for n in os.listdir(dest):
        os.chmod(os.path.join(dest, n), stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    os.chmod(dest, stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)

    entry = {"sdk_version": version, "components": {c: v["sha"] for c, v in m["components"].items()}}
    atomic_write(os.path.join(a.repo, "last-known-good.json"), entry)
    with open(os.path.join(a.repo, "history.jsonl"), "a") as f:
        f.write(json.dumps(entry) + "\n")
    print("PROMOTED %s -> %s" % (version, dest))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("package")
    p.add_argument("--manifest", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--build", default="build/unit")
    p.add_argument("--elf")
    p.add_argument("--objcopy", default="arm-none-eabi-objcopy")
    p.set_defaults(fn=cmd_package)
    p = sub.add_parser("promote")
    p.add_argument("--manifest", required=True)
    p.add_argument("--results", required=True)
    p.add_argument("--package", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--sbom")
    p.add_argument("--expect-baseline", help="refuse unless this is still the known-good version ('' = none)")
    p.set_defaults(fn=cmd_promote)
    a = ap.parse_args()
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
