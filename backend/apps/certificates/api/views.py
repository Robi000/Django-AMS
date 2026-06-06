from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.certificates import selectors
from apps.certificates.models import Certificate, VerificationResult
from apps.certificates.services import CertificateService

from .filters import CertificateFilter
from .permissions import CertificatePermission
from .serializers import (
    CertificateIssueSerializer,
    CertificateRevokeSerializer,
    CertificateSerializer,
    PublicCertificateVerificationSerializer,
)


class CertificateViewSet(viewsets.ModelViewSet):
    """Certificate issuance, owner access, and committee oversight."""

    permission_classes = [CertificatePermission]
    filterset_class = CertificateFilter
    search_fields = (
        "certificate_code",
        "full_name",
        "certificate_title",
        "issued_for",
        "user__email",
    )
    ordering_fields = ("issued_date", "expiry_date", "created_at", "status")
    ordering = ("-issued_date",)
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Certificate.objects.none()
        return selectors.certificates_visible_to_user(self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return CertificateIssueSerializer
        if self.action == "revoke":
            return CertificateRevokeSerializer
        return CertificateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        certificate = CertificateService.issue_certificate(
            issued_by=request.user,
            request=request,
            **serializer.validated_data,
        )
        return Response(
            CertificateSerializer(
                certificate,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"])
    def my(self, request, *args, **kwargs):
        queryset = selectors.certificate_queryset().filter(user=request.user)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CertificateSerializer(
                page,
                many=True,
                context=self.get_serializer_context(),
            )
            return self.get_paginated_response(serializer.data)

        serializer = CertificateSerializer(
            queryset,
            many=True,
            context=self.get_serializer_context(),
        )
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def revoke(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        certificate = CertificateService.revoke_certificate(
            certificate=self.get_object(),
            revoked_by=request.user,
            reason=serializer.validated_data["reason"],
        )
        return Response(
            CertificateSerializer(
                certificate,
                context=self.get_serializer_context(),
            ).data
        )


class CertificateVerifyView(APIView):
    """Public QR-token certificate verification endpoint."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Certificates"],
        responses={200: PublicCertificateVerificationSerializer},
    )
    def get(self, request, version: str, qr_token: str):
        result = CertificateService.verify_certificate(
            qr_token=qr_token,
            request=request,
        )
        response_status = status.HTTP_200_OK
        if result["verification_result"] == VerificationResult.NOT_FOUND:
            response_status = status.HTTP_404_NOT_FOUND

        serializer = PublicCertificateVerificationSerializer(result)
        return Response(serializer.data, status=response_status)
