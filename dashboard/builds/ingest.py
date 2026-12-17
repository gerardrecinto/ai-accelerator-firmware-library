# SPDX-License-Identifier: Apache-2.0
"""Load a manifest, lane results and coverage summaries into the database."""
import json

from django.db import transaction

from .models import ComponentPin, Coverage, LaneRun, Sdk


@transaction.atomic
def ingest(manifest, results=None, gcovr_summary=None, promoted=False):
    sdk, _ = Sdk.objects.update_or_create(
        version=manifest["sdk_version"],
        defaults={"mode": manifest["mode"], "created": manifest["created"], "promoted": promoted})
    for name, pin in manifest["components"].items():
        ComponentPin.objects.update_or_create(
            sdk=sdk, name=name, defaults={"sha": pin["sha"], "version": pin["version"], "abi": pin["abi"]})
    for lane, r in (results or {}).get("lanes", {}).items():
        LaneRun.objects.update_or_create(sdk=sdk, lane=lane,
                                         defaults={"status": r["status"], "seconds": r.get("seconds", 0)})
    for f in (gcovr_summary or {}).get("files", []):
        Coverage.objects.update_or_create(sdk=sdk, tool="gcc", path=f["filename"],
                                          defaults={"percent": f.get("line_percent", 0.0)})
    return sdk


def sdk_to_dict(sdk, detail=False):
    d = {"version": sdk.version, "mode": sdk.mode, "created": sdk.created, "promoted": sdk.promoted,
         "passed": sdk.passed}
    if detail:
        d["components"] = {p.name: {"sha": p.sha, "version": p.version, "abi": p.abi} for p in sdk.pins.all()}
        d["lanes"] = {r.lane: {"status": r.status, "seconds": r.seconds} for r in sdk.lane_runs.all()}
        d["coverage"] = {"%s:%s" % (c.tool, c.path): round(c.percent, 1) for c in sdk.coverage.all()}
    return d


def load_file(path):
    with open(path) as f:
        return json.load(f)
