#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run a firmware ELF on QEMU, capture the serial output, check the result.

Exit code: 0 pass, 1 test failure, 2 timeout or QEMU error.
"""
import argparse
import subprocess
import sys

# ELF e_machine -> (QEMU, its arguments)
MACHINES = {
    40: ("qemu-system-arm", ["-M", "mps2-an385", "-cpu", "cortex-m3",
                             "-semihosting-config", "enable=on,target=native"]),
    243: ("qemu-system-riscv32", ["-M", "virt", "-bios", "none"]),
}


def machine(elf):
    """Pick the board from the CPU the ELF was built for."""
    with open(elf, "rb") as f:
        head = f.read(20)
    if head[:4] != b"\x7fELF":
        raise ValueError("%s is not an ELF file" % elf)
    cpu = int.from_bytes(head[18:20], "little")
    if cpu not in MACHINES:
        raise ValueError("%s is built for CPU %d, this runs Cortex-M3 (40) and RV32 (243)" % (elf, cpu))
    return MACHINES[cpu]


def run(elf, timeout=60, capture=None, extra=()):
    qemu, args = machine(elf)
    cmd = [qemu, *args, "-nographic", "-kernel", elf, *extra]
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
    try:
        rc, out, err = run(a.elf, a.timeout, a.capture)
    except (OSError, ValueError) as e:
        print("qemu_run: %s" % e, file=sys.stderr)
        return 2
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
