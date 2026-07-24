from datetime import UTC, datetime
from pathlib import Path

from app.services.object_storage_service import StoredObject


class FakeObjectStorage:
    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.json_objects: dict[str, object] = {}
        self.upload_source_paths: list[Path] = []
        self.download_destination_paths: list[Path] = []
        self.deleted: list[str] = []

    def upload_file(
        self,
        source: Path,
        key: str,
        *,
        content_type: str | None = None,
    ) -> None:
        self.upload_source_paths.append(Path(source))
        self.objects[key] = Path(source).read_bytes()

    def download_file(self, key: str, destination: Path) -> None:
        self.download_destination_paths.append(Path(destination))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self.objects[key])

    def put_json(self, key: str, payload: object) -> None:
        self.json_objects[key] = payload

    def get_json(self, key: str) -> object | None:
        return self.json_objects.get(key)

    def signed_download_url(self, key: str) -> str:
        return f"https://signed.example/{key}"

    def list_objects(self, prefix: str) -> list[StoredObject]:
        now = datetime.now(UTC)
        return [
            StoredObject(key=key, last_modified=now)
            for key in sorted([*self.objects, *self.json_objects])
            if key.startswith(prefix)
        ]

    def delete_objects(self, keys: list[str]) -> None:
        for key in keys:
            self.objects.pop(key, None)
            self.json_objects.pop(key, None)
            self.deleted.append(key)
