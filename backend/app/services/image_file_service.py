from pathlib import Path
from uuid import uuid4

import cv2


def write_image_atomic(destination: Path, image) -> bool:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.with_name(
        f".{destination.stem}.{uuid4().hex}.tmp{destination.suffix}"
    )

    try:
        if not cv2.imwrite(str(temporary_path), image):
            return False

        temporary_path.replace(destination)
        return True
    finally:
        temporary_path.unlink(missing_ok=True)
