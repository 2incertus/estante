import os
import threading

import pytest
from PIL import Image

from estante_lib.display_png import PngFramebuffer


def _solid(colour, size=(1920, 1080)):
    return Image.new("RGB", size, colour)


def test_png_write_is_atomic(tmp_path):
    """A reader opening the file at any moment gets a whole frame, never a partial one."""
    path = str(tmp_path / "frame.png")
    fb = PngFramebuffer(path)
    colours = [(i * 12, 255 - i * 12, (i * 37) % 256) for i in range(20)]
    fb.write(_solid(colours[0]))
    done = threading.Event()
    problems = []
    seen = set()

    def reader():
        while not done.is_set():
            try:
                with Image.open(path) as img:
                    img.load()
                    assert img.size == (1920, 1080)
                    seen.add(img.getpixel((960, 540))[:3])
            except Exception as e:  # noqa: BLE001  any failure here is the bug under test
                problems.append(repr(e))

    readers = [threading.Thread(target=reader) for _ in range(2)]
    for t in readers:
        t.start()
    try:
        for colour in colours[1:]:
            fb.write(_solid(colour))
    finally:
        done.set()
        for t in readers:
            t.join(timeout=30)
    assert problems == []
    assert seen and seen <= set(colours)
    with Image.open(path) as img:
        assert img.getpixel((0, 0))[:3] == colours[-1]
    # no temporary file left next to the frame
    assert sorted(os.listdir(tmp_path)) == ["frame.png"]


def test_frame_counter(tmp_path):
    fb = PngFramebuffer(str(tmp_path / "frame.png"))
    assert fb.frame == 0
    assert not (tmp_path / "frame.png").exists()
    for n in range(1, 4):
        fb.write(_solid((n, n, n)))
        assert fb.frame == n


def test_write_converts_to_rgb_and_keeps_the_size(tmp_path):
    fb = PngFramebuffer(str(tmp_path / "frame.png"))
    fb.write(Image.new("RGBA", (1920, 1080), (10, 20, 30, 128)))
    with Image.open(tmp_path / "frame.png") as img:
        assert img.format == "PNG" and img.mode == "RGB" and img.size == (1920, 1080)


def test_show_takes_rgb_bytes_like_the_framebuffer(tmp_path):
    fb = PngFramebuffer(str(tmp_path / "frame.png"), size=(4, 2))
    assert (fb.info.width, fb.info.height, fb.info.bpp, fb.info.stride) == (4, 2, 24, 12)
    fb.show(bytes([255, 0, 0]) * 8, fb.info.size)
    assert fb.frame == 1
    with Image.open(tmp_path / "frame.png") as img:
        assert img.size == (4, 2) and img.getpixel((3, 1)) == (255, 0, 0)
    with pytest.raises(ValueError):
        fb.show(b"\x00" * 5, (4, 2))


def test_blank_is_recorded_and_never_refused(tmp_path):
    fb = PngFramebuffer(str(tmp_path / "frame.png"))
    assert fb.blank(True) is True and fb.blank(False) is True
    assert fb.blank_calls == [True, False]
    with fb:
        pass
    fb.close()  # closing twice is harmless


def test_a_failed_write_leaves_the_last_frame(tmp_path, monkeypatch):
    path = tmp_path / "frame.png"
    fb = PngFramebuffer(str(path))
    fb.write(_solid((1, 2, 3)))

    def boom(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(Image.Image, "save", boom)
    with pytest.raises(OSError):
        fb.write(_solid((9, 9, 9)))
    assert fb.frame == 1
    assert sorted(os.listdir(tmp_path)) == ["frame.png"]
    monkeypatch.undo()
    with Image.open(path) as img:
        assert img.getpixel((0, 0)) == (1, 2, 3)


def test_the_directory_is_created(tmp_path):
    path = tmp_path / "out" / "frame.png"
    PngFramebuffer(str(path)).write(_solid((0, 0, 0), (8, 8)))
    assert path.is_file()
