from app.services import image_file_service


def test_write_image_atomic_replaces_destination_and_removes_temporary_file(
    monkeypatch,
    tmp_path,
):
    destination = tmp_path / "overlays" / "frame_001.jpg"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"old-image")

    def write_image(path, _image):
        with open(path, "wb") as file:
            file.write(b"new-image")
        return True

    monkeypatch.setattr(image_file_service.cv2, "imwrite", write_image)

    assert image_file_service.write_image_atomic(destination, object())
    assert destination.read_bytes() == b"new-image"
    assert list(destination.parent.glob(".*.tmp.jpg")) == []


def test_write_image_atomic_removes_partial_file_after_write_failure(
    monkeypatch,
    tmp_path,
):
    destination = tmp_path / "overlays" / "frame_001.jpg"

    def fail_write(path, _image):
        with open(path, "wb") as file:
            file.write(b"partial-image")
        return False

    monkeypatch.setattr(image_file_service.cv2, "imwrite", fail_write)

    assert not image_file_service.write_image_atomic(destination, object())
    assert not destination.exists()
    assert list(destination.parent.glob(".*.tmp.jpg")) == []
