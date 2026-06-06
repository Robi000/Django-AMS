from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from . import services
from .serializers import (
    EmailVerificationConfirmSerializer,
    EmailVerificationSendSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileSerializer,
    RegisterSerializer,
    UserSummarySerializer,
)
from .throttles import (
    LoginThrottle,
    PasswordResetThrottle,
    RegistrationThrottle,
)


class RegisterView(GenericAPIView):
    """Create an email-only account without granting immediate tokens."""

    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer
    throttle_classes = [RegistrationThrottle]

    @extend_schema(
        request=RegisterSerializer, responses={201: UserSummarySerializer}
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "user": UserSummarySerializer(user).data,
                "email_verification_required": True,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(GenericAPIView):
    """Authenticate by email/password and return JWT tokens."""

    permission_classes = [AllowAny]
    serializer_class = LoginSerializer
    throttle_classes = [LoginThrottle]

    @extend_schema(request=LoginSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.validated_data
        return Response(
            {
                **result["tokens"],
                "user": UserSummarySerializer(result["user"]).data,
            }
        )


class LogoutView(GenericAPIView):
    """Blacklist refresh token and rotate the user's security stamp."""

    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    @extend_schema(request=LogoutSerializer, responses={200: None})
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.logout_user(
            user=request.user,
            refresh_token=serializer.validated_data["refresh"],
            request=request,
        )
        return Response({"detail": "Logged out successfully."})


class PasswordResetRequestView(GenericAPIView):
    """Generate a password reset token package."""

    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(request=PasswordResetRequestSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        delivery = services.request_password_reset(
            email=serializer.validated_data["email"]
        )
        return Response(services.build_token_delivery_response(delivery))


class PasswordResetConfirmView(GenericAPIView):
    """Confirm password reset with uid/token/new password."""

    permission_classes = [AllowAny]
    serializer_class = PasswordResetConfirmSerializer
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(request=PasswordResetConfirmSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            services.confirm_password_reset(**serializer.validated_data)
        except DjangoValidationError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Password reset successfully."})


class EmailVerificationSendView(GenericAPIView):
    """Generate an email verification token package."""

    permission_classes = [IsAuthenticated]
    serializer_class = EmailVerificationSendSerializer
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(request=EmailVerificationSendSerializer)
    def post(self, request, *args, **kwargs):
        delivery = services.request_email_verification(user=request.user)
        return Response(services.build_token_delivery_response(delivery))


class EmailVerificationConfirmView(GenericAPIView):
    """Confirm email verification with uid/token."""

    permission_classes = [AllowAny]
    serializer_class = EmailVerificationConfirmSerializer

    @extend_schema(request=EmailVerificationConfirmSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = services.confirm_email_verification(
                **serializer.validated_data
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"user": UserSummarySerializer(user).data})


class ProfileView(GenericAPIView):
    """Read or update the authenticated user's profile fields."""

    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer

    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(request.user.profile)
        return Response(serializer.data)

    @extend_schema(request=ProfileSerializer)
    def put(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            request.user.profile,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


__all__ = [
    "EmailVerificationConfirmView",
    "EmailVerificationSendView",
    "LoginView",
    "LogoutView",
    "PasswordResetConfirmView",
    "PasswordResetRequestView",
    "ProfileView",
    "RegisterView",
    "TokenRefreshView",
    "TokenVerifyView",
]
