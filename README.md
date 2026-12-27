# image-stitching-program

A small Python image-composition utility.

Only the first four photos in filename order are decoded. Selected photos above
40 million pixels and collage canvases above 20 million pixels are rejected
before decoding or canvas allocation, respectively.

Camera EXIF orientation is applied before scaling and aligning photo heights.

Frame widths stay at least one pixel after both height adjustments. Frames
already at the common height are not resampled.

The optional `logo.png` is subject to the same source pixel limit as a
photo. It is fitted inside the collage without clipping, even for very tall
marks or small canvases.

Each JPEG is written to a temporary file beside its target, so the output
folder must be writable, and replaces the old one only after encoding succeeds. If a write fails, that collage's previous
file is left intact; the set of collages is not a single transaction.

## License

`compose.py` and the owner-authored documentation are licensed under GNU GPL
version 3 only (`GPL-3.0-only`). See `LICENSE` and `LICENSING.md`.

The images in `images/**` and `output/**`, plus `logo.jpg`, are excluded because
their provenance and redistribution rights have not been established. See
`THIRD_PARTY_NOTICES.md`.
 
