# SPDX-License-Identifier: Apache-2.0
def parse(v):
    return tuple(int(x) for x in v.split("."))


def check_compat(components):
    problems = []
    for name in sorted(components):
        for dep, need in sorted(components[name].get("requires", {}).items()):
            if dep not in components:
                problems.append("%s requires %s, which is missing" % (name, dep))
                continue
            have = components[dep]
            if have["abi"] != need["abi"]:
                problems.append("%s needs %s abi %d but has abi %d" % (name, dep, need["abi"], have["abi"]))
            v = parse(have["version"])
            if v < parse(need["min"]) or v >= parse(need["max"]):
                problems.append("%s needs %s in [%s, %s) but has %s" % (name, dep, need["min"], need["max"], have["version"]))
    state = {}

    def visit(n, path):
        if state.get(n) == 1:
            problems.append("%s is part of a dependency cycle: %s" % (n, " -> ".join(path + [n])))
            return
        if state.get(n) == 2:
            return
        state[n] = 1
        for d in sorted(components[n].get("requires", {})):
            if d in components:
                visit(d, path + [n])
        state[n] = 2

    for n in sorted(components):
        visit(n, [])
    return problems
