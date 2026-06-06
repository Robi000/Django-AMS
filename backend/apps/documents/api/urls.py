from __future__ import annotations

from rest_framework.routers import SimpleRouter

from .views import (
    DocumentCategoryViewSet,
    DocumentDepartmentTagViewSet,
    DocumentViewSet,
)

router = SimpleRouter()
router.register(
    "categories", DocumentCategoryViewSet, basename="document-category"
)
router.register(
    "department-tags",
    DocumentDepartmentTagViewSet,
    basename="document-department-tag",
)
router.register("", DocumentViewSet, basename="document")

urlpatterns = router.urls
