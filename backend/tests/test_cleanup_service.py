import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.services.cleanup_service import CleanupService
from app.services.object_storage_service import StoredObject


def _write_file(path: Path, modified_at: datetime) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"test")
    timestamp = modified_at.timestamp()
    os.utime(path, (timestamp, timestamp))


def test_cleanup_applies_raw_and_derived_retention_windows(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("RAW_VIDEO_RETENTION_HOURS", "24")
    monkeypatch.setenv("DERIVED_DATA_RETENTION_DAYS", "7")
    now = datetime(2026, 7, 23, 12, tzinfo=UTC)
    upload_dir = tmp_path / "uploads"
    data_dir = tmp_path / "data"

    old_raw_video = upload_dir / "fit_old_raw" / "source.mp4"
    recent_raw_video = upload_dir / "fit_recent_raw" / "source.mov"
    old_frame = upload_dir / "fit_media" / "frames" / "frame_001.jpg"
    old_overlay = upload_dir / "fit_media" / "overlays" / "frame_001.jpg"
    recent_frame = upload_dir / "fit_recent_media" / "frames" / "frame_001.jpg"
    old_metadata = data_dir / "reports" / "fit_old.json"
    recent_metadata = data_dir / "reports" / "fit_recent.json"
    unrelated_file = data_dir / "keep.txt"

    _write_file(old_raw_video, now - timedelta(hours=24, seconds=1))
    _write_file(recent_raw_video, now - timedelta(hours=23))
    _write_file(old_frame, now - timedelta(days=7, seconds=1))
    _write_file(old_overlay, now - timedelta(days=8))
    _write_file(recent_frame, now - timedelta(days=6))
    _write_file(old_metadata, now - timedelta(days=8))
    _write_file(recent_metadata, now - timedelta(days=6))
    _write_file(unrelated_file, now - timedelta(days=30))

    result = CleanupService(upload_dir=upload_dir, data_dir=data_dir).cleanup(
        now=now,
    )

    assert result.raw_video_files == 1
    assert result.derived_media_files == 2
    assert result.metadata_files == 1
    assert result.empty_directories > 0
    assert not old_raw_video.exists()
    assert recent_raw_video.exists()
    assert not old_frame.exists()
    assert not old_overlay.exists()
    assert recent_frame.exists()
    assert not old_metadata.exists()
    assert recent_metadata.exists()
    assert unrelated_file.exists()


def test_cleanup_dry_run_does_not_delete_expired_files(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("RAW_VIDEO_RETENTION_HOURS", "24")
    monkeypatch.setenv("DERIVED_DATA_RETENTION_DAYS", "7")
    now = datetime(2026, 7, 23, 12, tzinfo=UTC)
    upload_dir = tmp_path / "uploads"
    data_dir = tmp_path / "data"
    old_raw_video = upload_dir / "fit_old" / "source.webm"
    old_metadata = data_dir / "fit_sessions" / "fit_old.json"
    _write_file(old_raw_video, now - timedelta(days=2))
    _write_file(old_metadata, now - timedelta(days=8))

    result = CleanupService(upload_dir=upload_dir, data_dir=data_dir).cleanup(
        now=now,
        dry_run=True,
    )

    assert result.raw_video_files == 1
    assert result.derived_media_files == 0
    assert result.metadata_files == 1
    assert result.empty_directories == 0
    assert old_raw_video.exists()
    assert old_metadata.exists()


class FakeObjectStorage:
    def __init__(self, objects):
        self.objects = objects
        self.deleted: list[str] = []

    def list_objects(self, prefix):
        return [item for item in self.objects if item.key.startswith(prefix)]

    def delete_objects(self, keys):
        self.deleted.extend(keys)


def test_r2_cleanup_applies_raw_and_derived_retention_windows(monkeypatch):
    monkeypatch.setenv("RAW_VIDEO_RETENTION_HOURS", "24")
    monkeypatch.setenv("DERIVED_DATA_RETENTION_DAYS", "7")
    now = datetime(2026, 7, 23, 12, tzinfo=UTC)
    object_storage = FakeObjectStorage(
        [
            StoredObject(
                key="fits/fit_test/source/video.mp4",
                last_modified=now - timedelta(days=2),
            ),
            StoredObject(
                key="fits/fit_test/frames/frame_001.jpg",
                last_modified=now - timedelta(days=8),
            ),
            StoredObject(
                key="fits/fit_test/overlays/bottom.jpg",
                last_modified=now - timedelta(days=6),
            ),
            StoredObject(
                key="fits/fit_test/metadata/report.json",
                last_modified=now - timedelta(days=8),
            ),
        ]
    )

    result = CleanupService(object_storage=object_storage).cleanup(now=now)

    assert result.raw_video_files == 1
    assert result.derived_media_files == 1
    assert result.metadata_files == 1
    assert result.empty_directories == 0
    assert object_storage.deleted == [
        "fits/fit_test/source/video.mp4",
        "fits/fit_test/frames/frame_001.jpg",
        "fits/fit_test/metadata/report.json",
    ]
