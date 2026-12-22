#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write site/index.html from site/index.template.html.

Data on the page is real: the QEMU run is site/hwtest.log, the regression results are
regress/report.json, the SDK pipeline output is
site/sdk-demo.log (trimmed from `make integrate-demo`), the modules come from modules/*/README.md.
  tools/build_site.py          write the page
  tools/build_site.py --check  fail if the committed page is stale
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = "https://github.com/gerardrecinto/ai-accelerator-firmware-library"


def j(obj):
    return json.dumps(obj).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def modules():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "modules", "[0-9][0-9]-*", "README.md"))):
        text = open(p).read()
        d = os.path.basename(os.path.dirname(p))
        title = re.match(r"# Module (\d+): (.+)", text)
        aid = re.search(r"\*\*Memory aid:\*\* \*\*([^*]+)\*\*", text)
        out.append({"n": title.group(1), "title": title.group(2), "aid": aid.group(1) if aid else "", "dir": d})
    return out


def build():
    rep = json.load(open(os.path.join(ROOT, "regress", "report.json")))
    lanes = ["api", "unit", "asan", "tsan", "qemu"]
    patches = []
    for p in rep["patches"]:
        s = rep["singles"][p["id"]]
        best = min(((r["priority"], r["first_failure"]) for r in s.values() if r["status"] == "fail"), default=(0, ""))
        patches.append({"id": p["id"], "component": p["component"], "bug": p["bug"], "summary": p["summary"],
                        "lanes": {l: s[l]["status"] for l in lanes}, "sig": best[1],
                        "flaky": p.get("flaky_lanes", [])})
    hist = [{"sha": c[0][:8], "msg": c[1], "cul": any(c[0] == x["sha"] for x in rep["culprits"])} for c in rep["history"]]
    log = [ln for ln in open(os.path.join(ROOT, "site", "hwtest.log")).read().splitlines() if ln.strip()]
    demo = open(os.path.join(ROOT, "site", "sdk-demo.log"), encoding="utf-8").read().strip()
    demo = demo.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    mods = modules()
    cards = "".join(
        f'<a class="card mod rv" href="{REPO}/tree/main/modules/{m["dir"]}"><span class="n">MODULE {m["n"]}</span>'
        f'<h3>{m["title"].split(":")[0].split(",")[0]}</h3><p>{m["aid"]}</p></a>' for m in mods)
    tpl = open(os.path.join(ROOT, "site", "index.template.html"), encoding="utf-8").read()
    page = (tpl.replace("{{CSS}}", open(os.path.join(ROOT, "site", "theme.css")).read())
            .replace("{{COMMON}}", open(os.path.join(ROOT, "site", "common.js")).read())
            .replace("{{PATCHES}}", j({"patches": patches, "lanes": lanes, "hist": hist, "steps": rep["bisect_steps"],
                                       "culprits": len(rep["culprits"]), "combos": len(rep["combos"])}))
            .replace("{{LOG}}", j(log)).replace("{{MODULES}}", cards).replace("{{SDKLOG}}", demo).replace("{{REPO}}", REPO))
    if "{{" in page:
        raise SystemExit("unreplaced placeholder")
    return page


if __name__ == "__main__":
    out = os.path.join(ROOT, "site", "index.html")
    page = build()
    if "--check" in sys.argv:
        same = os.path.exists(out) and open(out, encoding="utf-8").read() == page
        print("site/index.html is up to date" if same else "site/index.html is stale: run python3 tools/build_site.py")
        sys.exit(0 if same else 1)
    open(out, "w", encoding="utf-8").write(page)
    print("wrote", out, len(page), "bytes")
