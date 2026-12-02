"""Write finished frames to a PNG file instead of a framebuffer.

For running Estante away from its screen: another server shows the file (in a browser,
a kiosk, a dashboard). Every frame replaces the file atomically (a temporary file in the
same directory, then `os.replace`), so a reader that opens it at any moment gets a whole
frame. `frame` counts the frames written since start, so a page can tell a new frame
from the one it already has.

`write(img)` takes a Pillow image. `show(pixels, size)` and `blank(on)` match the
framebuffer writers (packed RGB at 24 bpp here), so the conductor can treat it like one.
"""
import os
import tempfile
import threading

from PIL import Image

from .display_fb import FbInfo

DEFAULT_SIZE = (1920, 1080)
# zlib level 1: a 1080p frame in well under a second on a slow core; the file is read locally
PNG_COMPRESS_LEVEL = 1


class PngFramebuffer:
    def __init__(self, path, size=DEFAULT_SIZE):
        self.path = path
        w, h = (int(v) for v in size)
        self.info = FbInfo(w, h, 24, w * 3)
        self.frame = 0
        self.blank_calls = []
        self._lock = threading.Lock()

    def write(self, img):
        """Replace the file with `img` (as RGB PNG) in one step; bumps `frame` once written."""
        img = img.convert("RGB")
        directory = os.path.dirname(os.path.abspath(self.path))
        with self._lock:
            os.makedirs(directory, exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".frame-", suffix=".png.tmp", dir=directory)
            try:
                with os.fdopen(fd, "wb") as f:
                    img.save(f, "PNG", compress_level=PNG_COMPRESS_LEVEL)
                os.chmod(tmp, 0o644)
                os.replace(tmp, self.path)
            except BaseException:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise
            self.frame += 1

    def show(self, pixels, size):
        """Write a frame given as packed RGB bytes of `size`, like the framebuffer writers."""
        w, h = size
        if len(pixels) != w * h * 3:
            raise ValueError(f"{len(pixels)} bytes for a {w}x{h} frame at 24 bpp")
        self.write(Image.frombytes("RGB", (w, h), bytes(pixels)))

    def read(self):
        """The bytes of the last frame written, or None before the first one."""
        try:
            with open(self.path, "rb") as f:
                return f.read()
        except FileNotFoundError:
            return None

    def blank(self, on):
        """No panel to power: recorded only, never refused (the shown page owns the power)."""
        self.blank_calls.append(bool(on))
        return True

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
