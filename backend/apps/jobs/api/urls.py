from __future__ import annotations

from rest_framework.routers import SimpleRouter

from .views import JobCategoryViewSet, JobLocationViewSet, JobPostViewSet

router = SimpleRouter()
router.register("categories", JobCategoryViewSet, basename="job-category")
router.register("locations", JobLocationViewSet, basename="job-location")
router.register("", JobPostViewSet, basename="job")

urlpatterns = router.urls
