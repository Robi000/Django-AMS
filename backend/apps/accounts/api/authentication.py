from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


class SecurityStampJWTAuthentication(JWTAuthentication):
    """JWT authentication that honors user security-stamp rotation."""

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        token_stamp = validated_token.get("security_stamp")

        if token_stamp and token_stamp != str(user.security_stamp):
            raise AuthenticationFailed(
                "Token has been invalidated.",
                code="token_invalidated",
            )

        if not token_stamp:
            raise AuthenticationFailed(
                "Token is missing security stamp.",
                code="token_missing_security_stamp",
            )

        return user
