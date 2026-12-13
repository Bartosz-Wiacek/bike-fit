from app.main import _is_allowed_media_filename, _is_safe_fit_id


def test_media_proxy_accepts_only_generated_media_names():
    assert _is_safe_fit_id("fit_123abc")
    assert _is_allowed_media_filename("frames", "frame_001.jpg")
    assert _is_allowed_media_filename("overlays", "bottom.jpg")
    assert _is_allowed_media_filename("overlays", "frame_019.jpg")


def test_media_proxy_rejects_paths_and_unexpected_extensions():
    assert not _is_safe_fit_id("../fit_test")
    assert not _is_allowed_media_filename("frames", "../frame_001.jpg")
    assert not _is_allowed_media_filename("frames", "frame_001.png")
    assert not _is_allowed_media_filename("overlays", "source.jpg")


def test_local_media_excludes_sources_and_symlinks(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app import main

    monkeypatch.setattr(main, "object_storage", None)
    monkeypatch.setattr(main, "uploads_dir", tmp_path)
    frames = tmp_path / "fit_test" / "frames"
    frames.mkdir(parents=True)
    source = frames.parent / "source.mp4"
    source.write_bytes(b"private")
    (frames / "frame_001.jpg").symlink_to(source)
    (frames / "frame_002.jpg").write_bytes(b"image")
    client = TestClient(main.app)
    base = "/static/fits/fit_test"
    assert client.get(f"{base}/source.mp4").status_code == 404
    assert client.get(f"{base}/frames/frame_001.jpg").status_code == 404
    response = client.get(f"{base}/frames/frame_002.jpg")
    assert response.content == b"image"
    assert "no-store" in response.headers["cache-control"]


def test_reject_chunked_and_oversized_requests_before_parsing():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    assert client.post("/fits/fit_test/video", content=iter([b"body"])).status_code == 411
    assert client.post("/fits/fit_test/video", headers={"content-length": "99999999999"}).status_code == 413
    response = client.post("/fits", json={"bikeType": "personal text"})
    assert response.status_code == 422
    assert "personal text" not in response.text
