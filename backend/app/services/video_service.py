import json
import math
import os
import shutil
import subprocess
import tempfile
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
from app.services.object_storage_service import ObjectStorageService
from app.services.storage_keys import source_video_key

CHUNK_SIZE_BYTES = 1024 * 1024
DEFAULT_ALLOWED_EXTENSIONS = {"mp4", "mov", "webm"}


class VideoService:
    def __init__(
        self,
        upload_dir: Path | None = None,
        object_storage: ObjectStorageService | None = None,
    ):
        self.backend_dir = Path(__file__).resolve().parents[2]
        self.object_storage = object_storage
        configured_upload_dir = upload_dir or Path(os.getenv("UPLOAD_DIR", "./uploads"))
        self.upload_dir = (
            configured_upload_dir
            if configured_upload_dir.is_absolute()
            else self.backend_dir / configured_upload_dir
        )
        if self.object_storage is None:
            self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, fit_id: str, file: UploadFile) -> VideoAsset:
        extension = self._validated_extension(file.filename)
        if self.object_storage is not None:
            return self._save_upload_to_object_storage(fit_id, file, extension)

        return self._save_upload_locally(fit_id, file, extension)

    def _save_upload_locally(
        self,
        fit_id: str,
        file: UploadFile,
        extension: str,
    ) -> VideoAsset:
        fit_upload_dir = self.upload_dir / fit_id
        fit_upload_dir.mkdir(parents=True, exist_ok=True)
        storage_path = fit_upload_dir / f"source.{extension}"

        if fit_upload_dir.resolve() != self.upload_dir.resolve() / fit_id:
            raise APIErrorException("INVALID_VIDEO", "Invalid upload directory.", 400)
        with tempfile.TemporaryDirectory(dir=fit_upload_dir) as directory:
            candidate = Path(directory) / storage_path.name
            size_bytes = self._write_upload(file, candidate, self._max_video_size_bytes())
            metadata = self._validated_metadata(candidate)
            candidate.replace(storage_path)

        return self._video_asset(
            fit_id=fit_id,
            file=file,
            extension=extension,
            storage_path=os.path.relpath(storage_path, self.backend_dir),
            size_bytes=size_bytes,
            metadata=metadata,
        )

    def _save_upload_to_object_storage(
        self,
        fit_id: str,
        file: UploadFile,
        extension: str,
    ) -> VideoAsset:
        object_key = source_video_key(fit_id, extension)
        with tempfile.TemporaryDirectory(prefix="bike-fit-video-") as temp_dir:
            temporary_video_path = Path(temp_dir) / f"video.{extension}"
            size_bytes = self._write_upload(
                file,
                temporary_video_path,
                self._max_video_size_bytes(),
            )
            metadata = self._validated_metadata(temporary_video_path)
            self.object_storage.upload_file(
                temporary_video_path,
                object_key,
                content_type=file.content_type,
            )

        return self._video_asset(
            fit_id=fit_id,
            file=file,
            extension=extension,
            storage_path=object_key,
            size_bytes=size_bytes,
            metadata=metadata,
        )

    def _video_asset(
        self,
        *,
        fit_id: str,
        file: UploadFile,
        extension: str,
        storage_path: str,
        size_bytes: int,
        metadata: dict[str, float | int | None],
    ) -> VideoAsset:
        video_id = f"video_{uuid4().hex[:12]}"
        safe_display_filename = f"video.{extension}"
        return VideoAsset(
            id=video_id,
            fitSessionId=fit_id,
            originalFilename=safe_display_filename,
            filename=safe_display_filename,
            storagePath=storage_path,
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
        if extension not in allowed_extensions & DEFAULT_ALLOWED_EXTENSIONS:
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
            "-protocol_whitelist", "file",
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

    def _validated_metadata(self, path: Path) -> dict[str, float | int | None]:
        with path.open("rb") as stream:
            header = stream.read(12)
        is_container = (
            header.startswith(b"\x1a\x45\xdf\xa3") if path.suffix == ".webm"
            else header[4:8] in {b"ftyp", b"moov", b"mdat", b"wide"}
        )
        if not is_container:
            raise APIErrorException("INVALID_VIDEO", "Unsupported video container.", 400)

        metadata = self._extract_metadata(path)
        duration = metadata.get("durationSeconds") or 0
        width = metadata.get("width") or 0
        height = metadata.get("height") or 0
        fps = metadata.get("fps") or 0
        if not (math.isfinite(duration) and duration > 0 and 0 < fps <= 480
                and 0 < width <= 8192 and 0 < height <= 8192 and width * height <= 16_777_216):
            raise APIErrorException("INVALID_VIDEO", "Unreadable or unsupported video metadata.", 400)

        max_duration_seconds = max_video_duration_seconds()
        if duration > max_duration_seconds:
            raise APIErrorException(
                code="VIDEO_TOO_LONG",
                message="The uploaded video exceeds the maximum allowed duration.",
                status_code=413,
                details={"maxDurationSeconds": max_duration_seconds},
            )
        return metadata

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
