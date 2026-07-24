from datetime import UTC, datetime

from app.schemas import (
    CreateFitSessionRequest,
    ExtractedFrame,
    SaveSelectedFramesRequest,
    VideoAsset,
)
from app.services.storage_service import StorageService
from tests.factories import make_pose_results


class FakeObjectStorage:
    def __init__(self):
        self.json_objects: dict[str, object] = {}

    def put_json(self, key: str, payload: object) -> None:
        self.json_objects[key] = payload

    def get_json(self, key: str) -> object | None:
        return self.json_objects.get(key)


def test_r2_metadata_uses_documented_object_layout(tmp_path):
    object_storage = FakeObjectStorage()
    service = StorageService(
        data_dir=tmp_path / "data",
        object_storage=object_storage,
    )
    session = service.create_fit_session(
        CreateFitSessionRequest(
            bikeType="road",
            goal="balanced",
            notes=None,
        )
    )
    session = service.attach_video(
        session,
        VideoAsset(
            id="video_test",
            fitSessionId=session.id,
            storagePath=f"fits/{session.id}/source/video.mp4",
        ),
    )
    frames = [
        ExtractedFrame(
            id="frame_001",
            fitSessionId=session.id,
            timestampSeconds=1.0,
            imagePath=f"fits/{session.id}/frames/frame_001.jpg",
            imageUrl=f"/static/fits/{session.id}/frames/frame_001.jpg",
            createdAt=datetime.now(UTC),
        )
    ]
    session = service.attach_extracted_frames(session, frames)
    session = service.attach_selected_frames(
        session,
        SaveSelectedFramesRequest(
            bottomFrameId="frame_001",
            topFrameId="frame_001",
            stableFrameId="frame_001",
        ),
    )
    service.attach_pose_results(session, make_pose_results())

    prefix = f"fits/{session.id}/metadata"
    assert set(object_storage.json_objects) == {
        f"{prefix}/session.json",
        f"{prefix}/extracted_frames.json",
        f"{prefix}/selected_frames.json",
        f"{prefix}/pose_results.json",
    }
    assert service.get_fit_session(session.id) is not None
    assert service.get_extracted_frames(session.id)[0].id == "frame_001"
    assert len(service.get_pose_results(session.id)) == 3
    assert not (tmp_path / "data").exists()


def test_r2_metadata_returns_missing_values_for_unknown_fit(tmp_path):
    service = StorageService(
        data_dir=tmp_path / "data",
        object_storage=FakeObjectStorage(),
    )

    assert service.get_fit_session("fit_missing") is None
    assert service.get_extracted_frames("fit_missing") == []
    assert service.get_pose_results("fit_missing") == []
    assert service.get_report("fit_missing") is None
