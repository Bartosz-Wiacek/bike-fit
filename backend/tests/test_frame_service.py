from datetime import UTC, datetime

import pytest

from app.api.errors import APIErrorException
from app.schemas import FitSession, VideoAsset
from app.services import frame_service
from app.services.frame_service import FrameService


class UnreadableFramesCapture:
    def __init__(self):
        self.released = False

    def isOpened(self):
        return True

    def get(self, property_id):
        if property_id == frame_service.cv2.CAP_PROP_FRAME_COUNT:
            return 3
        if property_id == frame_service.cv2.CAP_PROP_FPS:
            return 30
        return 0

    def set(self, _property_id, _value):
        return True

    def read(self):
        return False, None

    def release(self):
        self.released = True


def test_failed_frame_extraction_removes_temp_dir_and_keeps_existing_frames(
    monkeypatch,
    tmp_path,
):
    upload_dir = tmp_path / "uploads"
    video_path = upload_dir / "fit_test" / "source.mp4"
    existing_frame = upload_dir / "fit_test" / "frames" / "frame_001.jpg"
    video_path.parent.mkdir(parents=True)
    video_path.write_bytes(b"video")
    existing_frame.parent.mkdir(parents=True)
    existing_frame.write_bytes(b"existing-frame")

    now = datetime.now(UTC)
    fit_session = FitSession(
        id="fit_test",
        bikeType="road",
        goal="balanced",
        status="video_uploaded",
        createdAt=now,
        updatedAt=now,
        video=VideoAsset(
            id="video_test",
            storagePath="uploads/fit_test/source.mp4",
        ),
    )
    capture = UnreadableFramesCapture()
    monkeypatch.setattr(frame_service.cv2, "VideoCapture", lambda _path: capture)
    service = FrameService(upload_dir=upload_dir)
    service.backend_dir = tmp_path

    with pytest.raises(APIErrorException) as raised:
        service.extract_candidate_frames(fit_session, frame_count=3)

    assert raised.value.code == "INVALID_VIDEO"
    assert capture.released
    assert existing_frame.read_bytes() == b"existing-frame"
    assert list((upload_dir / "fit_test").glob(".frames.*.tmp")) == []
