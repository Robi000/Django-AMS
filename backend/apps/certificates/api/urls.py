from __future__ import annotations

from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import CertificateVerifyView, CertificateViewSet

router = SimpleRouter()
router.register("", CertificateViewSet, basename="certificate")

urlpatterns = [
    path(
        "verify/<str:qr_token>/",
        CertificateVerifyView.as_view(),
        name="certificate-verify",
    ),
    *router.urls,
]
