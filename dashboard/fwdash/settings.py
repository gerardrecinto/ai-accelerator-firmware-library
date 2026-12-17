# SPDX-License-Identifier: Apache-2.0
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DASH_SECRET", "dev-only-not-a-secret")
DEBUG = os.environ.get("DASH_DEBUG", "0") == "1"
ALLOWED_HOSTS = os.environ.get("DASH_HOSTS", "localhost,127.0.0.1,testserver").split(",")
INSTALLED_APPS = ["django.contrib.staticfiles", "builds"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.middleware.common.CommonMiddleware"]
ROOT_URLCONF = "fwdash.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
              "OPTIONS": {"context_processors": []}}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.environ.get("DASH_DB", BASE_DIR / "db.sqlite3")}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "static/"
USE_TZ = True
# POST /api/ingest/ needs this token in the X-Ingest-Token header. Empty = ingest over HTTP disabled.
INGEST_TOKEN = os.environ.get("DASH_INGEST_TOKEN", "")
