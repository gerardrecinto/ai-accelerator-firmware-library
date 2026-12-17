#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Which components does a patch touch, including everything that depends on them?

  git diff --name-only origin/main...HEAD | tools/affected.py
prints a JSON list, dependencies first. Changes outside components/ (tools, cmake,
platform, Jenkinsfile) can break any build, so they select every component.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sdk  # noqa: E402


def dep_graph():
    g = {}
    for c in sdk.COMPONENTS:
        meta = json.load(open(os.path.join(sdk.ROOT, "components", c, "component.json")))
        g[c] = sorted(meta.get("requires", {}))
    return g


def affected(paths, graph=None):
    graph = graph or dep_graph()
    hit = set()
    for p in paths:
        parts = p.strip().split("/")
        if len(parts) >= 2 and parts[0] == "components" and parts[1] in graph:
            hit.add(parts[1])
        elif p.strip() and not p.startswith(("docs/", "modules/", "site/", "README", "aggregator/")):
            hit.update(graph)  # shared build inputs: everything
    changed = True
    while changed:  # add dependents, transitively
        changed = False
        for c, deps in graph.items():
            if c not in hit and any(d in hit for d in deps):
                hit.add(c)
                changed = True
    # topological order: dependencies first
    out, seen = [], set()

    def visit(c):
        if c in seen:
            return
        seen.add(c)
        for d in graph[c]:
            visit(d)
        if c in hit:
            out.append(c)
    for c in sorted(graph):
        visit(c)
    return out


if __name__ == "__main__":
    print(json.dumps(affected(sys.stdin.read().splitlines())))
