import pytest
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.core.validators import (
    validate_file_extension,
    validate_file_size,
)
from config.celery import app as celery_app


@pytest.mark.django_db
def test_api_root_is_public(client):
    response = client.get(reverse("api-root", kwargs={"version": "v1"}))

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["version"] == "v1"


@pytest.mark.django_db
def test_openapi_schema_is_available(client):
    response = client.get(reverse("schema"))

    assert response.status_code == 200


@pytest.mark.django_db
def test_jwt_token_lifecycle(client, django_user_model):
    django_user_model.objects.create_user(
        email="api-user@example.com",
        password="StrongerPass123!",
    )

    obtain_response = client.post(
        reverse("token_obtain_pair", kwargs={"version": "v1"}),
        {"email": "api-user@example.com", "password": "StrongerPass123!"},
        content_type="application/json",
    )

    assert obtain_response.status_code == 200
    payload = obtain_response.json()
    assert payload["access"]
    assert payload["refresh"]

    verify_response = client.post(
        reverse("token_verify", kwargs={"version": "v1"}),
        {"token": payload["access"]},
        content_type="application/json",
    )

    assert verify_response.status_code == 200


@pytest.mark.django_db
def test_exception_handler_standardizes_validation_errors(client):
    response = client.post(
        reverse("token_obtain_pair", kwargs={"version": "v1"}),
        {"email": "", "password": ""},
        content_type="application/json",
    )

    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "validation_error"


def test_environment_settings_loaded():
    assert settings.SECRET_KEY
    assert settings.DATABASES["default"]["ENGINE"] == (
        "django.db.backends.sqlite3"
    )
    assert settings.TIME_ZONE == "Africa/Addis_Ababa"


def test_celery_app_imports_without_worker():
    assert celery_app.main == "environmental_ams"
    assert celery_app.conf.timezone == "Africa/Addis_Ababa"


def test_locmem_cache_works():
    cache.set("foundation-cache-check", "ok", timeout=30)

    assert cache.get("foundation-cache-check") == "ok"


def test_upload_validators_accept_safe_files():
    uploaded_file = SimpleUploadedFile(
        "report.pdf",
        b"sample",
        content_type="application/pdf",
    )

    validate_file_size(uploaded_file)
    validate_file_extension(uploaded_file)


def test_upload_validators_reject_unsafe_extension():
    uploaded_file = SimpleUploadedFile(
        "script.exe",
        b"sample",
        content_type="application/octet-stream",
    )

    with pytest.raises(ValidationError):
        validate_file_extension(uploaded_file)
