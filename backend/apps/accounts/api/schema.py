from drf_spectacular.extensions import OpenApiAuthenticationExtension


class SecurityStampJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Expose the security-stamp-aware JWT authenticator as bearer auth."""

    target_class = (
        "apps.accounts.api.authentication.SecurityStampJWTAuthentication"
    )
    name = "jwtAuth"

    def get_security_definition(self, auto_schema):
        """Return the OpenAPI security definition for JWT bearer tokens."""
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
