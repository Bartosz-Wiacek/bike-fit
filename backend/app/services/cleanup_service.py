import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.core.config import (
    derived_data_retention_days,
    raw_video_retention_hours,
)
from app.services.object_storage_service import ObjectStorageService, StoredObject


@dataclass(frozen=True)
class CleanupResult:
    raw_video_files: int
    derived_media_files: int
    metadata_files: int
    empty_directories: int
    dry_run: bool


class CleanupService:
    def __init__(
        self,
        upload_dir: Path | None = None,
        data_dir: Path | None = None,
        object_storage: ObjectStorageService | None = None,
    ):
        self.object_storage = object_storage
        backend_dir = Path(__file__).resolve().parents[2]
        configured_upload_dir = upload_dir or Path(os.getenv("UPLOAD_DIR", "./uploads"))
        self.upload_dir = (
            configured_upload_dir
            if configured_upload_dir.is_absolute()
            else backend_dir / configured_upload_dir
        )
        self.data_dir = data_dir or backend_dir / "data"

    def cleanup(
        self,
        *,
        now: datetime | None = None,
        dry_run: bool = False,
    ) -> CleanupResult:
        reference_time = now or datetime.now(UTC)
        raw_video_cutoff = reference_time - timedelta(
            hours=raw_video_retention_hours()
        )
        derived_data_cutoff = reference_time - timedelta(
            days=derived_data_retention_days()
        )

        if self.object_storage is not None:
            return self._cleanup_object_storage(
                raw_video_cutoff=raw_video_cutoff,
                derived_data_cutoff=derived_data_cutoff,
                dry_run=dry_run,
            )

        raw_video_files = self._cleanup_raw_videos(raw_video_cutoff, dry_run)
        derived_media_files = self._cleanup_derived_media(
            derived_data_cutoff,
            dry_run,
        )
        metadata_files = self._cleanup_metadata(derived_data_cutoff, dry_run)
        empty_directories = 0 if dry_run else self._remove_empty_directories()

        return CleanupResult(
            raw_video_files=raw_video_files,
            derived_media_files=derived_media_files,
            metadata_files=metadata_files,
            empty_directories=empty_directories,
            dry_run=dry_run,
        )

    def _cleanup_object_storage(
        self,
        *,
        raw_video_cutoff: datetime,
        derived_data_cutoff: datetime,
        dry_run: bool,
    ) -> CleanupResult:
        objects = self.object_storage.list_objects("fits/")
        raw_videos = self._expired_objects(
            objects,
            path_marker="/source/",
            cutoff=raw_video_cutoff,
        )
        derived_media = [
            *self._expired_objects(
                objects,
                path_marker="/frames/",
                cutoff=derived_data_cutoff,
            ),
            *self._expired_objects(
                objects,
                path_marker="/overlays/",
                cutoff=derived_data_cutoff,
            ),
        ]
        metadata = self._expired_objects(
            objects,
            path_marker="/metadata/",
            cutoff=derived_data_cutoff,
        )

        if not dry_run:
            self.object_storage.delete_objects(
                [
                    item.key
                    for item in [*raw_videos, *derived_media, *metadata]
                ]
            )

        return CleanupResult(
            raw_video_files=len(raw_videos),
            derived_media_files=len(derived_media),
            metadata_files=len(metadata),
            empty_directories=0,
            dry_run=dry_run,
        )

    def _expired_objects(
        self,
        objects: list[StoredObject],
        *,
        path_marker: str,
        cutoff: datetime,
    ) -> list[StoredObject]:
        return [
            item
            for item in objects
            if path_marker in item.key and item.last_modified <= cutoff
        ]

    def _cleanup_raw_videos(self, cutoff: datetime, dry_run: bool) -> int:
        if not self.upload_dir.exists():
            return 0

        candidates = (
            source_path
            for fit_dir in self.upload_dir.iterdir()
            if fit_dir.is_dir() and not fit_dir.is_symlink()
            for source_path in fit_dir.glob("source.*")
        )
        return self._cleanup_files(candidates, cutoff, dry_run)

    def _cleanup_derived_media(self, cutoff: datetime, dry_run: bool) -> int:
        if not self.upload_dir.exists():
            return 0

        candidates = (
            media_path
            for fit_dir in self.upload_dir.iterdir()
            if fit_dir.is_dir() and not fit_dir.is_symlink()
            for directory_name in ("frames", "overlays")
            for media_path in self._files_under(fit_dir / directory_name)
        )
        return self._cleanup_files(candidates, cutoff, dry_run)

    def _cleanup_metadata(self, cutoff: datetime, dry_run: bool) -> int:
        if not self.data_dir.exists():
            return 0

        return self._cleanup_files(
            self.data_dir.rglob("*.json"),
            cutoff,
            dry_run,
        )

    def _cleanup_files(
        self,
        candidates,
        cutoff: datetime,
        dry_run: bool,
    ) -> int:
        matched_files = 0
        cutoff_timestamp = cutoff.timestamp()
        for path in candidates:
            try:
                modified_at = path.stat().st_mtime
            except FileNotFoundError:
                continue

            if modified_at > cutoff_timestamp:
                continue

            matched_files += 1
            if not dry_run:
                path.unlink(missing_ok=True)

        return matched_files

    def _remove_empty_directories(self) -> int:
        directories = [
            path
            for root in (self.upload_dir, self.data_dir)
            if root.exists()
            for path in root.rglob("*")
            if path.is_dir()
        ]
        removed_directories = 0
        for path in sorted(directories, key=lambda item: len(item.parts), reverse=True):
            try:
                path.rmdir()
            except OSError:
                continue
            removed_directories += 1

        return removed_directories

    def _files_under(self, directory: Path):
        if not directory.exists() or directory.is_symlink():
            return ()

        return (path for path in directory.rglob("*") if path.is_file())
