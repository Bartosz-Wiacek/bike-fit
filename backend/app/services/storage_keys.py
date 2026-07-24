from app.schemas import FrameType


def fit_prefix(fit_id: str) -> str:
    return f"fits/{fit_id}"


def source_video_key(fit_id: str, extension: str) -> str:
    return f"{fit_prefix(fit_id)}/source/video.{extension}"


def frame_key(fit_id: str, filename: str) -> str:
    return f"{fit_prefix(fit_id)}/frames/{filename}"


def overlay_key(fit_id: str, frame_type: FrameType) -> str:
    return f"{fit_prefix(fit_id)}/overlays/{frame_type}.jpg"


def metadata_key(fit_id: str, filename: str) -> str:
    return f"{fit_prefix(fit_id)}/metadata/{filename}"


def media_url(key: str) -> str:
    prefix = "fits/"
    if not key.startswith(prefix):
        raise ValueError("Media object keys must start with 'fits/'.")
    return f"/static/fits/{key[len(prefix):]}"
