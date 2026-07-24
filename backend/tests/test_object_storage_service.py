from datetime import UTC, datetime
from io import BytesIO

from botocore.exceptions import ClientError

from app.services.object_storage_service import ObjectStorageService


class FakeS3Client:
    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.uploads: list[tuple] = []
        self.deleted: list[str] = []

    def upload_file(self, source, bucket, key, ExtraArgs=None):
        with open(source, "rb") as file:
            self.objects[key] = file.read()
        self.uploads.append((bucket, key, ExtraArgs))

    def download_file(self, bucket, key, destination):
        if key not in self.objects:
            raise ClientError(
                {"Error": {"Code": "NoSuchKey", "Message": "missing"}},
                "GetObject",
            )
        with open(destination, "wb") as file:
            file.write(self.objects[key])

    def put_object(self, *, Bucket, Key, Body, ContentType):
        self.objects[Key] = Body

    def get_object(self, *, Bucket, Key):
        if Key not in self.objects:
            raise ClientError(
                {"Error": {"Code": "NoSuchKey", "Message": "missing"}},
                "GetObject",
            )
        return {"Body": BytesIO(self.objects[Key])}

    def generate_presigned_url(self, operation, *, Params, ExpiresIn):
        return f"https://signed.example/{Params['Key']}?expires={ExpiresIn}"

    def list_objects_v2(self, **request):
        now = datetime(2026, 7, 24, tzinfo=UTC)
        return {
            "IsTruncated": False,
            "Contents": [
                {"Key": key, "LastModified": now}
                for key in sorted(self.objects)
                if key.startswith(request["Prefix"])
            ],
        }

    def delete_objects(self, *, Bucket, Delete):
        for item in Delete["Objects"]:
            self.objects.pop(item["Key"], None)
            self.deleted.append(item["Key"])


def make_service(client: FakeS3Client) -> ObjectStorageService:
    return ObjectStorageService(
        bucket_name="bucket",
        endpoint_url="https://account.r2.cloudflarestorage.com",
        access_key_id="access",
        secret_access_key="secret",
        signed_url_ttl_seconds=600,
        client=client,
    )


def test_upload_download_and_signed_url(tmp_path):
    client = FakeS3Client()
    service = make_service(client)
    source = tmp_path / "frame.jpg"
    destination = tmp_path / "downloaded" / "frame.jpg"
    source.write_bytes(b"image")

    service.upload_file(source, "fits/fit_test/frames/frame.jpg", content_type="image/jpeg")
    service.download_file("fits/fit_test/frames/frame.jpg", destination)

    assert destination.read_bytes() == b"image"
    assert client.uploads == [
        ("bucket", "fits/fit_test/frames/frame.jpg", {"ContentType": "image/jpeg"})
    ]
    assert (
        service.signed_download_url("fits/fit_test/frames/frame.jpg")
        == "https://signed.example/fits/fit_test/frames/frame.jpg?expires=600"
    )


def test_json_round_trip_and_missing_object():
    client = FakeS3Client()
    service = make_service(client)

    service.put_json("fits/fit_test/metadata/session.json", {"id": "fit_test"})

    assert service.get_json("fits/fit_test/metadata/session.json") == {
        "id": "fit_test"
    }
    assert service.get_json("fits/missing/metadata/session.json") is None


def test_list_and_delete_objects():
    client = FakeS3Client()
    service = make_service(client)
    client.objects = {
        "fits/fit_a/source/video.mp4": b"a",
        "fits/fit_b/source/video.mp4": b"b",
        "other/key": b"c",
    }

    objects = service.list_objects("fits/")
    service.delete_objects([item.key for item in objects])

    assert [item.key for item in objects] == [
        "fits/fit_a/source/video.mp4",
        "fits/fit_b/source/video.mp4",
    ]
    assert client.deleted == [
        "fits/fit_a/source/video.mp4",
        "fits/fit_b/source/video.mp4",
    ]
    assert client.objects == {"other/key": b"c"}
