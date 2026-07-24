import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import object_storage_settings, storage_provider


class ObjectStorageError(RuntimeError):
    pass


class ObjectNotFoundError(ObjectStorageError):
    pass


@dataclass(frozen=True)
class StoredObject:
    key: str
    last_modified: datetime


class ObjectStorageService:
    def __init__(
        self,
        *,
        bucket_name: str,
        endpoint_url: str,
        access_key_id: str,
        secret_access_key: str,
        region: str = "auto",
        signed_url_ttl_seconds: int = 900,
        client: Any | None = None,
    ):
        self.bucket_name = bucket_name
        self.signed_url_ttl_seconds = signed_url_ttl_seconds
        self.client = client or boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name=region,
            config=Config(signature_version="s3v4"),
        )

    def upload_file(
        self,
        source: Path,
        key: str,
        *,
        content_type: str | None = None,
    ) -> None:
        extra_args = {"ContentType": content_type} if content_type else None
        try:
            if extra_args is None:
                self.client.upload_file(str(source), self.bucket_name, key)
            else:
                self.client.upload_file(
                    str(source),
                    self.bucket_name,
                    key,
                    ExtraArgs=extra_args,
                )
        except ClientError as exc:
            raise ObjectStorageError(f"Could not upload object '{key}'.") from exc
        except BotoCoreError as exc:
            raise ObjectStorageError(f"Could not upload object '{key}'.") from exc

    def download_file(self, key: str, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.client.download_file(self.bucket_name, key, str(destination))
        except ClientError as exc:
            if self._is_not_found(exc):
                raise ObjectNotFoundError(f"Object '{key}' was not found.") from exc
            raise ObjectStorageError(f"Could not download object '{key}'.") from exc
        except BotoCoreError as exc:
            raise ObjectStorageError(f"Could not download object '{key}'.") from exc

    def put_json(self, key: str, payload: object) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8") + b"\n"
        try:
            self.client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=body,
                ContentType="application/json",
            )
        except ClientError as exc:
            raise ObjectStorageError(f"Could not write JSON object '{key}'.") from exc
        except BotoCoreError as exc:
            raise ObjectStorageError(f"Could not write JSON object '{key}'.") from exc

    def get_json(self, key: str) -> object | None:
        try:
            response = self.client.get_object(Bucket=self.bucket_name, Key=key)
        except ClientError as exc:
            if self._is_not_found(exc):
                return None
            raise ObjectStorageError(f"Could not read JSON object '{key}'.") from exc
        except BotoCoreError as exc:
            raise ObjectStorageError(f"Could not read JSON object '{key}'.") from exc

        try:
            return json.loads(response["Body"].read())
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ObjectStorageError(f"Object '{key}' does not contain valid JSON.") from exc

    def signed_download_url(self, key: str) -> str:
        try:
            return self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": key},
                ExpiresIn=self.signed_url_ttl_seconds,
            )
        except ClientError as exc:
            raise ObjectStorageError(
                f"Could not create a signed URL for object '{key}'."
            ) from exc
        except BotoCoreError as exc:
            raise ObjectStorageError(
                f"Could not create a signed URL for object '{key}'."
            ) from exc

    def list_objects(self, prefix: str) -> list[StoredObject]:
        objects: list[StoredObject] = []
        continuation_token: str | None = None
        try:
            while True:
                request: dict[str, object] = {
                    "Bucket": self.bucket_name,
                    "Prefix": prefix,
                }
                if continuation_token is not None:
                    request["ContinuationToken"] = continuation_token

                response = self.client.list_objects_v2(**request)
                objects.extend(
                    StoredObject(
                        key=item["Key"],
                        last_modified=item["LastModified"],
                    )
                    for item in response.get("Contents", [])
                )
                if not response.get("IsTruncated"):
                    return objects
                continuation_token = response.get("NextContinuationToken")
                if not continuation_token:
                    raise ObjectStorageError(
                        "Object listing was truncated without a continuation token."
                    )
        except ClientError as exc:
            raise ObjectStorageError(
                f"Could not list objects under prefix '{prefix}'."
            ) from exc
        except BotoCoreError as exc:
            raise ObjectStorageError(
                f"Could not list objects under prefix '{prefix}'."
            ) from exc

    def delete_objects(self, keys: list[str]) -> None:
        try:
            for offset in range(0, len(keys), 1000):
                batch = keys[offset : offset + 1000]
                if not batch:
                    continue
                self.client.delete_objects(
                    Bucket=self.bucket_name,
                    Delete={
                        "Objects": [{"Key": key} for key in batch],
                        "Quiet": True,
                    },
                )
        except ClientError as exc:
            raise ObjectStorageError("Could not delete object storage keys.") from exc
        except BotoCoreError as exc:
            raise ObjectStorageError("Could not delete object storage keys.") from exc

    def _is_not_found(self, exc: ClientError) -> bool:
        error = exc.response.get("Error", {})
        return str(error.get("Code")) in {"404", "NoSuchKey", "NotFound"}


def configured_object_storage() -> ObjectStorageService | None:
    if storage_provider() != "s3":
        return None

    settings = object_storage_settings()
    return ObjectStorageService(
        bucket_name=settings.bucket_name,
        endpoint_url=settings.endpoint_url,
        access_key_id=settings.access_key_id,
        secret_access_key=settings.secret_access_key,
        region=settings.region,
        signed_url_ttl_seconds=settings.signed_url_ttl_seconds,
    )
