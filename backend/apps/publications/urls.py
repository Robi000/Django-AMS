from __future__ import annotations

from django.urls import include, path

urlpatterns = [
    path("", include("apps.publications.api.urls")),
]
