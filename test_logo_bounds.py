import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import compose


class LogoTests(unittest.TestCase):
    def test_oversized_logo_fails_before_decode_and_closes_file(self):
        with tempfile.TemporaryDirectory() as td, Image.new("RGB", (80, 60), "white") as base:
            path = Path(td) / "mark.png"
            with Image.new("RGBA", (3, 4), "red") as mark:
                mark.save(path)
            with patch.object(compose, "MAX_IMAGE_PIXELS", 12):
                self.assertIs(compose.add_logo(base, path), base)
            with Image.open(path) as source:
                handle = source.fp
                with patch.object(compose, "MAX_IMAGE_PIXELS", 11), \
                        patch.object(compose.Image, "open", return_value=source), \
                        patch.object(source, "load", side_effect=AssertionError("decoded oversized logo")):
                    with self.assertRaisesRegex(ValueError, "pixel limit"):
                        compose.add_logo(base, path)
                self.assertTrue(handle.closed)

    def test_tiny_canvas_and_tall_or_flat_marks_stay_visible_and_in_bounds(self):
        for canvas, mark in [((5, 5), (12, 1)), ((100, 48), (2, 200)), ((80, 60), (300, 1))]:
            with self.subTest(canvas=canvas, mark=mark), tempfile.TemporaryDirectory() as td, \
                    Image.new("RGB", canvas, "black") as base:
                path = Path(td) / "mark.png"
                with Image.new("RGBA", mark, "white") as image:
                    image.save(path)
                compose.add_logo(base, path)
                pad = min(compose.PADDING, (canvas[0] - 1) // 2, (canvas[1] - 1) // 2)
                bbox = base.getbbox()
                self.assertIsNotNone(bbox)
                left, top, right, bottom = bbox
                self.assertEqual((left, bottom), (pad, canvas[1] - pad))
                self.assertGreaterEqual(top, pad)
                self.assertLessEqual(right - left, max(1, int(canvas[0] * compose.LOGO_MAX_W_PCT)))

    def test_ordinary_logo_keeps_the_center_alpha_blend_and_padding(self):
        with tempfile.TemporaryDirectory() as td, Image.new("RGB", (120, 60), "black") as base:
            path = Path(td) / "mark.png"
            with Image.new("RGBA", (10, 8), (255, 0, 0, 128)) as mark:
                mark.save(path)
            compose.add_logo(base, path)
            self.assertEqual(base.getbbox(), (12, 40, 22, 48))
            self.assertEqual(base.getpixel((14, 42)), (128, 0, 0))
