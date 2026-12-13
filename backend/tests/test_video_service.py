from io import BytesIO

import pytest
from fastapi import UploadFile

from app.api.errors import APIErrorException
from app.services import video_service
from app.services.video_service import VideoService


def _upload_file(content: bytes = b"0000ftypisom") -> UploadFile:
    return UploadFile(file=BytesIO(content), filename="ride.mp4")


def _metadata(duration_seconds: float) -> dict[str, float | int]:
    return {
        "durationSeconds": duration_seconds,
        "fps": 30.0,
        "width": 1920,
        "height": 1080,
    }


def test_save_upload_accepts_video_within_configured_duration(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("MAX_VIDEO_DURATION_SECONDS", "30")
    service = VideoService(upload_dir=tmp_path)
    service.backend_dir = tmp_path
    monkeypatch.setattr(service, "_extract_metadata", lambda _: _metadata(30.0))

    video = service.save_upload("fit_test", _upload_file())

    assert video.durationSeconds == 30.0
    assert (tmp_path / "fit_test" / "source.mp4").exists()


def test_save_upload_rejects_long_video_and_removes_saved_file(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("MAX_VIDEO_DURATION_SECONDS", "30")
    service = VideoService(upload_dir=tmp_path)
    monkeypatch.setattr(service, "_extract_metadata", lambda _: _metadata(30.1))

    with pytest.raises(APIErrorException) as raised:
        service.save_upload("fit_test", _upload_file())

    assert raised.value.code == "VIDEO_TOO_LONG"
    assert raised.value.status_code == 413
    assert raised.value.details == {"maxDurationSeconds": 30}
    assert not (tmp_path / "fit_test" / "source.mp4").exists()


def test_save_upload_rejects_file_over_configured_size(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("MAX_VIDEO_SIZE_MB", "1")
    service = VideoService(upload_dir=tmp_path)

    with pytest.raises(APIErrorException) as raised:
        service.save_upload("fit_test", _upload_file(b"x" * (1024 * 1024 + 1)))

    assert raised.value.code == "VIDEO_TOO_LARGE"
    assert raised.value.status_code == 413
    assert not (tmp_path / "fit_test" / "source.mp4").exists()
    assert not (tmp_path / "fit_test" / "source.mp4.tmp").exists()


def test_metadata_uses_opencv_duration_when_ffprobe_is_unavailable(
    monkeypatch,
    tmp_path,
):
    class FakeCapture:
        def __init__(self):
            self.released = False

        def isOpened(self):
            return True

        def get(self, property_id):
            values = {
                video_service.cv2.CAP_PROP_FPS: 30,
                video_service.cv2.CAP_PROP_FRAME_COUNT: 930,
                video_service.cv2.CAP_PROP_FRAME_WIDTH: 1920,
                video_service.cv2.CAP_PROP_FRAME_HEIGHT: 1080,
            }
            return values.get(property_id, 0)

        def release(self):
            self.released = True

    capture = FakeCapture()
    monkeypatch.setattr(video_service.shutil, "which", lambda _name: None)
    monkeypatch.setattr(video_service.cv2, "VideoCapture", lambda _path: capture)

    metadata = VideoService(upload_dir=tmp_path)._extract_metadata(
        tmp_path / "ride.mp4"
    )

    assert metadata == {
        "durationSeconds": 31.0,
        "fps": 30.0,
        "width": 1920,
        "height": 1080,
    }
    assert capture.released


@pytest.mark.parametrize("duration", [None, 0, float("nan"), -1])
def test_bad_metadata_preserves_previous_upload(monkeypatch, tmp_path, duration):
    service = VideoService(upload_dir=tmp_path)
    source = tmp_path / "fit_test" / "source.mp4"
    source.parent.mkdir()
    source.write_bytes(b"previous")
    monkeypatch.setattr(service, "_extract_metadata", lambda _: _metadata(duration))
    with pytest.raises(APIErrorException) as raised:
        service.save_upload("fit_test", _upload_file())
    assert raised.value.code == "INVALID_VIDEO"
    assert source.read_bytes() == b"previous"


def test_reject_disguised_text_before_decoder(tmp_path):
    with pytest.raises(APIErrorException) as raised:
        VideoService(upload_dir=tmp_path).save_upload("fit_test", _upload_file(b"not a video"))
    assert raised.value.code == "INVALID_VIDEO"
