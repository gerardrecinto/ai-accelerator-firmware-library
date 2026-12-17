#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check out the dependencies of one component at the SHAs pinned in a manifest.

  fetch_deps.py driver-if --manifest sdk-manifest.json --into ..
Used by a split component repo's Jenkinsfile so it builds against exactly the
commits the SDK was tested with.
"""
import argparse
import json
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("component")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--into", required=True)
    ap.add_argument("--base-url", default=os.environ.get("COMPONENT_BASE_URL", ""))
    a = ap.parse_args()
    m = json.load(open(a.manifest))
    for name, pin in m["components"].items():
        if name == a.component:
            continue
        dest = os.path.join(a.into, name)
        src = pin["repo"] if os.path.isdir(pin["repo"]) else "%s/%s.git" % (a.base_url, name)
        if not os.path.isdir(dest):
            subprocess.run(["git", "clone", "-q", src, dest], check=True)
        subprocess.run(["git", "-C", dest, "checkout", "-q", pin["sha"]], check=True)
        print("%s @ %s" % (name, pin["sha"][:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
