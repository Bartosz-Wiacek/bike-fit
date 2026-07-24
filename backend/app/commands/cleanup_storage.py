import argparse
from pathlib import Path

from dotenv import load_dotenv

from app.services.cleanup_service import CleanupService
from app.services.object_storage_service import configured_object_storage


def main() -> None:
    load_dotenv(
        Path(__file__).resolve().parents[2] / ".env",
        override=False,
    )
    parser = argparse.ArgumentParser(
        description="Delete expired bike-fit media and metadata.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Count expired files without deleting them.",
    )
    args = parser.parse_args()

    result = CleanupService(
        object_storage=configured_object_storage()
    ).cleanup(dry_run=args.dry_run)
    action = "matched" if result.dry_run else "deleted"
    print(
        "Storage cleanup "
        f"{action}: rawVideos={result.raw_video_files}, "
        f"derivedMedia={result.derived_media_files}, "
        f"metadata={result.metadata_files}, "
        f"emptyDirectoriesRemoved={result.empty_directories}, "
        f"dryRun={str(result.dry_run).lower()}"
    )


if __name__ == "__main__":
    main()
