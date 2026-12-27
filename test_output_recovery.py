import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import compose


class OutputRecoveryTests(unittest.TestCase):
    def test_partial_encoder_failure_preserves_old_output_or_leaves_no_new_output(self):
        def partial_save(image, target, *args, **kwargs):
            if hasattr(target, "write"):
                target.write(b"partial")
            else:
                Path(target).write_bytes(b"partial")
            raise OSError("simulated encoder failure")
        for exists in (False, True):
            with self.subTest(exists=exists), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                target = root / "collage_2.jpg"
                with Image.new("RGB", (10, 8), "red") as image, patch.object(compose, "OUTPUT_DIR", root):
                    if exists:
                        image.save(target)
                        before = target.read_bytes()
                    with patch.object(Image.Image, "save", partial_save), patch("builtins.print") as message:
                        with self.assertRaisesRegex(OSError, "encoder failure"):
                            compose.save(image, "collage_2")
                        message.assert_not_called()
                    self.assertEqual(sorted(root.iterdir()), [target] if exists else [])
                    if exists:
                        self.assertEqual(target.read_bytes(), before)

    def test_success_is_byte_identical_and_preserves_existing_file_permissions(self):
        with tempfile.TemporaryDirectory() as td, Image.new("RGB", (12, 7), "blue") as image:
            root = Path(td)
            target = root / "collage_2.jpg"
            control = root / "control.jpg"
            image.save(control, quality=92, subsampling=0, optimize=True)
            target.write_bytes(b"old")
            if os.name == "posix":
                target.chmod(0o640)
            with patch.object(compose, "OUTPUT_DIR", root), patch("builtins.print") as message:
                compose.save(image, "collage_2")
            self.assertEqual(set(root.iterdir()), {control, target})
            self.assertEqual(target.read_bytes(), control.read_bytes())
            if os.name == "posix":
                self.assertEqual(target.stat().st_mode & 0o777, 0o640)
            message.assert_called_once()

    def test_symlinked_output_updates_its_target(self):
        with tempfile.TemporaryDirectory() as td, Image.new("RGB", (12, 7), "blue") as image:
            root = Path(td)
            real, out = root / "real", root / "out"
            real.mkdir()
            out.mkdir()
            (real / "kept.jpg").write_bytes(b"old")
            try:
                (out / "collage_2.jpg").symlink_to(real / "kept.jpg")
            except OSError:
                self.skipTest("this account cannot create symlinks")
            with patch.object(compose, "OUTPUT_DIR", out), patch("builtins.print"):
                compose.save(image, "collage_2")
            self.assertTrue((out / "collage_2.jpg").is_symlink())
            with Image.open(real / "kept.jpg") as saved:
                self.assertEqual(saved.size, (12, 7))
            self.assertEqual([p.name for p in real.iterdir()], ["kept.jpg"])

    def test_read_only_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td, Image.new("RGB", (12, 7), "blue") as image:
            target = Path(td) / "collage_2.jpg"
            target.write_bytes(b"keep")
            with patch.object(compose, "OUTPUT_DIR", Path(td)), \
                    patch.object(compose.os, "access", return_value=False), \
                    self.assertRaisesRegex(PermissionError, "read-only"):
                compose.save(image, "collage_2")
            self.assertEqual(target.read_bytes(), b"keep")
