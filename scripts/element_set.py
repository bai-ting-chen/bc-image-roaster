"""Shared by the element-set scripts: the settings file, zones taken from rendered masks, blur over part of a picture.

An element set (element-set.json) lists the parts of one picture that are drawn anew, each with its own
crop, prompt and zone. references/ways/picture-by-elements.md explains the method; the fields are at the top
of prepare_element_crops.py (cutting) and lay_in_mask_elements.py (laying in). Every box is
[left, top, width, height] in pixels of the picture.
"""

import json
from pathlib import Path

import cv2
import numpy as np

from image_files import read_mask
from masks import ellipse

IS_CLASS_ABOVE = 0.5  # share of a pixel from which it counts as the mask's class


def read_element_set(settings_path):
    """The settings and the folder their file paths are relative to."""
    settings_path = Path(settings_path)
    return json.loads(settings_path.read_text(encoding="utf-8")), settings_path.parent


def boxes_area(shape, boxes):
    """True inside any of the boxes, each of which has to lie inside the picture."""
    area = np.zeros(shape, bool)
    for box in boxes:
        left, top, width, height = box
        if min(left, top) < 0 or min(width, height) < 1 or left + width > shape[1] or top + height > shape[0]:
            raise SystemExit(f"The box {box} does not lie inside the picture of {shape[1]} x {shape[0]} px.")
        area[top:top + height, left:left + width] = True
    return area


def grown(area, reach_px):
    """The area widened by reach_px on every side, a part of a pixel counted as a whole one."""
    if reach_px <= 0:
        return area
    return cv2.dilate(area.astype(np.uint8), ellipse(int(np.ceil(reach_px)))) > 0


def class_area(mask_folder, mask_names, shape):
    """True where any of the named masks says its class is there."""
    area = np.zeros(shape, bool)
    for name in mask_names:
        mask = read_mask(mask_folder / name)
        if mask.shape != shape:
            raise SystemExit(f"{name}: {mask.shape[1]} x {mask.shape[0]} px, the picture is {shape[1]} x {shape[0]} px.")
        area |= mask > IS_CLASS_ABOVE
    return area


def contact_band(area, reach_px):
    """The band reach_px each side of the line where the area meets what is not in it."""
    return grown(area, reach_px) & grown(~area, reach_px)


def within_boxes(area, limits):
    """The area cut to `boxes` and without `not_boxes`, where the limits name them."""
    if "boxes" in limits:
        area = area & boxes_area(area.shape, limits["boxes"])
    return area & ~boxes_area(area.shape, limits.get("not_boxes", []))


def element_zone(mask_folder, zone, shape):
    """True where an element owns the picture: its classes, shaped as its zone settings say."""
    area = class_area(mask_folder, zone["masks"], shape)
    if "contact_band_px" in zone:
        area = contact_band(area, zone["contact_band_px"])
    area = grown(within_boxes(area, zone), zone.get("grow_px", 0))
    if "close_px" in zone:  # thin things and the gaps between them come along as one zone
        area = cv2.morphologyEx(area.astype(np.uint8), cv2.MORPH_CLOSE, ellipse(zone["close_px"])) > 0
    return within_boxes(area, zone)


def kept_area(mask_folder, keep, shape):
    """True where no element may change the picture."""
    return class_area(mask_folder, keep.get("masks", []), shape) | boxes_area(shape, keep.get("boxes", []))


def blurred_over(image, counts, sigma_px):
    """The image blurred over the pixels that count (0 to 1) only, so that the others do not colour it."""
    total = cv2.GaussianBlur(counts, (0, 0), sigma_px)
    return cv2.GaussianBlur(image * counts[..., None], (0, 0), sigma_px) / np.maximum(total, 1e-4)[..., None]
