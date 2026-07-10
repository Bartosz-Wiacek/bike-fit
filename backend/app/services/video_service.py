import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.api.errors import APIErrorException
from app.schemas import VideoAsset

CHUNK_SIZE_BYTES = 1024 * 1024
DEFAULT_MAX_VIDEO_SIZE_MB = 200
DEFAULT_ALLOWED_EXTENSIONS = {"mp4", "mov", "webm"}


def max_video_size_mb() -> int:
    raw_value = os.getenv("MAX_VIDEO_SIZE_MB", str(DEFAULT_MAX_VIDEO_SIZE_MB))
    try:
        return int(raw_value)
    except ValueError:
        return DEFAULT_MAX_VIDEO_SIZE_MB


def max_video_size_bytes() -> int:
    return max_video_size_mb() * 1024 * 1024


class VideoService:
    def __init__(self, upload_dir: Path | None = None):
        self.backend_dir = Path(__file__).resolve().parents[2]
        configured_upload_dir = upload_dir or Path(os.getenv("UPLOAD_DIR", "./uploads"))
        self.upload_dir = (
            configured_upload_dir
            if configured_upload_dir.is_absolute()
            else self.backend_dir / configured_upload_dir
        )
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, fit_id: str, file: UploadFile) -> VideoAsset:
        extension = self._validated_extension(file.filename)
        max_size_bytes = self._max_video_size_bytes()
        fit_upload_dir = self.upload_dir / fit_id
        fit_upload_dir.mkdir(parents=True, exist_ok=True)

        video_id = f"video_{uuid4().hex[:12]}"
        safe_display_filename = self._safe_display_filename(file.filename, extension)
        storage_path = fit_upload_dir / f"source.{extension}"

        size_bytes = self._write_upload(file, storage_path, max_size_bytes)
        metadata = self._extract_metadata(storage_path)

        return VideoAsset(
            id=video_id,
            fitSessionId=fit_id,
            originalFilename=safe_display_filename,
            filename=safe_display_filename,
            storagePath=str(storage_path.relative_to(self.backend_dir)),
            mimeType=file.content_type or None,
            sizeBytes=size_bytes,
            durationSeconds=metadata.get("durationSeconds"),
            fps=metadata.get("fps"),
            width=metadata.get("width"),
            height=metadata.get("height"),
            createdAt=datetime.now(UTC),
        )

    def _validated_extension(self, filename: str | None) -> str:
        extension = Path(filename or "").suffix.lower().lstrip(".")
        allowed_extensions = self._allowed_extensions()
        if extension not in allowed_extensions:
            raise APIErrorException(
                code="INVALID_VIDEO",
                message="The uploaded file is not a supported video format.",
                status_code=400,
                details={"allowedFormats": sorted(allowed_extensions)},
            )

        return extension

    def _write_upload(self, file: UploadFile, destination: Path, max_size_bytes: int) -> int:
        size_bytes = 0
        tmp_path = destination.with_suffix(f"{destination.suffix}.tmp")

        try:
            with tmp_path.open("wb") as output:
                while chunk := file.file.read(CHUNK_SIZE_BYTES):
                    size_bytes += len(chunk)
                    if size_bytes > max_size_bytes:
                        raise APIErrorException(
                            code="VIDEO_TOO_LARGE",
                            message="The uploaded video exceeds the maximum allowed size.",
                            status_code=413,
                            details={"maxSizeMb": self._max_video_size_mb()},
                        )

                    output.write(chunk)

            tmp_path.replace(destination)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

        return size_bytes

    def _extract_metadata(self, video_path: Path) -> dict[str, float | int | None]:
        ffprobe_path = shutil.which("ffprobe")
        if ffprobe_path is None:
            return {
                "durationSeconds": None,
                "fps": None,
                "width": None,
                "height": None,
            }

        command = [
            ffprobe_path,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,avg_frame_rate,duration:format=duration",
            "-of",
            "json",
            str(video_path),
        ]

        try:
            result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=10)
            payload = json.loads(result.stdout)
        except (subprocess.SubprocessError, json.JSONDecodeError, TimeoutError):
            return {
                "durationSeconds": None,
                "fps": None,
                "width": None,
                "height": None,
            }

        stream = (payload.get("streams") or [{}])[0]
        duration = self._parse_float(stream.get("duration")) or self._parse_float(
            (payload.get("format") or {}).get("duration")
        )

        return {
            "durationSeconds": duration,
            "fps": self._parse_frame_rate(stream.get("avg_frame_rate")),
            "width": stream.get("width"),
            "height": stream.get("height"),
        }

    def _allowed_extensions(self) -> set[str]:
        configured = os.getenv("ALLOWED_VIDEO_EXTENSIONS")
        if configured is None:
            return DEFAULT_ALLOWED_EXTENSIONS

        return {extension.strip().lower().lstrip(".") for extension in configured.split(",") if extension.strip()}

    def _max_video_size_mb(self) -> int:
        return max_video_size_mb()

    def _max_video_size_bytes(self) -> int:
        return max_video_size_bytes()

    def _safe_display_filename(self, filename: str | None, extension: str) -> str:
        stem = Path(filename or "video").stem
        safe_stem = "".join(character if character.isalnum() or character in {"-", "_"} else "_" for character in stem)
        return f"{safe_stem or 'video'}.{extension}"

    def _parse_float(self, value: object) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _parse_frame_rate(self, value: object) -> float | None:
        if not isinstance(value, str) or value in {"", "0/0"}:
            return None

        try:
            return float(Fraction(value))
        except (ValueError, ZeroDivisionError):
            return None
