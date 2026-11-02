from app.services.pose_service import PoseService
from scripts.download_mediapipe_model import DEFAULT_MODEL_PATH


def test_runtime_default_uses_the_model_installed_by_the_build(monkeypatch):
    monkeypatch.delenv("MEDIAPIPE_POSE_MODEL_PATH", raising=False)

    assert PoseService().model_path == DEFAULT_MODEL_PATH
    assert DEFAULT_MODEL_PATH.name == "pose_landmarker_full.task"


def test_explicit_model_path_takes_precedence_over_environment(monkeypatch, tmp_path):
    configured = tmp_path / "configured.task"
    explicit = tmp_path / "explicit.task"
    monkeypatch.setenv("MEDIAPIPE_POSE_MODEL_PATH", str(configured))

    assert PoseService().model_path == configured
    assert PoseService(model_path=explicit).model_path == explicit
