import shutil
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import cv2

from app.api.errors import APIErrorException
from app.schemas import ExtractedFrame, FitSession


class FrameService:
    def __init__(self, upload_dir: Path | None = None):
        self.backend_dir = Path(__file__).resolve().parents[2]
        self.upload_dir = upload_dir or self.backend_dir / "uploads"

    def extract_candidate_frames(self, fit_session: FitSession, frame_count: int) -> list[ExtractedFrame]:
        video_path = self._video_path(fit_session)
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
            frames_dir = self.upload_dir / fit_session.id / "frames"
            temporary_frames_dir = frames_dir.with_name(
                f".{frames_dir.name}.{uuid4().hex}.tmp"
            )
            temporary_frames_dir.mkdir(parents=True, exist_ok=True)

            try:
                now = datetime.now(UTC)
                extracted_frames: list[ExtractedFrame] = []
                for position, frame_index in enumerate(frame_indices, start=1):
                    capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
                    success, frame = capture.read()
                    if not success:
                        continue

                    filename = f"frame_{position:03d}.jpg"
                    temporary_image_path = temporary_frames_dir / filename
                    if not cv2.imwrite(str(temporary_image_path), frame):
                        continue

                    height, width = frame.shape[:2]
                    final_image_path = frames_dir / filename
                    extracted_frames.append(
                        ExtractedFrame(
                            id=f"frame_{position:03d}",
                            fitSessionId=fit_session.id,
                            videoId=fit_session.video.id if fit_session.video else None,
                            timestampSeconds=self._timestamp_seconds(frame_index, fps),
                            imagePath=str(final_image_path.relative_to(self.backend_dir)),
                            imageUrl=f"/static/fits/{fit_session.id}/frames/{filename}",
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

                if frames_dir.exists():
                    shutil.rmtree(frames_dir)
                temporary_frames_dir.replace(frames_dir)

                return extracted_frames
            finally:
                shutil.rmtree(temporary_frames_dir, ignore_errors=True)
        finally:
            capture.release()

    def _video_path(self, fit_session: FitSession) -> Path:
        if fit_session.video is None or fit_session.video.storagePath is None:
            raise APIErrorException(
                code="VIDEO_NOT_FOUND",
                message="Fit session does not have an uploaded video.",
                status_code=404,
                details={"fitId": fit_session.id},
            )

        video_path = self.backend_dir / fit_session.video.storagePath
        if not video_path.exists():
            raise APIErrorException(
                code="VIDEO_NOT_FOUND",
                message="Uploaded video file was not found.",
                status_code=404,
                details={"fitId": fit_session.id},
            )

        return video_path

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
