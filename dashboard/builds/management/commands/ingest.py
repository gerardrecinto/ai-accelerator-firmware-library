# SPDX-License-Identifier: Apache-2.0
from django.core.management.base import BaseCommand

from builds.ingest import ingest, load_file


class Command(BaseCommand):
    help = "ingest --manifest M [--results R] [--coverage gcovr-summary.json] [--promoted]"

    def add_arguments(self, p):
        p.add_argument("--manifest", required=True)
        p.add_argument("--results")
        p.add_argument("--coverage")
        p.add_argument("--promoted", action="store_true")

    def handle(self, *a, **o):
        sdk = ingest(load_file(o["manifest"]), load_file(o["results"]) if o["results"] else None,
                     load_file(o["coverage"]) if o["coverage"] else None, o["promoted"])
        self.stdout.write("ingested %s" % sdk.version)
