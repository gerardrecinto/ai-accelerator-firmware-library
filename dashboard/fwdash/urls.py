# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from builds import views

urlpatterns = [
    path("", views.index, name="index"),
    path("sdk/<str:version>/", views.sdk_page, name="sdk"),
    path("api/sdks/", views.api_sdks),
    path("api/sdks/<str:version>/", views.api_sdk),
    path("api/lane-runs/", views.api_lane_runs),
    path("api/ingest/", views.api_ingest),
]
