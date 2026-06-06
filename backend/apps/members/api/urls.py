from __future__ import annotations

from rest_framework.routers import SimpleRouter

from .views import (
    MemberDocumentViewSet,
    MembershipApplicationViewSet,
    MembershipRenewalViewSet,
    MembershipTypeViewSet,
    MemberViewSet,
)

router = SimpleRouter()
router.register("types", MembershipTypeViewSet, basename="membership-type")
router.register(
    "applications",
    MembershipApplicationViewSet,
    basename="membership-application",
)
router.register("documents", MemberDocumentViewSet, basename="member-document")
router.register("renewals", MembershipRenewalViewSet, basename="renewal")
router.register("", MemberViewSet, basename="member")

urlpatterns = router.urls
