#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Gate, package and publish an SDK candidate. Keeps the last known-good SDK.

  promote.py package  --manifest M --out DIR --build build/unit --elf build/qemu/hwtest.elf
  promote.py promote  --manifest M --results R --package P --repo artifacts/repo

A candidate is promoted only if every lane passed and the manifest is a
compatible set. Published versions are immutable: never overwritten.
"""
import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import sdk  # noqa: E402

REQUIRED_LANES = ["api", "unit", "asan", "tsan", "qemu"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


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
        with tarfile.open(out, "w:gz") as t:
            # fixed mtime and owner so the same inputs give the same bytes
            for dp, dn, fn in os.walk(root):
                dn.sort()
                for n in sorted(fn) + [""]:
                    p = os.path.join(dp, n) if n else dp
                    ti = t.gettarinfo(p, arcname=os.path.relpath(p, tmp))
                    ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, "", ""
                    if ti.isreg():
                        t.addfile(ti, open(p, "rb"))
                    else:
                        t.addfile(ti)
    print("packaged", out, sha256(out)[:16])


def atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)  # readers see the old or the new file, never half of one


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
    m = json.load(open(a.manifest))
    version = m["sdk_version"]
    results = json.load(open(a.results))["lanes"]
    os.makedirs(a.repo, exist_ok=True)
    reasons = ["manifest: " + p for p in sdk.verify(m)]
    for lane in REQUIRED_LANES:
        st = results.get(lane, {}).get("status", "missing")
        if st != "pass":
            reasons.append("lane %s is %s" % (lane, st))
    if reasons:
        return reject(a.repo, version, reasons)

    dest = os.path.join(a.repo, "sdk", version)
    if os.path.exists(dest):
        return reject(a.repo, version, ["version %s is already published and immutable" % version])
    os.makedirs(dest)
    files = {}
    for src, name in ((a.package, os.path.basename(a.package)), (a.manifest, "sdk-manifest.json"),
                      (a.results, "results.json")):
        shutil.copy(src, os.path.join(dest, name))
        files[name] = sha256(os.path.join(dest, name))
    with open(os.path.join(dest, "SHA256SUMS"), "w") as f:
        for n, h in sorted(files.items()):
            f.write("%s  %s\n" % (h, n))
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
    p.set_defaults(fn=cmd_promote)
    a = ap.parse_args()
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
