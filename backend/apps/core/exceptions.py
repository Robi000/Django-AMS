from collections.abc import Mapping, Sequence

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.views import exception_handler


def _normalize_errors(detail):
    if isinstance(detail, Mapping):
        return {
            str(field): _normalize_errors(messages)
            for field, messages in detail.items()
        }

    if isinstance(detail, Sequence) and not isinstance(detail, (str, bytes)):
        return [_normalize_errors(item) for item in detail]

    if hasattr(detail, "code"):
        return {
            "message": str(detail),
            "code": detail.code,
        }

    return str(detail)


def _default_message(detail):
    if isinstance(detail, Mapping):
        non_field_errors = detail.get("non_field_errors")
        if non_field_errors:
            return " ".join(str(error) for error in non_field_errors)
        return "Validation failed."

    if isinstance(detail, Sequence) and not isinstance(detail, (str, bytes)):
        return " ".join(str(error) for error in detail)

    return str(detail)


def custom_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        try:
            detail = exc.message_dict
        except AttributeError:
            detail = exc.messages
        exc = exceptions.ValidationError(detail)

    if isinstance(exc, Http404):
        exc = exceptions.NotFound()

    response = exception_handler(exc, context)

    if response is None:
        return None

    status_code = response.status_code
    detail = response.data
    error_code = getattr(exc, "default_code", "error")

    if status_code == status.HTTP_400_BAD_REQUEST:
        error_code = "validation_error"

    response.data = {
        "success": False,
        "status_code": status_code,
        "error": {
            "code": error_code,
            "message": _default_message(detail),
            "details": _normalize_errors(detail),
        },
    }

    request = context.get("request")
    request_id = getattr(request, "request_id", None)
    if request_id:
        response.data["request_id"] = request_id

    return response
