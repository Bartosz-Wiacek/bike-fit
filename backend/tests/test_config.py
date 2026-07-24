import pytest

from app.core.config import (
    DEFAULT_ALLOWED_ORIGINS,
    DEFAULT_MAX_VIDEO_DURATION_SECONDS,
    DEFAULT_MAX_VIDEO_SIZE_MB,
    ConfigurationError,
    allowed_origins,
    max_video_duration_seconds,
    max_video_size_bytes,
    max_video_size_mb,
    object_storage_settings,
    storage_provider,
)


def test_allowed_origins_uses_local_defaults_when_env_is_unset(monkeypatch):
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)

    assert allowed_origins() == list(DEFAULT_ALLOWED_ORIGINS)


def test_allowed_origins_uses_configured_comma_separated_values(monkeypatch):
    monkeypatch.setenv(
        "ALLOWED_ORIGINS",
        " https://bike-fit.example.com,https://preview.example.com,"
        "https://bike-fit.example.com ",
    )

    assert allowed_origins() == [
        "https://bike-fit.example.com",
        "https://preview.example.com",
    ]


def test_allowed_origins_allows_an_explicit_empty_list(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", " , ")

    assert allowed_origins() == []


def test_upload_limits_use_local_defaults_when_env_is_unset(monkeypatch):
    monkeypatch.delenv("MAX_VIDEO_SIZE_MB", raising=False)
    monkeypatch.delenv("MAX_VIDEO_DURATION_SECONDS", raising=False)

    assert max_video_size_mb() == DEFAULT_MAX_VIDEO_SIZE_MB
    assert max_video_size_bytes() == DEFAULT_MAX_VIDEO_SIZE_MB * 1024 * 1024
    assert max_video_duration_seconds() == DEFAULT_MAX_VIDEO_DURATION_SECONDS


def test_upload_limits_use_configured_values(monkeypatch):
    monkeypatch.setenv("MAX_VIDEO_SIZE_MB", "150")
    monkeypatch.setenv("MAX_VIDEO_DURATION_SECONDS", "25")

    assert max_video_size_mb() == 150
    assert max_video_size_bytes() == 150 * 1024 * 1024
    assert max_video_duration_seconds() == 25


@pytest.mark.parametrize("value", ["", "invalid", "0", "-1"])
def test_upload_limits_fall_back_for_invalid_values(monkeypatch, value):
    monkeypatch.setenv("MAX_VIDEO_SIZE_MB", value)
    monkeypatch.setenv("MAX_VIDEO_DURATION_SECONDS", value)

    assert max_video_size_mb() == DEFAULT_MAX_VIDEO_SIZE_MB
    assert max_video_duration_seconds() == DEFAULT_MAX_VIDEO_DURATION_SECONDS


def test_storage_provider_defaults_to_local(monkeypatch):
    monkeypatch.delenv("STORAGE_PROVIDER", raising=False)

    assert storage_provider() == "local"


def test_storage_provider_rejects_unknown_value(monkeypatch):
    monkeypatch.setenv("STORAGE_PROVIDER", "unknown")

    with pytest.raises(ConfigurationError):
        storage_provider()


def test_object_storage_settings_normalize_bucket_endpoint(monkeypatch):
    monkeypatch.setenv("STORAGE_BUCKET_NAME", "bike-fit-production")
    monkeypatch.setenv("STORAGE_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("STORAGE_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setenv(
        "STORAGE_ENDPOINT_URL",
        "https://account.r2.cloudflarestorage.com/bike-fit-production/",
    )
    monkeypatch.setenv("STORAGE_REGION", "auto")
    monkeypatch.setenv("SIGNED_URL_TTL_SECONDS", "600")

    settings = object_storage_settings()

    assert settings.bucket_name == "bike-fit-production"
    assert settings.endpoint_url == "https://account.r2.cloudflarestorage.com"
    assert settings.region == "auto"
    assert settings.signed_url_ttl_seconds == 600


def test_object_storage_settings_report_missing_names(monkeypatch):
    for name in (
        "STORAGE_BUCKET_NAME",
        "STORAGE_ACCESS_KEY_ID",
        "STORAGE_SECRET_ACCESS_KEY",
        "STORAGE_ENDPOINT_URL",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ConfigurationError) as raised:
        object_storage_settings()

    assert "STORAGE_BUCKET_NAME" in str(raised.value)
    assert "STORAGE_SECRET_ACCESS_KEY" in str(raised.value)
