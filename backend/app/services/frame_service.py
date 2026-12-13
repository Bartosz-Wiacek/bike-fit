import os
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import cv2

from app.api.errors import APIErrorException
from app.schemas import ExtractedFrame, FitSession
from app.services.object_storage_service import (
    ObjectNotFoundError,
    ObjectStorageService,
)
from app.services.storage_keys import frame_key, media_url


class FrameService:
    def __init__(
        self,
        upload_dir: Path | None = None,
        object_storage: ObjectStorageService | None = None,
    ):
        self.backend_dir = Path(__file__).resolve().parents[2]
        self.upload_dir = upload_dir or self.backend_dir / "uploads"
        self.object_storage = object_storage

    def extract_candidate_frames(self, fit_session: FitSession, frame_count: int) -> list[ExtractedFrame]:
        if self.object_storage is not None:
            return self._extract_candidate_frames_to_object_storage(
                fit_session,
                frame_count,
            )

        return self._extract_candidate_frames_locally(fit_session, frame_count)

    def _extract_candidate_frames_locally(
        self,
        fit_session: FitSession,
        frame_count: int,
    ) -> list[ExtractedFrame]:
        video_path = self._local_video_path(fit_session)
        frames_dir = self.upload_dir / fit_session.id / "frames"
        temporary_frames_dir = frames_dir.with_name(
            f".{frames_dir.name}.{uuid4().hex}.tmp"
        )
        temporary_frames_dir.mkdir(parents=True, exist_ok=True)
        try:
            extracted_frames = self._extract_frames(
                fit_session=fit_session,
                frame_count=frame_count,
                video_path=video_path,
                output_dir=temporary_frames_dir,
                stored_path=lambda filename: os.path.relpath(frames_dir / filename, self.backend_dir),
                image_url=lambda filename: (
                    f"/static/fits/{fit_session.id}/frames/{filename}"
                ),
            )
            if frames_dir.exists():
                shutil.rmtree(frames_dir)
            temporary_frames_dir.replace(frames_dir)
            return extracted_frames
        finally:
            shutil.rmtree(temporary_frames_dir, ignore_errors=True)

    def _extract_candidate_frames_to_object_storage(
        self,
        fit_session: FitSession,
        frame_count: int,
    ) -> list[ExtractedFrame]:
        video_key = self._video_object_key(fit_session)
        extension = Path(video_key).suffix or ".mp4"
        with tempfile.TemporaryDirectory(prefix="bike-fit-frames-") as temp_dir:
            temporary_dir = Path(temp_dir)
            video_path = temporary_dir / f"source{extension}"
            frames_dir = temporary_dir / "frames"
            frames_dir.mkdir()
            try:
                self.object_storage.download_file(video_key, video_path)
            except ObjectNotFoundError as exc:
                raise APIErrorException(
                    code="VIDEO_NOT_FOUND",
                    message="Uploaded video file was not found.",
                    status_code=404,
                    details={"fitId": fit_session.id},
                ) from exc

            extracted_frames = self._extract_frames(
                fit_session=fit_session,
                frame_count=frame_count,
                video_path=video_path,
                output_dir=frames_dir,
                stored_path=lambda filename: frame_key(fit_session.id, filename),
                image_url=lambda filename: media_url(
                    frame_key(fit_session.id, filename)
                ),
            )
            for frame in extracted_frames:
                self.object_storage.upload_file(
                    frames_dir / Path(frame.imagePath or "").name,
                    frame.imagePath or "",
                    content_type="image/jpeg",
                )
            return extracted_frames

    def _extract_frames(
        self,
        *,
        fit_session: FitSession,
        frame_count: int,
        video_path: Path,
        output_dir: Path,
        stored_path,
        image_url,
    ) -> list[ExtractedFrame]:
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            raise APIErrorException(
                code="INVALID_VIDEO",
                message="The uploaded video could not be opened for frame extraction.",
                status_code=400,
                details={"fitId": fit_session.id},
            )

        try:
            total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
            if total_frames <= 0:
                raise APIErrorException(
                    code="INVALID_VIDEO",
                    message="The uploaded video does not contain readable frames.",
                    status_code=400,
                    details={"fitId": fit_session.id},
                )

            frame_indices = self._candidate_frame_indices(total_frames, frame_count)
            now = datetime.now(UTC)
            extracted_frames: list[ExtractedFrame] = []
            for position, frame_index in enumerate(frame_indices, start=1):
                capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
                success, frame = capture.read()
                if not success:
                    continue

                filename = f"frame_{position:03d}.jpg"
                temporary_image_path = output_dir / filename
                if not cv2.imwrite(str(temporary_image_path), frame):
                    continue

                height, width = frame.shape[:2]
                extracted_frames.append(
                    ExtractedFrame(
                        id=f"frame_{position:03d}",
                        fitSessionId=fit_session.id,
                        videoId=fit_session.video.id if fit_session.video else None,
                        timestampSeconds=self._timestamp_seconds(frame_index, fps),
                        imagePath=stored_path(filename),
                        imageUrl=image_url(filename),
                        width=width,
                        height=height,
                        createdAt=now,
                    )
                )

            if not extracted_frames:
                raise APIErrorException(
                    code="INVALID_VIDEO",
                    message="No candidate frames could be extracted from the uploaded video.",
                    status_code=400,
                    details={"fitId": fit_session.id},
                )

            return extracted_frames
        finally:
            capture.release()

    def _local_video_path(self, fit_session: FitSession) -> Path:
        if fit_session.video is None or fit_session.video.storagePath is None:
            raise APIErrorException(
                code="VIDEO_NOT_FOUND",
                message="Fit session does not have an uploaded video.",
                status_code=404,
                details={"fitId": fit_session.id},
            )

        video_path = self.backend_dir / fit_session.video.storagePath
        expected = self.upload_dir.resolve() / fit_session.id / video_path.name
        if not video_path.is_file() or video_path.resolve() != expected or not video_path.name.startswith("source."):
            raise APIErrorException(
                code="VIDEO_NOT_FOUND",
                message="Uploaded video file was not found.",
                status_code=404,
                details={"fitId": fit_session.id},
            )

        return video_path

    def _video_object_key(self, fit_session: FitSession) -> str:
        if fit_session.video is None or fit_session.video.storagePath is None:
            raise APIErrorException(
                code="VIDEO_NOT_FOUND",
                message="Fit session does not have an uploaded video.",
                status_code=404,
                details={"fitId": fit_session.id},
            )
        return fit_session.video.storagePath

    def _candidate_frame_indices(self, total_frames: int, requested_count: int) -> list[int]:
        count = min(requested_count, total_frames)
        if count == total_frames:
            return list(range(total_frames))

        return [
            round((index + 1) * (total_frames - 1) / (count + 1))
            for index in range(count)
        ]

    def _timestamp_seconds(self, frame_index: int, fps: float) -> float:
        if fps <= 0:
            return 0.0

        return round(frame_index / fps, 3)
