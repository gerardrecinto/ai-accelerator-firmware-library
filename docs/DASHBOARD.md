# Build and coverage page

A small Django app (`dashboard/`, SQLite, no extra packages) shows every SDK build: pinned component SHAs, lane results, coverage per file. It also has a read-only JSON API.

```
cd dashboard
python3 manage.py migrate
python3 manage.py ingest --manifest ../artifacts/sdk-manifest.json --results ../artifacts/results.json \
    --coverage ../artifacts/coverage/gcc/summary.json --promoted
python3 manage.py runserver
```
Open http://127.0.0.1:8000/ . API: `/api/sdks/`, `/api/sdks/<version>/`, `/api/lane-runs/?lane=tsan&status=fail`.

`POST /api/ingest/` takes `{"manifest": ..., "results": ..., "coverage": ...}` with an `X-Ingest-Token` header. It is off unless `DASH_INGEST_TOKEN` is set. The schema is four tables (`python3 manage.py sqlmigrate builds 0001`). Tests: `python3 manage.py test` (5 tests).

Not included: authentication for the pages, a production web server, or importers for commercial static analysis reports.
