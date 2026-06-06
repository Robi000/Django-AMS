from __future__ import annotations

from rest_framework.routers import SimpleRouter

from .views import (
    PublicationCategoryViewSet,
    PublicationReactionViewSet,
    PublicationTagViewSet,
    PublicationViewSet,
)

router = SimpleRouter()
router.register(
    "categories", PublicationCategoryViewSet, basename="publication-category"
)
router.register("tags", PublicationTagViewSet, basename="publication-tag")
router.register(
    "reactions", PublicationReactionViewSet, basename="publication-reaction"
)
router.register("", PublicationViewSet, basename="publication")

urlpatterns = router.urls
