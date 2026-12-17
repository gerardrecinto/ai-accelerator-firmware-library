#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run a firmware ELF on QEMU, capture the serial output, check the result.

Exit code: 0 pass, 1 test failure, 2 timeout or QEMU error.
"""
import argparse
import subprocess
import sys

QEMU_ARGS = ["-M", "mps2-an385", "-cpu", "cortex-m3", "-nographic",
             "-semihosting-config", "enable=on,target=native"]


def run(elf, timeout=60, capture=None, qemu="qemu-system-arm", extra=()):
    cmd = [qemu, *QEMU_ARGS, "-kernel", elf, *extra]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        return 2, out, "timeout after %ss" % timeout
    out = p.stdout
    if capture:
        with open(capture, "w") as f:
            f.write(out)
    return p.returncode, out, p.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--capture", help="write serial output to this file")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    rc, out, err = run(a.elf, a.timeout, a.capture)
    if not a.quiet:
        sys.stdout.write(out)
    if err:
        sys.stderr.write(err + "\n")
    if rc == 0 and "HWTEST:" not in out:
        print("no HWTEST summary line in output", file=sys.stderr)
        return 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
