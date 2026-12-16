"""Read and write images at any path. OpenCV's own imread fails on paths with non-ASCII letters."""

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


def write_jpeg(image_path, image_bgr):
    encoded = cv2.imencode(".jpg", image_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])[1]
    encoded.tofile(str(image_path))
