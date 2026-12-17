# SPDX-License-Identifier: Apache-2.0
"""Simulated hardware workers. Each one produces a JSON report."""
import json
import random
import re
import subprocess
import time

HW_LINE = re.compile(r"^\[(PASS|FAIL)\] (.+)$")


def parse_hwtest_output(text, device):
    """Turn the [PASS]/[FAIL] lines printed by hwtest_host or QEMU into result dicts."""
    out = []
    for line in text.splitlines():
        m = HW_LINE.match(line.strip())
        if m:
            out.append({"suite": "hw", "name": m.group(2), "device": device,
                        "status": "pass" if m.group(1) == "PASS" else "fail"})
    return out


def run_binary(binary, device, timeout=60):
    p = subprocess.run([binary], capture_output=True, text=True, timeout=timeout)
    return json.dumps({"worker": device, "device": device, "results": parse_hwtest_output(p.stdout, device)})


def synthetic(worker, seed, tests=12, delay=0.0, hang=False, garbage=False, retries=True):
    """A fake lab machine. Deterministic for a given seed."""
    rng = random.Random(seed)
    if hang:
        time.sleep(30)  # stuck on a bad board; the collector must not wait for this
    time.sleep(delay)
    if garbage:
        return "{this is not json"
    res = []
    for i in range(tests):
        name = "t%02d" % i
        status = "fail" if rng.random() < 0.15 else "pass"
        res.append({"suite": "hw", "name": name, "device": worker, "status": status, "attempt": 1})
        if status == "fail" and retries and rng.random() < 0.7:
            res.append({"suite": "hw", "name": name, "device": worker, "status": "pass", "attempt": 2})
    # every lab also reports the same smoke test name under another suite
    res.append({"suite": "smoke", "name": "t00", "device": worker, "status": "pass", "attempt": 1})
    return json.dumps({"worker": worker, "device": worker, "results": res})
