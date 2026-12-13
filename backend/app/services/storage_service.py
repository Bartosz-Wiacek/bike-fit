import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.schemas import (
    CreateFitSessionRequest,
    ExtractedFrame,
    FitReport,
    FitSession,
    FitSessionStatus,
    PoseResult,
    SaveSelectedFramesRequest,
    SelectedFrameIds,
    SelectedFrames,
    VideoAsset,
)
from app.services.analysis_service import ANALYSIS_VERSION
from app.services.object_storage_service import ObjectStorageService
from app.services.storage_keys import metadata_key


class StorageService:
    def __init__(
        self,
        data_dir: Path | None = None,
        object_storage: ObjectStorageService | None = None,
    ):
        self.object_storage = object_storage
        self.data_dir = data_dir or Path(__file__).resolve().parents[2] / "data"
        self.fit_sessions_dir = self.data_dir / "fit_sessions"
        self.extracted_frames_dir = self.data_dir / "extracted_frames"
        self.pose_results_dir = self.data_dir / "pose_results"
        self.reports_dir = self.data_dir / "reports"
        if self.object_storage is None:
            self.fit_sessions_dir.mkdir(parents=True, exist_ok=True)
            self.extracted_frames_dir.mkdir(parents=True, exist_ok=True)
            self.pose_results_dir.mkdir(parents=True, exist_ok=True)
            self.reports_dir.mkdir(parents=True, exist_ok=True)

    def create_fit_session(self, request: CreateFitSessionRequest) -> FitSession:
        now = datetime.now(UTC)
        fit_session = FitSession(
            id=f"fit_{uuid4().hex}",
            bikeType=request.bikeType,
            goal=request.goal,
            notes=request.notes,
            status="created",
            createdAt=now,
            updatedAt=now,
        )
        self._write_fit_session(fit_session)
        return fit_session

    def get_fit_session(self, fit_id: str) -> FitSession | None:
        if not self._is_safe_fit_id(fit_id):
            return None

        if self.object_storage is not None:
            payload = self.object_storage.get_json(
                metadata_key(fit_id, "session.json")
            )
            return FitSession.model_validate(payload) if payload is not None else None

        path = self._fit_session_path(fit_id)
        if not path.exists():
            return None

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        return FitSession.model_validate(payload)

    def attach_video(self, fit_session: FitSession, video: VideoAsset) -> FitSession:
        updated_fit_session = fit_session.model_copy(
            update={
                "status": "video_uploaded",
                "updatedAt": datetime.now(UTC),
                "video": video,
                "selectedFrames": None,
                "reportVersion": None,
            }
        )
        self._write_extracted_frames(fit_session.id, [])
        self._write_fit_session(updated_fit_session)
        return updated_fit_session

    def attach_extracted_frames(
        self,
        fit_session: FitSession,
        frames: list[ExtractedFrame],
    ) -> FitSession:
        self._write_extracted_frames(fit_session.id, frames)
        updated_fit_session = fit_session.model_copy(
            update={
                "status": "frames_extracted",
                "selectedFrames": None,
                "reportVersion": None,
                "updatedAt": datetime.now(UTC),
            }
        )
        self._write_fit_session(updated_fit_session)
        return updated_fit_session

    def get_extracted_frames(self, fit_id: str) -> list[ExtractedFrame]:
        if not self._is_safe_fit_id(fit_id):
            return []

        if self.object_storage is not None:
            payload = self.object_storage.get_json(
                metadata_key(fit_id, "extracted_frames.json")
            )
            if payload is None:
                return []
            return [ExtractedFrame.model_validate(frame) for frame in payload]

        path = self._extracted_frames_path(fit_id)
        if not path.exists():
            return []

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        return [ExtractedFrame.model_validate(frame) for frame in payload]

    def attach_selected_frames(
        self,
        fit_session: FitSession,
        request: SaveSelectedFramesRequest,
    ) -> FitSession:
        selected_frame_ids = SelectedFrameIds(
            bottom=request.bottomFrameId,
            top=request.topFrameId,
            stable=request.stableFrameId,
        )
        now = datetime.now(UTC)
        selected_frames = SelectedFrames(
            fitSessionId=fit_session.id,
            bottomFrameId=request.bottomFrameId,
            topFrameId=request.topFrameId,
            stableFrameId=request.stableFrameId,
            createdAt=now,
            updatedAt=now,
        )
        self._write_selected_frames(fit_session.id, selected_frames)

        updated_fit_session = fit_session.model_copy(
            update={
                "status": "frames_selected",
                "reportVersion": None,
                "updatedAt": now,
                "selectedFrames": selected_frame_ids,
            }
        )
        self._write_fit_session(updated_fit_session)
        return updated_fit_session

    def attach_pose_results(
        self,
        fit_session: FitSession,
        pose_results: list[PoseResult],
    ) -> FitSession:
        self._write_pose_results(fit_session.id, pose_results)
        updated_fit_session = fit_session.model_copy(update={"updatedAt": datetime.now(UTC)})
        self._write_fit_session(updated_fit_session)
        return updated_fit_session

    def attach_report(self, fit_session: FitSession, report: FitReport) -> FitSession:
        self._write_report(fit_session.id, report)
        status: FitSessionStatus = "failed" if report.summary and report.summary.status == "failed" else "completed"
        return self.update_fit_session_status(fit_session, status, report_version=ANALYSIS_VERSION)

    def update_fit_session_status(
        self,
        fit_session: FitSession,
        status: FitSessionStatus,
        *,
        report_version: str | None = None,
    ) -> FitSession:
        updated_fit_session = fit_session.model_copy(
            update={
                "status": status,
                "reportVersion": report_version,
                "updatedAt": datetime.now(UTC),
            }
        )
        self._write_fit_session(updated_fit_session)
        return updated_fit_session

    def get_pose_results(self, fit_id: str) -> list[PoseResult]:
        if not self._is_safe_fit_id(fit_id):
            return []

        if self.object_storage is not None:
            payload = self.object_storage.get_json(
                metadata_key(fit_id, "pose_results.json")
            )
            if payload is None:
                return []
            return [PoseResult.model_validate(result) for result in payload]

        path = self._pose_results_path(fit_id)
        if not path.exists():
            return []

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        return [PoseResult.model_validate(result) for result in payload]

    def get_report(self, fit_id: str) -> FitReport | None:
        if not self._is_safe_fit_id(fit_id):
            return None

        if self.object_storage is not None:
            payload = self.object_storage.get_json(
                metadata_key(fit_id, "report.json")
            )
            return FitReport.model_validate(payload) if payload is not None else None

        path = self._report_path(fit_id)
        if not path.exists():
            return None

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        return FitReport.model_validate(payload)

    def _write_json_atomic(self, path: Path, payload: object) -> None:
        # A unique temp name per write keeps concurrent writers to the same
        # fit_id from interleaving into one file, and the tmp+replace keeps the
        # final file all-or-nothing. Clean up the temp file if the write fails.
        tmp_path = path.with_suffix(f".{uuid4().hex}.tmp")
        try:
            with tmp_path.open("w", encoding="utf-8") as file:
                json.dump(payload, file, indent=2)
                file.write("\n")
            tmp_path.replace(path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    def _write_fit_session(self, fit_session: FitSession) -> None:
        self._write_json(
            fit_session.id,
            "session.json",
            self._fit_session_path(fit_session.id),
            fit_session.model_dump(mode="json", exclude_none=True),
        )

    def _fit_session_path(self, fit_id: str) -> Path:
        return self.fit_sessions_dir / f"{fit_id}.json"

    def _extracted_frames_path(self, fit_id: str) -> Path:
        return self.extracted_frames_dir / f"{fit_id}.json"

    def _pose_results_path(self, fit_id: str) -> Path:
        return self.pose_results_dir / f"{fit_id}.json"

    def _report_path(self, fit_id: str) -> Path:
        return self.reports_dir / f"{fit_id}.json"

    def _write_extracted_frames(self, fit_id: str, frames: list[ExtractedFrame]) -> None:
        self._write_json(
            fit_id,
            "extracted_frames.json",
            self._extracted_frames_path(fit_id),
            [frame.model_dump(mode="json", exclude_none=True) for frame in frames],
        )

    def _write_selected_frames(self, fit_id: str, selected_frames: SelectedFrames) -> None:
        path = self.data_dir / "selected_frames" / f"{fit_id}.json"
        if self.object_storage is None:
            path.parent.mkdir(parents=True, exist_ok=True)
        self._write_json(
            fit_id,
            "selected_frames.json",
            path,
            selected_frames.model_dump(mode="json", exclude_none=True),
        )

    def _write_pose_results(self, fit_id: str, pose_results: list[PoseResult]) -> None:
        self._write_json(
            fit_id,
            "pose_results.json",
            self._pose_results_path(fit_id),
            [result.model_dump(mode="json", exclude_none=True) for result in pose_results],
        )

    def _write_report(self, fit_id: str, report: FitReport) -> None:
        self._write_json(
            fit_id,
            "report.json",
            self._report_path(fit_id),
            report.model_dump(mode="json", exclude_none=True),
        )

    def _write_json(
        self,
        fit_id: str,
        filename: str,
        local_path: Path,
        payload: object,
    ) -> None:
        if self.object_storage is not None:
            self.object_storage.put_json(metadata_key(fit_id, filename), payload)
            return
        self._write_json_atomic(local_path, payload)

    def _is_safe_fit_id(self, fit_id: str) -> bool:
        return bool(fit_id) and all(character.isalnum() or character in {"_", "-"} for character in fit_id)
