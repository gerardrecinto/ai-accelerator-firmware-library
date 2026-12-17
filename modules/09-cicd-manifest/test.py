# SPDX-License-Identifier: Apache-2.0
import importlib.util
import sys

v = sys.argv[1] if len(sys.argv) > 1 else "exercise"
spec = importlib.util.spec_from_file_location("impl", "%s/impl.py" % v)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
req = lambda abi=1, lo="1.0.0", hi="2.0.0": {"abi": abi, "min": lo, "max": hi}  # noqa: E731
good = {"a": {"version": "1.0.0", "abi": 1, "requires": {}},
        "b": {"version": "1.4.0", "abi": 1, "requires": {"a": req()}}}
fails = 0


def check(cond, msg):
    global fails
    if not cond:
        print("FAIL:", msg)
        fails += 1


check(m.check_compat(good) == [], "a compatible set has no problems")
miss = {"b": good["b"]}
p = m.check_compat(miss)
check(len(p) == 1 and "b" in p[0] and "a" in p[0], "missing dependency named: %r" % p)
abi = {"a": dict(good["a"], abi=2), "b": good["b"]}
p = m.check_compat(abi)
check(len(p) == 1 and "abi" in p[0], "abi mismatch: %r" % p)
old = {"a": dict(good["a"], version="0.9.0"), "b": good["b"]}
check(len(m.check_compat(old)) == 1, "below min")
new = {"a": dict(good["a"], version="2.0.0"), "b": good["b"]}
check(len(m.check_compat(new)) == 1, "max is exclusive")
edge = {"a": dict(good["a"], version="1.9.9"), "b": good["b"]}
check(m.check_compat(edge) == [], "1.9.9 is inside [1.0.0, 2.0.0)")
cyc = {"a": {"version": "1.0.0", "abi": 1, "requires": {"b": req()}},
       "b": {"version": "1.0.0", "abi": 1, "requires": {"a": req()}}}
p = m.check_compat(cyc)
check(any("cycle" in x for x in p), "cycle detected: %r" % p)
many = {"a": dict(good["a"], abi=2, version="3.0.0"), "b": good["b"]}
check(len(m.check_compat(many)) == 2, "abi and version problems both reported, not just the first")
print("all checks passed" if not fails else "%d check(s) failed" % fails)
sys.exit(1 if fails else 0)
