import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import compose


class FrameScalingTests(unittest.TestCase):
    def test_narrow_frames_keep_one_pixel_of_width_at_either_scaling_stage(self):
        for target, height in [(8, 5), (100, 3)]:
            with self.subTest(target=target, height=height), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                images = root / "images"
                images.mkdir()
                for name, size, color in [("a.png", (1, 16), "red"), ("b.png", (4, height), "blue")]:
                    with Image.new("RGB", size, color) as image:
                        image.save(images / name)
                with patch.object(compose, "IMAGES_DIR", images), \
                        patch.object(compose, "OUTPUT_DIR", root / "out"), \
                        patch.object(compose, "LOGO_PATH", root / "absent.png"), \
                        patch.object(compose, "TARGET_HEIGHT", target), patch("builtins.print"):
                    compose.main()
                with Image.open(root / "out/collage_2.jpg") as collage:
                    self.assertEqual(collage.size, (5, height))

    def test_aligned_frames_are_not_resampled_when_another_frame_needs_alignment(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            paths = []
            for n, height in enumerate([8, 8, 8, 16]):
                path = root / f"{n}.png"
                with Image.new("RGB", (8, height), (n * 50, 0, 0)) as image:
                    image.save(path)
                paths.append(path)
            resize = Image.Image.resize
            calls = []
            def counted(image, size, *args, **kwargs):
                calls.append((image.size, size))
                return resize(image, size, *args, **kwargs)
            with patch.object(Image.Image, "resize", counted):
                frames = compose.load_and_normalise(paths)
            try:
                self.assertEqual(calls, [((8, 16), (4, 8))])
                self.assertEqual([f.getpixel((0, 0)) for f in frames], [(n * 50, 0, 0) for n in range(4)])
            finally:
                for frame in frames:
                    frame.close()
