"""Blend two pictures of the same size in frequency bands (Burt and Adelson, 1983).

Broad tone and colour change over a wide zone around the mask's edge, fine detail within a few
pixels. A plain feather does both over one width: either the tone steps or the detail blurs.
"""

import cv2
import numpy as np

BAND_COUNT = 6  # the broadest band mixes over about 2 ** BAND_COUNT pixels
BLEND_REACH_PX = 4 * 2**BAND_COUNT  # beyond this distance from the mask nothing changes visibly


def detail_bands(picture):
    """The picture split into bands from fine to broad; the last entry is what remains."""
    bands, current = [], picture
    for _ in range(BAND_COUNT):
        smaller = cv2.pyrDown(current)
        bands.append(current - cv2.pyrUp(smaller, dstsize=current.shape[1::-1]))
        current = smaller
    return bands + [current]


def mask_levels(mask):
    levels = [mask]
    for _ in range(BAND_COUNT):
        levels.append(cv2.pyrDown(levels[-1]))
    return levels


def band_blend(below_bgr, above_bgr, mask):
    """above where mask is 255, below where it is 0, joined band by band."""
    weights = mask_levels(mask.astype(np.float32) / 255)
    below, above = detail_bands(below_bgr.astype(np.float32)), detail_bands(above_bgr.astype(np.float32))
    mixed = [b * (1 - w[..., None]) + a * w[..., None] for b, a, w in zip(below, above, weights)]
    picture = mixed[-1]
    for band in reversed(mixed[:-1]):
        picture = cv2.pyrUp(picture, dstsize=band.shape[1::-1]) + band
    return np.clip(picture, 0, 255).astype(np.uint8)
