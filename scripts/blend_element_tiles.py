"""Lay elements (buildings, vehicles, yards, whole city blocks) from AI-drawn tiles into a picture.

Each tile is a crop of the untouched original that the AI turned into a photograph on its own.
The zone you draw around an element says what must come from the tile; the script then finds the
joint itself, outside that zone, where tile and picture differ least, so it runs along kerbs,
shade and plain ground instead of through an object. references/tile-and-mask.md explains the method. For
rows of overlapping tree tiles use blend_tree_tiles.py.

    python blend_element_tiles.py elements.json result.png

A .png result keeps the pixels it does not change exactly; a .jpg changes them all a little. Pictures are read
as 8 bits a channel, without transparency or colour profile.

elements.json, file paths relative to it, all places in pixels of the finished picture:
  base      the picture the elements are laid into
  may_change  optional: polygons outside which every pixel stays the base's, as does what is in_front;
            the result must then be a .png
  elements  laid in one after the other, the last on top:
    file, left, top  the tile and its place
    width            its width in the finished picture; the tile is scaled to it
    zone             polygon [[x, y], ...] that comes from the tile, also the old element's remains
    outline          optional: the element on a transparent background from the segment model. Only the
                     element is laid on, leaf by leaf and rail by rail, without the tile's ground; the
                     picture's own ground shows around it and through its openings
    in_front         optional: polygons of things that stand before the element and must stay as they are
    reach_px         how far outside the zone the joint may run (default 60)
    match_colours    how far the tile's tone is shifted to the picture's in the ring around the
                     zone, 0 to 1 (default 1)
"""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from pymatting import estimate_foreground_ml
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from band_blend import BLEND_REACH_PX, band_blend
from image_files import read_alpha, read_image, write_image
from masks import ellipse, polygon_mask

DIFFERENCE_BLUR_PX = 3  # the joint reacts to shapes, not to grain
INSIDE, OUTSIDE = 1, 2
TONE_RING_PX = 12  # the tile's tone is compared with the picture's this close around the outline
BORDER_FADE_PX = 48  # towards its own border a tile fades out over this width, and no joint runs in the outer half
JOINT_FEATHER_PX = 1.5  # where the joint of an outlined element crosses another one, crown to crown


def scaled_tile(path, width):
    tile = read_image(path)
    height = round(tile.shape[0] * width / tile.shape[1])
    method = cv2.INTER_AREA if width < tile.shape[1] else cv2.INTER_LANCZOS4
    return cv2.resize(tile, (width, height), interpolation=method)


def distance_to_tile_border(shape, left, top, picture_shape):
    """Per pixel; a border that lies on the picture's own edge does not count."""
    inside = np.ones(shape, np.uint8)
    inside = cv2.copyMakeBorder(inside, int(top > 0), int(top + shape[0] < picture_shape[0]),
                                int(left > 0), int(left + shape[1] < picture_shape[1]), cv2.BORDER_CONSTANT, value=0)
    if inside.all():
        return np.full(shape, np.inf, np.float32)
    distance = cv2.distanceTransform(inside, cv2.DIST_C, 3)
    return distance[int(top > 0):][: shape[0], int(left > 0):][:, : shape[1]]


def joint_of_least_difference(tile_bgr, picture_bgr, zone, reach):
    """255 where the tile is taken: the zone, grown up to the line along which both agree best."""
    difference = np.abs(tile_bgr.astype(np.float32) - picture_bgr.astype(np.float32)).sum(axis=2)
    difference = np.clip(cv2.GaussianBlur(difference, (0, 0), DIFFERENCE_BLUR_PX), 0, 255)
    markers = np.zeros(zone.shape, np.int16)
    markers[zone > 0] = INSIDE
    markers[reach == 0] = OUTSIDE
    # Two floods, from inside and outside, rise over the turned-over difference and meet on its ridges.
    owner = ndimage.watershed_ift((255 - difference).astype(np.uint8), markers)
    return np.where(owner == INSIDE, 255, 0).astype(np.uint8)


def match_tone(tile_bgr, picture_bgr, ring, strength=1.0):
    if not ring.any():
        return tile_bgr
    tile_lab = cv2.cvtColor(tile_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    picture_lab = cv2.cvtColor(picture_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    tile_lab += strength * np.median(picture_lab[ring] - tile_lab[ring], axis=0)
    return cv2.cvtColor(np.clip(tile_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def lay_on_outline(part, tile, alpha, match_strength):
    """The outlined element on the picture: see-through where its outline is, freed of the tile's ground."""
    ring = (cv2.dilate(alpha, ellipse(TONE_RING_PX)) > 0) & (alpha == 0)
    tile = match_tone(tile, part, ring, match_strength)
    alpha = alpha.astype(np.float64) / 255
    # An edge pixel of the tile is leaf and ground mixed; this solves for the leaf's own colour.
    element = estimate_foreground_ml(tile / 255, alpha) * 255
    return np.clip(part * (1 - alpha[..., None]) + element * alpha[..., None], 0, 255).astype(np.uint8)


def blend_in_bands(part, tile, taken, reach_px, from_border):
    """Tile and picture joined band by band, for a tile that brings its own ground."""
    padding = (BLEND_REACH_PX,) * 4
    blended = band_blend(*(cv2.copyMakeBorder(image, *padding, cv2.BORDER_REFLECT) for image in (part, tile, taken)))
    blended = blended[BLEND_REACH_PX:-BLEND_REACH_PX, BLEND_REACH_PX:-BLEND_REACH_PX]
    # The broad bands spread past the joint; at the tile's own edge the picture must be untouched.
    near = cv2.dilate(taken, np.ones((2 * reach_px + 1,) * 2, np.uint8))
    near = cv2.GaussianBlur(near, (0, 0), reach_px / 3) / 255 * np.clip(from_border / BORDER_FADE_PX, 0, 1)
    near = near[..., None]
    return (part * (1 - near) + blended * near).astype(np.uint8)


@dataclass
class Layer:
    """One element laid on the picture, at its place, with what it was joined from; review_joints.py measures these."""
    rows: slice
    columns: slice
    below: np.ndarray  # the picture before
    tile: np.ndarray  # the tile in the picture's tone; for an outlined element already laid on the picture
    taken: np.ndarray  # 255 where the tile is taken
    visible: np.ndarray  # True where the element itself is seen
    result: np.ndarray
    kept: np.ndarray | None  # True where the picture had to stay exactly as it was; None without may_change


def lay_in(picture, element, folder, may_change=None):
    tile = scaled_tile(folder / element["file"], element["width"])
    tile_size = tile.shape[1::-1]
    left, top = max(0, element["left"]), max(0, element["top"])
    in_picture = (slice(top - element["top"], None), slice(left - element["left"], None))
    tile = tile[in_picture]
    rows, columns = slice(top, top + tile.shape[0]), slice(left, left + tile.shape[1])
    part = picture[rows, columns].copy()
    tile = tile[: part.shape[0], : part.shape[1]]
    zone = polygon_mask(part.shape[:2], [element["zone"]], left, top)
    reach_px = element.get("reach_px", 60)
    reach = cv2.dilate(zone, ellipse(reach_px))
    stays = polygon_mask(part.shape[:2], element.get("in_front", []), left, top) > 0
    zone[stays] = reach[stays] = 0
    from_border = distance_to_tile_border(part.shape[:2], left, top, picture.shape[:2])
    zone[from_border < BORDER_FADE_PX / 2] = reach[from_border < BORDER_FADE_PX / 2] = 0
    tone_ring = (reach > 0) & (zone == 0)
    if may_change is not None:  # the tone is still read around the zone; only the joint and the pixels are held back
        stays |= polygon_mask(part.shape[:2], may_change, left, top) == 0
        zone[stays] = reach[stays] = 0
    match_strength = element.get("match_colours", 1.0)
    if "outline" in element:
        alpha = cv2.resize(read_alpha(folder / element["outline"]), tile_size, interpolation=cv2.INTER_AREA)
        alpha = alpha[in_picture][: part.shape[0], : part.shape[1]]
        # Beside the element this now equals the picture, so the joint shows only where it crosses a neighbour.
        tile = lay_on_outline(part, tile, alpha, match_strength)
        taken = joint_of_least_difference(tile, part, zone, reach)
        share = cv2.GaussianBlur(taken, (0, 0), JOINT_FEATHER_PX)[..., None] / 255
        result = (part * (1 - share) + tile * share).astype(np.uint8)
        visible = (taken > 0) & (alpha > 127)
    else:
        tile = match_tone(tile, part, tone_ring, match_strength)
        taken = joint_of_least_difference(tile, part, zone, reach)
        result = blend_in_bands(part, tile, taken, reach_px, from_border)
        visible = taken > 0
    if may_change is not None:
        result[stays] = part[stays]  # a feather or a broad band can spread past the joint
    picture[rows, columns] = result
    return Layer(rows, columns, part, tile, taken, visible, result, stays if may_change is not None else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("settings", type=Path, help="elements.json")
    parser.add_argument("result", type=Path, help="the finished picture, .png (lossless) or .jpg")
    args = parser.parse_args()
    settings, folder = json.loads(args.settings.read_text(encoding="utf-8")), args.settings.parent
    may_change = settings.get("may_change")
    if may_change is not None and args.result.suffix.lower() != ".png":
        parser.error("with may_change the result must be a .png: a .jpg changes nearly every pixel a little")
    picture = read_image(folder / settings["base"])
    for element in settings["elements"]:
        lay_in(picture, element, folder, may_change)
    write_image(args.result, picture)


if __name__ == "__main__":
    main()
