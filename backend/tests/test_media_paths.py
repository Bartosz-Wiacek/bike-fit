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
