from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from fastapi import UploadFile

from app.schemas import (
    ExtractedFrame,
    FitSession,
    SelectedFrameIds,
    VideoAsset,
)
from app.services.analysis_service import AnalysisService
from app.services.frame_service import FrameService
from app.services.pose_service import PoseDetectionResult
from app.services.pose_service import PoseLandmark as DetectedPoseLandmark
from app.services.report_service import ReportService
from app.services.video_service import VideoService
from tests.factories import make_pose_results
from tests.fake_object_storage import FakeObjectStorage


def _video_session() -> FitSession:
    now = datetime.now(UTC)
    return FitSession(
        id="fit_test",
        bikeType="road",
        goal="balanced",
        status="video_uploaded",
        createdAt=now,
        updatedAt=now,
        video=VideoAsset(
            id="video_test",
            storagePath="fits/fit_test/source/video.mp4",
        ),
    )


def _r2_frames() -> list[ExtractedFrame]:
    now = datetime.now(UTC)
    return [
        ExtractedFrame(
            id=f"frame_{index:03d}",
            fitSessionId="fit_test",
            timestampSeconds=float(index),
            imagePath=f"fits/fit_test/frames/frame_{index:03d}.jpg",
            imageUrl=f"/static/fits/fit_test/frames/frame_{index:03d}.jpg",
            width=64,
            height=64,
            createdAt=now,
        )
        for index in range(1, 4)
    ]


def _jpeg_bytes() -> bytes:
    success, encoded = cv2.imencode(
        ".jpg",
        np.zeros((64, 64, 3), dtype=np.uint8),
    )
    assert success
    return encoded.tobytes()


def test_video_upload_uses_temp_file_then_persists_only_in_r2(monkeypatch):
    object_storage = FakeObjectStorage()
    service = VideoService(object_storage=object_storage)
    monkeypatch.setattr(
        service,
        "_extract_metadata",
        lambda _: {
            "durationSeconds": 20.0,
            "fps": 30.0,
            "width": 1920,
            "height": 1080,
        },
    )
    upload = UploadFile(
        file=BytesIO(b"0000ftypisom"),
        filename="ride.mp4",
        headers={"content-type": "video/mp4"},
    )

    video = service.save_upload("fit_test", upload)

    assert video.storagePath == "fits/fit_test/source/video.mp4"
    assert object_storage.objects[video.storagePath] == b"0000ftypisom"
    assert all(
        not source_path.exists()
        for source_path in object_storage.upload_source_paths
    )


class SuccessfulCapture:
    def __init__(self):
        self.released = False

    def isOpened(self):
        return True

    def get(self, property_id):
        if property_id == cv2.CAP_PROP_FRAME_COUNT:
            return 3
        if property_id == cv2.CAP_PROP_FPS:
            return 30
        return 0

    def set(self, _property_id, _value):
        return True

    def read(self):
        return True, np.zeros((64, 64, 3), dtype=np.uint8)

    def release(self):
        self.released = True


def test_frame_extraction_downloads_video_to_temp_and_uploads_frames(
    monkeypatch,
):
    object_storage = FakeObjectStorage()
    object_storage.objects["fits/fit_test/source/video.mp4"] = b"video"
    capture = SuccessfulCapture()
    monkeypatch.setattr(
        "app.services.frame_service.cv2.VideoCapture",
        lambda _path: capture,
    )

    frames = FrameService(object_storage=object_storage).extract_candidate_frames(
        _video_session(),
        frame_count=3,
    )

    assert capture.released
    assert [frame.imagePath for frame in frames] == [
        "fits/fit_test/frames/frame_001.jpg",
        "fits/fit_test/frames/frame_002.jpg",
        "fits/fit_test/frames/frame_003.jpg",
    ]
    assert all(frame.imageUrl.startswith("/static/fits/") for frame in frames)
    assert all(
        frame.imagePath in object_storage.objects
        for frame in frames
        if frame.imagePath
    )
    assert all(
        not path.exists()
        for path in [
            *object_storage.upload_source_paths,
            *object_storage.download_destination_paths,
        ]
    )


class FakePoseService:
    def __init__(self):
        self.detected_paths: list[Path] = []

    def detect_landmarks(self, image_path):
        image_path = Path(image_path)
        assert image_path.exists()
        self.detected_paths.append(image_path)
        landmarks = {}
        for side, confidence in (("left", 0.95), ("right", 0.4)):
            for index, name in enumerate(
                ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")
            ):
                full_name = f"{side}_{name}"
                landmarks[full_name] = DetectedPoseLandmark(
                    name=full_name,
                    x=0.1 + index * 0.1,
                    y=0.2 + index * 0.1,
                    z=0.0,
                    visibility=confidence,
                    presence=confidence,
                )
        return landmarks

    def visibility_map(self, landmarks):
        return {
            name: landmark.visibility or 0.0
            for name, landmark in landmarks.items()
        }

    def compose_result(
        self,
        _image_path,
        landmarks,
        selected_side,
        overlay_path=None,
    ):
        selected = {}
        for name in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle"):
            source = landmarks[f"{selected_side}_{name}"]
            selected[name] = DetectedPoseLandmark(
                name=name,
                x=source.x,
                y=source.y,
                z=source.z,
                visibility=source.visibility,
                presence=source.presence,
            )
        return PoseDetectionResult(
            selectedSide=selected_side,
            landmarks=list(landmarks.values()),
            selectedLandmarks=selected,
            averageConfidence=0.95,
            valid=True,
            warnings=[],
            overlayImagePath=None,
        )


def test_analysis_downloads_selected_frames_to_temp_and_prepares_r2_overlays():
    object_storage = FakeObjectStorage()
    frames = _r2_frames()
    for frame in frames:
        object_storage.objects[frame.imagePath or ""] = b"image"
    fit_session = _video_session().model_copy(
        update={
            "status": "frames_selected",
            "selectedFrames": SelectedFrameIds(
                bottom="frame_001",
                top="frame_002",
                stable="frame_003",
            ),
        }
    )
    pose_service = FakePoseService()

    results = AnalysisService(
        pose_service=pose_service,
        object_storage=object_storage,
    ).analyze_selected_frames(fit_session, frames)

    assert [result.overlayImagePath for result in results] == [
        "fits/fit_test/overlays/bottom.jpg",
        "fits/fit_test/overlays/top.jpg",
        "fits/fit_test/overlays/stable.jpg",
    ]
    assert all(
        result.overlayImageUrl == (
            f"/static/fits/fit_test/overlays/{result.frameType}.jpg"
        )
        for result in results
    )
    assert all(not path.exists() for path in pose_service.detected_paths)


def test_report_uploads_final_overlays_and_leaves_no_temp_files():
    object_storage = FakeObjectStorage()
    frames = _r2_frames()
    image_bytes = _jpeg_bytes()
    for frame in frames:
        object_storage.objects[frame.imagePath or ""] = image_bytes
    pose_results = [
        result.model_copy(
            update={
                "overlayImagePath": (
                    f"fits/fit_test/overlays/{result.frameType}.jpg"
                ),
                "overlayImageUrl": (
                    f"/static/fits/fit_test/overlays/{result.frameType}.jpg"
                ),
            }
        )
        for result in make_pose_results()
    ]

    report = ReportService(object_storage=object_storage).build_report(
        fit_session=_video_session(),
        frames=frames,
        pose_results=pose_results,
    )

    assert {
        key
        for key in object_storage.objects
        if "/overlays/" in key
    } == {
        "fits/fit_test/overlays/bottom.jpg",
        "fits/fit_test/overlays/top.jpg",
        "fits/fit_test/overlays/stable.jpg",
    }
    assert report.frames is not None
    assert (
        report.frames.bottom.overlayImageUrl
        == "/static/fits/fit_test/overlays/bottom.jpg"
    )
    assert all(
        not path.exists()
        for path in [
            *object_storage.upload_source_paths,
            *object_storage.download_destination_paths,
        ]
    )
