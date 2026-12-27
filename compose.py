#!/usr/bin/env python3
"""
compose.py
Creates 2‑, 3‑ and 4‑photo progress collages with a logo in the bottom‑left corner.

Run:  python compose.py
"""

import os
import sys
import stat
from pathlib import Path
from typing import List

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("❌  Pillow is not installed. Run  pip install pillow  and try again.")

# ─────────────── Configuration ────────────────
IMAGES_DIR   = Path("images")
OUTPUT_DIR   = Path("output")
LOGO_PATH    = Path("logo.png")     # or .jpg
TARGET_HEIGHT = 1200               # px  (resize larger photos down to this height)
MAX_IMAGE_PIXELS = 40_000_000       # reject oversized sources before decoding
MAX_COLLAGE_PIXELS = 20_000_000     # bound the RGB output canvas allocation
LOGO_MAX_W_PCT = 0.15              # logo will never exceed 15 % of collage width
PADDING = 12                       # px margin for the logo
COLLAGE_BG = (255, 255, 255)       # white background
# ──────────────────────────────────────────────

def _resize_owned_frame(image: Image.Image, height: int) -> Image.Image:
    """Keep an aligned frame, or resize and release the old pixel buffer."""
    if image.height == height:
        return image
    width = max(1, image.width * height // image.height)
    try:
        return image.resize((width, height), Image.LANCZOS)
    finally:
        image.close()

def load_and_normalise(images: List[Path]) -> List[Image.Image]:
    """Open each image, down‑scaling so every frame has the same height."""
    opened: List[Image.Image] = []
    for p in images:
        with Image.open(p) as source:
            if source.width * source.height > MAX_IMAGE_PIXELS:
                raise ValueError(f"'{p}' exceeds the {MAX_IMAGE_PIXELS:,}-pixel limit.")
            with ImageOps.exif_transpose(source) as oriented:
                img = oriented.convert("RGB")
        opened.append(_resize_owned_frame(img, min(img.height, TARGET_HEIGHT)))
    # now force *exact* same height (min of all) so they line up perfectly
    min_h = min(i.height for i in opened)
    return [_resize_owned_frame(img, min_h) for img in opened]

def stitch_row(frames: List[Image.Image]) -> Image.Image:
    """Return a single‑row collage containing all frames."""
    total_w = sum(f.width for f in frames)
    h = frames[0].height
    if total_w * h > MAX_COLLAGE_PIXELS:
        raise ValueError(f"Collage exceeds the {MAX_COLLAGE_PIXELS:,}-pixel limit.")
    canvas = Image.new("RGB", (total_w, h), COLLAGE_BG)
    x = 0
    for f in frames:
        canvas.paste(f, (x, 0))
        x += f.width
    return canvas

def add_logo(base: Image.Image, logo_file: Path) -> Image.Image:
    """Stamp the logo at bottom‑left with padding."""
    if not logo_file.exists():
        return base
    # Inspect dimensions before converting (which decodes the whole file).
    with Image.open(logo_file) as source:
        if source.width * source.height > MAX_IMAGE_PIXELS:
            raise ValueError(f"'{logo_file}' exceeds the {MAX_IMAGE_PIXELS:,}-pixel limit.")
        with source.convert("RGBA") as logo:
            padding = min(PADDING, (base.width - 1) // 2, (base.height - 1) // 2)
            max_w = min(base.width - 2 * padding,
                        max(1, int(base.width * LOGO_MAX_W_PCT)))
            max_h = base.height - 2 * padding
            width, height = logo.size
            if width > max_w or height > max_h:
                if max_w * height <= max_h * width:
                    size = (max_w, max(1, height * max_w // width))
                else:
                    size = (max(1, width * max_h // height), max_h)
                with logo.resize(size, Image.LANCZOS) as scaled:
                    base.paste(scaled, (padding, base.height - scaled.height - padding), scaled)
            else:
                base.paste(logo, (padding, base.height - height - padding), logo)
    return base

def save(img: Image.Image, name: str):
    OUTPUT_DIR.mkdir(exist_ok=True)
    out = OUTPUT_DIR / f"{name}.jpg"
    target = Path(os.path.realpath(out))  # keep a symlinked collage a symlink
    if target.exists() and not os.access(target, os.W_OK):
        raise PermissionError(f"'{out}' is read-only.")
    # Stage beside the target: a partial JPEG never replaces a good one.
    staged = target.with_name(f".{target.stem}-{os.getpid()}.tmp")
    try:
        img.save(staged, format="JPEG", quality=92, subsampling=0, optimize=True)
        if target.exists():
            staged.chmod(stat.S_IMODE(target.stat().st_mode))
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    print(f"✅  wrote {out}")

def main():
    if not IMAGES_DIR.exists():
        sys.exit(f"❌  '{IMAGES_DIR}' folder not found.")
    photos = sorted([p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
    if len(photos) < 2:
        sys.exit("❌  Need at least two images in the images/ folder.")
    print(f"Found {len(photos)} source images.")

    frames = load_and_normalise(photos[:4])

    for n in (2, 3, 4):
        if n > len(frames):
            continue
        subset = frames[:n]                  # first n photos
        collage = stitch_row(subset)
        collage = add_logo(collage, LOGO_PATH)
        save(collage, f"collage_{n}")

if __name__ == "__main__":
    main()
