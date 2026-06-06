from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.utils import extend_schema, inline_serializer
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

api_root_response = inline_serializer(
    name="ApiRootResponse",
    fields={
        "name": serializers.CharField(),
        "status": serializers.CharField(),
        "version": serializers.CharField(),
        "schema": serializers.URLField(),
        "swagger": serializers.URLField(),
        "redoc": serializers.URLField(),
        "authentication": serializers.DictField(child=serializers.URLField()),
    },
)


@extend_schema(
    operation_id="api_root",
    tags=["Core"],
    responses={200: api_root_response},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request, version=None):
    return Response(_api_root_payload(request, version))


@extend_schema(exclude=True)
@api_view(["GET"])
@permission_classes([AllowAny])
def service_root(request):
    return Response(_api_root_payload(request, None))


def _api_root_payload(request, version=None):
    active_version = request.version or version or settings.API_DEFAULT_VERSION
    auth_base_path = f"/api/{active_version}/auth"

    return {
        "name": "Environmental AMS API",
        "status": "ready",
        "version": active_version,
        "schema": request.build_absolute_uri("/api/schema/"),
        "swagger": request.build_absolute_uri("/api/docs/"),
        "redoc": request.build_absolute_uri("/api/redoc/"),
        "authentication": {
            "token_obtain": request.build_absolute_uri(
                f"{auth_base_path}/token/"
            ),
            "token_refresh": request.build_absolute_uri(
                f"{auth_base_path}/token/refresh/"
            ),
            "token_verify": request.build_absolute_uri(
                f"{auth_base_path}/token/verify/"
            ),
        },
    }


urlpatterns = [
    path("", service_root, name="service-root"),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
    path("api/<str:version>/", api_root, name="api-root"),
    path(
        "api/<str:version>/auth/",
        include("apps.accounts.api.urls"),
    ),
    path(
        "api/<str:version>/members/",
        include("apps.members.api.urls"),
    ),
    path(
        "api/<str:version>/approvals/",
        include("apps.approvals.api.urls"),
    ),
    path(
        "api/<str:version>/certificates/",
        include("apps.certificates.urls"),
    ),
    path(
        "api/<str:version>/documents/",
        include("apps.documents.urls"),
    ),
    path(
        "api/<str:version>/finance/",
        include("apps.finance.urls"),
    ),
    path(
        "api/<str:version>/publications/",
        include("apps.publications.urls"),
    ),
    path(
        "api/<str:version>/jobs/",
        include("apps.jobs.urls"),
    ),
    path(
        "api/<str:version>/reports/",
        include("apps.reports.urls"),
    ),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
