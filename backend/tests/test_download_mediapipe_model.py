import hashlib
from io import BytesIO

import pytest

from scripts import download_mediapipe_model


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def test_ensure_model_skips_download_when_checksum_matches(
    monkeypatch,
    tmp_path,
):
    content = b"existing-model"
    destination = tmp_path / "pose_landmarker_lite.task"
    destination.write_bytes(content)

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("urlopen should not be called")

    monkeypatch.setattr(download_mediapipe_model, "urlopen", fail_if_called)

    status = download_mediapipe_model.ensure_model(
        destination=destination,
        expected_sha256=_sha256(content),
    )

    assert status == "present"
    assert destination.read_bytes() == content


def test_ensure_model_downloads_and_verifies_model(
    monkeypatch,
    tmp_path,
):
    content = b"downloaded-model"
    destination = tmp_path / "pose_landmarker_lite.task"
    monkeypatch.setattr(
        download_mediapipe_model,
        "urlopen",
        lambda *_args, **_kwargs: BytesIO(content),
    )

    status = download_mediapipe_model.ensure_model(
        destination=destination,
        expected_sha256=_sha256(content),
    )

    assert status == "downloaded"
    assert destination.read_bytes() == content


def test_ensure_model_rejects_checksum_mismatch_and_removes_partial_file(
    monkeypatch,
    tmp_path,
):
    destination = tmp_path / "pose_landmarker_lite.task"
    monkeypatch.setattr(
        download_mediapipe_model,
        "urlopen",
        lambda *_args, **_kwargs: BytesIO(b"unexpected-model"),
    )

    with pytest.raises(RuntimeError, match="checksum mismatch"):
        download_mediapipe_model.ensure_model(
            destination=destination,
            expected_sha256=_sha256(b"expected-model"),
        )

    assert not destination.exists()
    assert not destination.with_suffix(".task.download").exists()
