import os

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)
DEFAULT_MAX_VIDEO_SIZE_MB = 200
DEFAULT_MAX_VIDEO_DURATION_SECONDS = 30
DEFAULT_RAW_VIDEO_RETENTION_HOURS = 24
DEFAULT_DERIVED_DATA_RETENTION_DAYS = 7


def allowed_origins() -> list[str]:
    configured_origins = os.getenv("ALLOWED_ORIGINS")
    if configured_origins is None:
        return list(DEFAULT_ALLOWED_ORIGINS)

    return list(
        dict.fromkeys(
            origin.strip()
            for origin in configured_origins.split(",")
            if origin.strip()
        )
    )


def max_video_size_mb() -> int:
    return _positive_int_from_env("MAX_VIDEO_SIZE_MB", DEFAULT_MAX_VIDEO_SIZE_MB)


def max_video_size_bytes() -> int:
    return max_video_size_mb() * 1024 * 1024


def max_video_duration_seconds() -> int:
    return _positive_int_from_env(
        "MAX_VIDEO_DURATION_SECONDS",
        DEFAULT_MAX_VIDEO_DURATION_SECONDS,
    )


def raw_video_retention_hours() -> int:
    return _positive_int_from_env(
        "RAW_VIDEO_RETENTION_HOURS",
        DEFAULT_RAW_VIDEO_RETENTION_HOURS,
    )


def derived_data_retention_days() -> int:
    return _positive_int_from_env(
        "DERIVED_DATA_RETENTION_DAYS",
        DEFAULT_DERIVED_DATA_RETENTION_DAYS,
    )


def _positive_int_from_env(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default

    try:
        value = int(raw_value)
    except ValueError:
        return default

    return value if value > 0 else default
