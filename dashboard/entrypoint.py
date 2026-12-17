# SPDX-License-Identifier: Apache-2.0
"""Container entrypoint: migrate the SQLite file, then hand over to gunicorn.

No shell in the image, so this is plain Python. A secret key is generated for this
run if DASH_SECRET is not set (sessions are not used, so nothing breaks on restart).
"""
import os
import secrets
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fwdash.settings")
if not os.environ.get("DASH_SECRET"):
    os.environ["DASH_SECRET"] = secrets.token_urlsafe(48)
    print("DASH_SECRET not set: generated one for this run", flush=True)
if not os.environ.get("DASH_INGEST_TOKEN"):
    print("DASH_INGEST_TOKEN not set: POST /api/ingest/ is disabled", flush=True)

import django  # noqa: E402
from django.core.management import call_command  # noqa: E402

django.setup()
call_command("migrate", interactive=False, verbosity=0)
os.execv(sys.executable, [sys.executable, "-m", "gunicorn", "fwdash.wsgi:application",
                          "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-"])
