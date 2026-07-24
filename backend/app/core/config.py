import os
from dataclasses import dataclass

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)
DEFAULT_MAX_VIDEO_SIZE_MB = 200
DEFAULT_MAX_VIDEO_DURATION_SECONDS = 30
DEFAULT_RAW_VIDEO_RETENTION_HOURS = 24
DEFAULT_DERIVED_DATA_RETENTION_DAYS = 7
DEFAULT_SIGNED_URL_TTL_SECONDS = 900


class ConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class ObjectStorageSettings:
    bucket_name: str
    access_key_id: str
    secret_access_key: str
    endpoint_url: str
    region: str
    signed_url_ttl_seconds: int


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


def storage_provider() -> str:
    provider = os.getenv("STORAGE_PROVIDER", "local").strip().lower()
    if provider not in {"local", "s3"}:
        raise ConfigurationError(
            "STORAGE_PROVIDER must be either 'local' or 's3'."
        )
    return provider


def object_storage_settings() -> ObjectStorageSettings:
    required_names = (
        "STORAGE_BUCKET_NAME",
        "STORAGE_ACCESS_KEY_ID",
        "STORAGE_SECRET_ACCESS_KEY",
        "STORAGE_ENDPOINT_URL",
    )
    values = {
        name: (os.getenv(name) or "").strip()
        for name in required_names
    }
    missing_names = [name for name, value in values.items() if not value]
    if missing_names:
        raise ConfigurationError(
            "Missing required object storage environment variables: "
            + ", ".join(missing_names)
        )

    bucket_name = values["STORAGE_BUCKET_NAME"]
    endpoint_url = values["STORAGE_ENDPOINT_URL"].rstrip("/")
    bucket_suffix = f"/{bucket_name}"
    if endpoint_url.endswith(bucket_suffix):
        endpoint_url = endpoint_url[: -len(bucket_suffix)]

    return ObjectStorageSettings(
        bucket_name=bucket_name,
        access_key_id=values["STORAGE_ACCESS_KEY_ID"],
        secret_access_key=values["STORAGE_SECRET_ACCESS_KEY"],
        endpoint_url=endpoint_url,
        region=(os.getenv("STORAGE_REGION") or "auto").strip() or "auto",
        signed_url_ttl_seconds=_positive_int_from_env(
            "SIGNED_URL_TTL_SECONDS",
            DEFAULT_SIGNED_URL_TTL_SECONDS,
        ),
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
