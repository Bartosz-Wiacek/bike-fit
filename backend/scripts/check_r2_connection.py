from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv

from app.services.object_storage_service import configured_object_storage


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    load_dotenv(backend_dir / ".env", override=False)
    object_storage = configured_object_storage()
    if object_storage is None:
        raise RuntimeError(
            "R2 check requires STORAGE_PROVIDER=s3."
        )

    check_key = f"_checks/r2-{uuid4().hex}.json"
    payload = {"status": "ok"}
    object_created = False
    try:
        object_storage.put_json(check_key, payload)
        object_created = True
        if object_storage.get_json(check_key) != payload:
            raise RuntimeError("R2 write succeeded but read verification failed.")
    finally:
        if object_created:
            object_storage.delete_objects([check_key])

    print("R2 connection ok: write, read, and delete succeeded.")


if __name__ == "__main__":
    main()
