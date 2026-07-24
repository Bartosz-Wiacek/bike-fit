import pytest

from app.core.config import (
    DEFAULT_ALLOWED_ORIGINS,
    DEFAULT_MAX_VIDEO_DURATION_SECONDS,
    DEFAULT_MAX_VIDEO_SIZE_MB,
    allowed_origins,
    max_video_duration_seconds,
    max_video_size_bytes,
    max_video_size_mb,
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
