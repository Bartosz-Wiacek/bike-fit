import argparse

from app.services.cleanup_service import CleanupService


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Delete expired local bike-fit media and metadata.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Count expired files without deleting them.",
    )
    args = parser.parse_args()

    result = CleanupService().cleanup(dry_run=args.dry_run)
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
