from __future__ import annotations

import io
import json
from typing import Any
from urllib.parse import quote, urljoin

import qrcode
from django.core.files.base import ContentFile
from django.utils import timezone


def build_verification_url(
    base_url: str,
    resource_type: str,
    identifier: str,
) -> str:
    """Build a future certificate/document verification URL.

    This helper intentionally avoids QR image generation. Future certificate
    workflows can pass the returned URL to a QR rendering service or library.
    """
    normalized_base = base_url.rstrip("/") + "/"
    path = "verify/{resource_type}/{identifier}/".format(
        resource_type=quote(resource_type.strip().lower()),
        identifier=quote(identifier.strip()),
    )
    return urljoin(normalized_base, path)


def generate_qr_payload(
    resource_type: str,
    identifier: str,
    verification_url: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a serializable payload for future QR code generation."""
    payload: dict[str, Any] = {
        "resource_type": resource_type,
        "identifier": identifier,
        "verification_url": verification_url,
        "issued_at": timezone.now().isoformat(),
    }
    if extra:
        payload["extra"] = extra
    return payload


def generate_certificate_qr_payload(
    certificate_code: str,
    qr_token: str,
) -> dict[str, str]:
    """Return the canonical payload encoded in certificate QR codes."""
    return {
        "certificate_code": certificate_code,
        "qr_token": qr_token,
    }


def generate_qr_png_content(data: str | dict[str, Any]) -> ContentFile:
    """Render QR data into an in-memory PNG suitable for FileField storage."""
    encoded_data = (
        json.dumps(data, separators=(",", ":"), sort_keys=True)
        if isinstance(data, dict)
        else data
    )
    qr_image = qrcode.make(encoded_data)
    buffer = io.BytesIO()
    qr_image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())


def generate_certificate_qr_png_content(
    *,
    certificate_code: str,
    qr_token: str,
    verification_url: str | None = None,
) -> ContentFile:
    """Render a certificate verification QR image as PNG content.

    When a verification URL is supplied, the QR encodes the direct public URL.
    Without a URL, it falls back to the minimal JSON token payload.
    """
    data: str | dict[str, str] = (
        verification_url
        or generate_certificate_qr_payload(
            certificate_code=certificate_code,
            qr_token=qr_token,
        )
    )
    return generate_qr_png_content(data)
