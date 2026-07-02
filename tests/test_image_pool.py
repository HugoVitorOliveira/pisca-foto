import random

from pisca_foto.image_pool import ImagePool


def _touch(folder, name):
    (folder / name).write_bytes(b"x")


def test_lists_only_supported_images(tmp_path):
    _touch(tmp_path, "a.png")
    _touch(tmp_path, "b.JPG")
    _touch(tmp_path, "notes.txt")
    _touch(tmp_path, "c.webp")
    pool = ImagePool(tmp_path)
    names = sorted(p.name for p in pool.list_images())
    assert names == ["a.png", "b.JPG", "c.webp"]


def test_pick_returns_none_when_empty(tmp_path):
    pool = ImagePool(tmp_path)
    assert pool.pick() is None


def test_pick_returns_an_image(tmp_path):
    _touch(tmp_path, "only.png")
    pool = ImagePool(tmp_path, rng=random.Random(1))
    assert pool.pick().name == "only.png"


def test_reload_picks_up_new_files(tmp_path):
    pool = ImagePool(tmp_path)
    assert pool.list_images() == []
    _touch(tmp_path, "new.png")
    pool.reload()
    assert [p.name for p in pool.list_images()] == ["new.png"]


def test_missing_folder_is_empty(tmp_path):
    pool = ImagePool(tmp_path / "does-not-exist")
    assert pool.list_images() == []
    assert pool.pick() is None
