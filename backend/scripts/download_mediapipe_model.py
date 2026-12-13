import hashlib
from pathlib import Path
from urllib.request import urlopen

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_full/float16/1/pose_landmarker_full.task"
)
MODEL_SHA256 = "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1"
DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[1] / "models" / "pose_landmarker_full.task"
)
DOWNLOAD_CHUNK_SIZE_BYTES = 1024 * 1024


def ensure_model(
    *,
    destination: Path = DEFAULT_MODEL_PATH,
    url: str = MODEL_URL,
    expected_sha256: str = MODEL_SHA256,
) -> str:
    if destination.exists() and _sha256(destination) == expected_sha256:
        return "present"

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.with_suffix(f"{destination.suffix}.download")
    digest = hashlib.sha256()

    try:
        with urlopen(url, timeout=60) as response, temporary_path.open("wb") as output:
            while chunk := response.read(DOWNLOAD_CHUNK_SIZE_BYTES):
                digest.update(chunk)
                output.write(chunk)

        actual_sha256 = digest.hexdigest()
        if actual_sha256 != expected_sha256:
            raise RuntimeError(
                "Downloaded MediaPipe model checksum mismatch: "
                f"expected {expected_sha256}, got {actual_sha256}."
            )

        temporary_path.replace(destination)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return "downloaded"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(DOWNLOAD_CHUNK_SIZE_BYTES):
            digest.update(chunk)

    return digest.hexdigest()


def main() -> None:
    status = ensure_model()
    print(f"MediaPipe model {status}: {DEFAULT_MODEL_PATH}")


if __name__ == "__main__":
    main()
