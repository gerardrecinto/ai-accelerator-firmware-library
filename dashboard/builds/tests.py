# SPDX-License-Identifier: Apache-2.0
import json

from django.test import TestCase, override_settings

from .ingest import ingest
from .models import Sdk

MANIFEST = {"sdk_version": "2026.12.17-aaaa1111", "mode": "monorepo", "created": "2026-12-17T00:00:00Z",
            "components": {"comm-fw": {"sha": "a" * 40, "version": "1.0.0", "abi": 1}}}
RESULTS = {"lanes": {"unit": {"status": "pass", "seconds": 3.1}, "tsan": {"status": "pass", "seconds": 3.0}}}
COV = {"files": [{"filename": "components/comm-fw/src/ringbuf.c", "line_percent": 100.0}]}


class Dashboard(TestCase):
    def setUp(self):
        ingest(MANIFEST, RESULTS, COV, promoted=True)

    def test_index_and_detail_pages(self):
        self.assertContains(self.client.get("/"), "2026.12.17-aaaa1111")
        page = self.client.get("/sdk/2026.12.17-aaaa1111/")
        self.assertContains(page, "ringbuf.c")
        self.assertEqual(self.client.get("/sdk/nope/").status_code, 404)

    def test_rest_endpoints(self):
        d = self.client.get("/api/sdks/2026.12.17-aaaa1111/").json()
        self.assertTrue(d["passed"])
        self.assertEqual(d["components"]["comm-fw"]["version"], "1.0.0")
        self.assertEqual(d["coverage"]["gcc:components/comm-fw/src/ringbuf.c"], 100.0)
        runs = self.client.get("/api/lane-runs/?lane=tsan&status=pass").json()["lane_runs"]
        self.assertEqual([r["lane"] for r in runs], ["tsan"])

    def test_one_failing_lane_means_not_passed(self):
        bad = dict(MANIFEST, sdk_version="x-bad")
        ingest(bad, {"lanes": {"unit": {"status": "pass"}, "qemu": {"status": "fail"}}})
        self.assertFalse(Sdk.objects.get(version="x-bad").passed)

    def test_ingest_is_idempotent(self):
        ingest(MANIFEST, RESULTS, COV)
        self.assertEqual(Sdk.objects.count(), 1)
        self.assertEqual(Sdk.objects.get().lane_runs.count(), 2)

    def test_http_ingest_needs_token(self):
        body = json.dumps({"manifest": dict(MANIFEST, sdk_version="x-http")})
        self.assertEqual(self.client.post("/api/ingest/", body, content_type="application/json").status_code, 403)
        with override_settings(INGEST_TOKEN="s3cret"):
            self.assertEqual(self.client.post("/api/ingest/", body, content_type="application/json",
                                              HTTP_X_INGEST_TOKEN="wrong").status_code, 403)
            ok = self.client.post("/api/ingest/", body, content_type="application/json", HTTP_X_INGEST_TOKEN="s3cret")
            self.assertEqual(ok.status_code, 201)
            bad = self.client.post("/api/ingest/", "{nope", content_type="application/json", HTTP_X_INGEST_TOKEN="s3cret")
            self.assertEqual(bad.status_code, 400)
