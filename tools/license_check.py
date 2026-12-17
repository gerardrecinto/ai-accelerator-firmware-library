#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Every source file carries an SPDX tag, and only licenses we allow appear.

  tools/license_check.py            check (CI)
  tools/license_check.py --add      add the default tag to files that have none
"""
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ALLOWED = {"Apache-2.0", "MIT", "BSD-3-Clause"}
DEFAULT = "Apache-2.0"
EXT = {".c": "//", ".h": "//", ".cpp": "//", ".hpp": "//", ".py": "#", ".sh": "#", ".ld": "/*"}
SKIP = ("dashboard/builds/migrations/", "site/vendor/")
TAG = re.compile(r"SPDX-License-Identifier:\s*([A-Za-z0-9.\-+ ()]+)")


def files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for f in out.splitlines():
        if os.path.splitext(f)[1] in EXT and not f.startswith(SKIP) and os.path.exists(os.path.join(ROOT, f)):
            yield f


def main():
    add = "--add" in sys.argv
    missing, bad = [], []
    for f in files():
        p = os.path.join(ROOT, f)
        text = open(p, errors="replace").read()
        m = TAG.search("\n".join(text.splitlines()[:5]))
        if not m:
            if add:
                c = EXT[os.path.splitext(f)[1]]
                line = ("/* SPDX-License-Identifier: %s */\n" if c == "/*" else "%s SPDX-License-Identifier: %s\n")
                line = line % ((DEFAULT,) if c == "/*" else (c, DEFAULT))
                lines = text.splitlines(keepends=True)
                i = 1 if lines and lines[0].startswith("#!") else 0
                lines.insert(i, line)
                open(p, "w").write("".join(lines))
            else:
                missing.append(f)
        elif m.group(1).strip() not in ALLOWED:
            bad.append((f, m.group(1).strip()))
    for f in missing:
        print("no SPDX tag: " + f)
    for f, l in bad:
        print("license not allowed (%s): %s" % (l, f))
    if not missing and not bad:
        print("license check: all source files tagged with an allowed license")
    return 1 if missing or bad else 0


if __name__ == "__main__":
    sys.exit(main())
