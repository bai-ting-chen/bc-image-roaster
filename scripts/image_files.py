"""Read and write images at any path. OpenCV's own imread fails on paths with non-ASCII letters."""

from pathlib import Path

import cv2
import numpy as np


def read_image(image_path):
    image = cv2.imdecode(np.fromfile(str(image_path), np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise SystemExit(f"{image_path}: cannot be read as a picture.")
    return image


def read_alpha(image_path):
    """The transparency channel of a cut-out: 255 where the subject is."""
    cut_out = cv2.imdecode(np.fromfile(str(image_path), np.uint8), cv2.IMREAD_UNCHANGED)
    if cut_out is None or cut_out.ndim != 3 or cut_out.shape[2] != 4:
        raise SystemExit(f"{image_path}: not a picture with a transparent background.")
    return cut_out[..., 3]


def read_mask(image_path):
    """A grey mask of 8 or 16 bits as shares from 0 (black) to 1 (white)."""
    mask = cv2.imdecode(np.fromfile(str(image_path), np.uint8), cv2.IMREAD_UNCHANGED)
    if mask is None:
        raise SystemExit(f"{image_path}: cannot be read as a mask.")
    if mask.ndim == 3:
        mask = mask[..., 0]
    return mask.astype(np.float32) / np.iinfo(mask.dtype).max


def write_image(image_path, image_bgr):
    """.png keeps every pixel; .jpg is smaller and changes them all a little."""
    suffix = Path(image_path).suffix.lower()
    if suffix not in (".png", ".jpg"):
        raise SystemExit(f"{image_path}: give the result as .png or .jpg.")
    options = [cv2.IMWRITE_JPEG_QUALITY, 95] if suffix == ".jpg" else []
    cv2.imencode(suffix, image_bgr, options)[1].tofile(str(image_path))
