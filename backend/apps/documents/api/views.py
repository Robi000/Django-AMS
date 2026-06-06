from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.documents import selectors
from apps.documents.models import (
    Document,
    DocumentCategory,
    DocumentDepartmentTag,
)
from apps.documents.services import (
    AccessService,
    DocumentAccessAction,
    DocumentApprovalService,
    DocumentService,
    DownloadService,
    VersionService,
    VisibilityService,
)

from .filters import DocumentFilter
from .permissions import DocumentPermission, DocumentTaxonomyPermission
from .serializers import (
    DocumentAccessRuleSerializer,
    DocumentCategorySerializer,
    DocumentCreateSerializer,
    DocumentDepartmentTagSerializer,
    DocumentListSerializer,
    DocumentSerializer,
    DocumentUpdateSerializer,
    DocumentVersionSerializer,
    DocumentVersionUploadSerializer,
)


class DocumentViewSet(viewsets.ModelViewSet):
    """Governance-controlled document lifecycle API."""

    permission_classes = [DocumentPermission]
    filterset_class = DocumentFilter
    search_fields = (
        "document_number",
        "title",
        "description",
        "category__name",
        "department_tags__name",
    )
    ordering_fields = ("created_at", "updated_at", "title", "status")
    ordering = ("-created_at",)
    http_method_names = (
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
    )

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Document.objects.none()
        if self.action == "list":
            return VisibilityService.get_visible_documents(self.request.user)
        return selectors.DocumentSelectors.base_queryset().filter(
            is_deleted=False
        )

    def get_serializer_class(self):
        if self.action == "create":
            return DocumentCreateSerializer
        if self.action in {"update", "partial_update"}:
            return DocumentUpdateSerializer
        if self.action == "versions" and self.request.method == "POST":
            return DocumentVersionUploadSerializer
        if self.action == "access":
            return DocumentAccessRuleSerializer
        if self.action == "list":
            return DocumentListSerializer
        return DocumentSerializer

    def retrieve(self, request, *args, **kwargs):
        document = self.get_object()
        AccessService.enforce(
            user=request.user,
            document=document,
            action=DocumentAccessAction.VIEW,
            request=request,
            log_success=True,
        )
        return Response(
            DocumentSerializer(
                document,
                context=self.get_serializer_context(),
            ).data
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = DocumentService.create_document(
            actor=request.user,
            uploaded_file=serializer.validated_data.pop("file"),
            **serializer.validated_data,
        )
        return Response(
            DocumentSerializer(
                document,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        document = self.get_object()
        serializer = self.get_serializer(
            document,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        updated = DocumentService.update_document(
            document=document,
            actor=request.user,
            **serializer.validated_data,
        )
        return Response(
            DocumentSerializer(
                updated,
                context=self.get_serializer_context(),
            ).data
        )

    def destroy(self, request, *args, **kwargs):
        DocumentService.soft_delete_document(
            document=self.get_object(),
            actor=request.user,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"])
    def versions(self, request, *args, **kwargs):
        document = self.get_object()
        if request.method == "GET":
            DocumentService.require_access(
                user=request.user,
                document=document,
                request=request,
                version_history=True,
            )
            return Response(
                DocumentVersionSerializer(
                    document.versions.all(),
                    many=True,
                    context=self.get_serializer_context(),
                ).data
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        version = VersionService.upload_version(
            document=document,
            user=request.user,
            file=serializer.validated_data["file"],
            change_summary=serializer.validated_data.get(
                "change_summary",
                "",
            ),
        )
        return Response(
            DocumentVersionSerializer(
                version,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"])
    def download(self, request, *args, **kwargs):
        return DownloadService.secure_download(
            document_id=self.get_object().id,
            user=request.user,
            request=request,
        )

    @action(detail=True, methods=["post"], url_path="submit-approval")
    def submit_approval(self, request, *args, **kwargs):
        approval_request = DocumentApprovalService.submit_for_approval(
            self.get_object(),
            request.user,
        )
        return Response(
            {
                "approval_request_id": str(approval_request.id),
                "status": approval_request.status,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get", "put", "patch"])
    def access(self, request, *args, **kwargs):
        document = self.get_object()
        rule = document.access_rule
        if request.method == "GET":
            return Response(
                DocumentAccessRuleSerializer(
                    rule,
                    context=self.get_serializer_context(),
                ).data
            )

        partial = request.method == "PATCH"
        serializer = self.get_serializer(
            rule,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        updated_rule = DocumentService.update_access_rule(
            document=document,
            actor=request.user,
            **serializer.validated_data,
        )
        return Response(
            DocumentAccessRuleSerializer(
                updated_rule,
                context=self.get_serializer_context(),
            ).data
        )


class DocumentCategoryViewSet(viewsets.ModelViewSet):
    """Document category taxonomy API."""

    queryset = DocumentCategory.objects.all()
    serializer_class = DocumentCategorySerializer
    permission_classes = [DocumentTaxonomyPermission]
    search_fields = ("name", "description")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)


class DocumentDepartmentTagViewSet(viewsets.ModelViewSet):
    """Document department tag taxonomy API."""

    queryset = DocumentDepartmentTag.objects.all()
    serializer_class = DocumentDepartmentTagSerializer
    permission_classes = [DocumentTaxonomyPermission]
    search_fields = ("name",)
    ordering_fields = ("name", "created_at")
    ordering = ("name",)
