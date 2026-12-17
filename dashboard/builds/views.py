# SPDX-License-Identifier: Apache-2.0
import json
import secrets

from django.conf import settings
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .ingest import ingest, sdk_to_dict
from .models import LaneRun, Sdk


def index(request):
    return render(request, "builds/index.html", {"sdks": Sdk.objects.all()[:50]})


def sdk_page(request, version):
    sdk = get_object_or_404(Sdk, version=version)
    return render(request, "builds/sdk.html", {"sdk": sdk, "pins": sdk.pins.all(), "runs": sdk.lane_runs.all(),
                                                "coverage": sdk.coverage.all()})


def api_sdks(request):
    return JsonResponse({"sdks": [sdk_to_dict(s) for s in Sdk.objects.all()[:100]]})


def api_sdk(request, version):
    return JsonResponse(sdk_to_dict(get_object_or_404(Sdk, version=version), detail=True))


def api_lane_runs(request):
    qs = LaneRun.objects.select_related("sdk").order_by("-sdk__created", "lane")
    for key in ("lane", "status"):
        if request.GET.get(key):
            qs = qs.filter(**{key: request.GET[key]})
    return JsonResponse({"lane_runs": [{"sdk": r.sdk.version, "lane": r.lane, "status": r.status,
                                        "seconds": r.seconds} for r in qs[:200]]})


@csrf_exempt
@require_POST
def api_ingest(request):
    token = settings.INGEST_TOKEN
    if not token or not secrets.compare_digest(request.headers.get("X-Ingest-Token", ""), token):
        return JsonResponse({"error": "missing or wrong X-Ingest-Token"}, status=403)
    try:
        body = json.loads(request.body)
        sdk = ingest(body["manifest"], body.get("results"), body.get("coverage"), body.get("promoted", False))
    except (ValueError, KeyError) as e:
        return JsonResponse({"error": "bad payload: %s" % e}, status=400)
    return JsonResponse(sdk_to_dict(sdk, detail=True), status=201)
