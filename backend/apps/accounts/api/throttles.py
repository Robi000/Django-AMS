from rest_framework.throttling import UserRateThrottle


class LoginThrottle(UserRateThrottle):
    """Throttle repeated login attempts at the API layer."""

    scope = "login"


class RegistrationThrottle(UserRateThrottle):
    """Throttle repeated registration attempts."""

    scope = "registration"


class PasswordResetThrottle(UserRateThrottle):
    """Throttle password reset and verification token requests."""

    scope = "password_reset"
