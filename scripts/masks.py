"""Masks for laying tiles in: polygons, round reaches, and foliage by its colour."""

import cv2
import numpy as np

TREE_HUE_RANGE = (22, 80)  # OpenCV hue, 0 to 179: olive through green; bare earth is below, green glass above
MIN_TREE_SATURATION = 35  # of 255; walls, glass and sky are greyer
MIN_TREE_BRIGHTNESS = 12  # below this a pixel has no reliable hue
GAP_CLOSING_PX = 21  # dark gaps between branches up to this width count as tree
SPECK_OPENING_PX = 15  # smaller patches, such as lit windows, are dropped


def ellipse(reach_px):
    """The kernel that grows or shrinks a mask by reach_px on every side."""
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * reach_px + 1,) * 2)


def polygon_mask(shape, polygons, left=0, top=0):
    """255 inside the polygons, given in pixels of a picture in which the mask starts at left, top."""
    mask = np.zeros(shape, np.uint8)
    for polygon in polygons:
        cv2.fillPoly(mask, [np.array(polygon, np.int32) - (left, top)], 255)
    return mask


def foliage_mask(image_bgr, max_brightness):
    """255 where a pixel has the colour of foliage, gaps in the crowns closed.

    max_brightness: the brightest foliage, of 255; lawn is brighter.
    """
    hue, saturation, brightness = cv2.split(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV))
    is_foliage = (
        (hue >= TREE_HUE_RANGE[0])
        & (hue <= TREE_HUE_RANGE[1])
        & (saturation >= MIN_TREE_SATURATION)
        & (brightness >= MIN_TREE_BRIGHTNESS)
        & (brightness <= max_brightness)
    )
    mask = np.where(is_foliage, 255, 0).astype(np.uint8)
    closing = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (GAP_CLOSING_PX, GAP_CLOSING_PX))
    opening = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (SPECK_OPENING_PX, SPECK_OPENING_PX))
    return cv2.morphologyEx(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, closing), cv2.MORPH_OPEN, opening)
