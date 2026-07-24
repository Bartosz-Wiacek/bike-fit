import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path
from uuid import uuid4

import cv2
from fastapi import UploadFile

from app.api.errors import APIErrorException
from app.core.config import (
    max_video_duration_seconds,
    max_video_size_bytes,
    max_video_size_mb,
)
from app.schemas import VideoAsset

CHUNK_SIZE_BYTES = 1024 * 1024
DEFAULT_ALLOWED_EXTENSIONS = {"mp4", "mov", "webm"}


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
        try:
            metadata = self._extract_metadata(storage_path)
            self._validate_duration(metadata.get("durationSeconds"))
        except Exception:
            storage_path.unlink(missing_ok=True)
            raise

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
            return self._extract_metadata_with_opencv(video_path)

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
            return self._extract_metadata_with_opencv(video_path)

        stream = (payload.get("streams") or [{}])[0]
        duration = self._parse_float(stream.get("duration")) or self._parse_float(
            (payload.get("format") or {}).get("duration")
        )

        metadata = {
            "durationSeconds": duration,
            "fps": self._parse_frame_rate(stream.get("avg_frame_rate")),
            "width": stream.get("width"),
            "height": stream.get("height"),
        }
        if metadata["durationSeconds"] is None:
            fallback = self._extract_metadata_with_opencv(video_path)
            return {
                name: value if value is not None else fallback[name]
                for name, value in metadata.items()
            }

        return metadata

    def _extract_metadata_with_opencv(
        self,
        video_path: Path,
    ) -> dict[str, float | int | None]:
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            return self._empty_metadata()

        try:
            fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
            frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            duration = frame_count / fps if frame_count > 0 and fps > 0 else None
            return {
                "durationSeconds": duration,
                "fps": fps or None,
                "width": width or None,
                "height": height or None,
            }
        finally:
            capture.release()

    def _empty_metadata(self) -> dict[str, float | int | None]:
        return {
            "durationSeconds": None,
            "fps": None,
            "width": None,
            "height": None,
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

    def _validate_duration(self, duration_seconds: float | int | None) -> None:
        if duration_seconds is None:
            return

        max_duration_seconds = max_video_duration_seconds()
        if duration_seconds > max_duration_seconds:
            raise APIErrorException(
                code="VIDEO_TOO_LONG",
                message="The uploaded video exceeds the maximum allowed duration.",
                status_code=413,
                details={"maxDurationSeconds": max_duration_seconds},
            )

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
