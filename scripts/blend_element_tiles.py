"""Lay elements (buildings, vehicles, yards, whole city blocks) from AI-drawn tiles into a picture.

Each tile is a crop of the untouched original that the AI turned into a photograph on its own.
The zone you draw around an element says what must come from the tile; the script then finds the
joint itself, outside that zone, where tile and picture differ least, so it runs along kerbs,
shade and plain ground instead of through an object. references/element-tiles.md explains the method. For
rows of overlapping tree tiles use blend_tree_tiles.py.

    python blend_element_tiles.py elements.json result.jpg

elements.json, file paths relative to it, all places in pixels of the finished picture:
  base      the picture the elements are laid into
  elements  laid in one after the other, the last on top:
    file, left, top  the tile and its place
    width            its width in the finished picture; the tile is scaled to it
    zone             polygon [[x, y], ...] that comes from the tile, also the old element's remains
    outline          optional, for a tree with a loose outline: the element on a transparent
                     background from the segment model; only it, and what is left of the old
                     tree, comes from the tile, inside the zone
    cut_out          optional, for a thing with openings (a lift, a lamp post): like outline, but the
                     thing is laid on as it is, see-through where its outline is
    reach_px         how far outside the zone the joint may run (default 60)
    match_colours    how far the tile's tone is shifted to the picture's in the ring around the
                     zone, 0 to 1 (default 1)
"""

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from band_blend import BLEND_REACH_PX, band_blend
from image_files import read_alpha, read_image, write_jpeg
from tree_masks import foliage_mask

DIFFERENCE_BLUR_PX = 3  # the joint reacts to shapes, not to grain
INSIDE, OUTSIDE = 1, 2
MAX_LEAF_BRIGHTNESS = 170  # of 255, the old tree's brightest leaves


def scaled_tile(path, width):
    tile = read_image(path)
    height = round(tile.shape[0] * width / tile.shape[1])
    method = cv2.INTER_AREA if width < tile.shape[1] else cv2.INTER_LANCZOS4
    return cv2.resize(tile, (width, height), interpolation=method)


def zone_mask(shape, zone, left, top):
    mask = np.zeros(shape, np.uint8)
    cv2.fillPoly(mask, [np.array(zone, np.int32) - (left, top)], 255)
    return mask


def tree_mask(outline_path, part_bgr, zone):
    """The new tree by its outline, together with the old tree it replaces."""
    outline = read_alpha(outline_path)
    outline = cv2.resize(outline, zone.shape[::-1], interpolation=cv2.INTER_AREA)
    new_tree = np.where(outline > 127, 255, 0).astype(np.uint8)
    return cv2.bitwise_and(zone, cv2.bitwise_or(new_tree, foliage_mask(part_bgr, MAX_LEAF_BRIGHTNESS)))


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
    tile_lab = cv2.cvtColor(tile_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    picture_lab = cv2.cvtColor(picture_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    tile_lab += strength * np.median(picture_lab[ring] - tile_lab[ring], axis=0)
    return cv2.cvtColor(np.clip(tile_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def lay_on_cut_out(part, tile, zone, outline_path):
    """The thing alone, with the tile's tone shifted to the picture's around it."""
    alpha = cv2.resize(read_alpha(outline_path), zone.shape[::-1], interpolation=cv2.INTER_AREA)
    tile = match_tone(tile, part, (zone > 0) & (alpha == 0))
    alpha = (alpha * (zone > 0))[..., None] / 255
    return (part * (1 - alpha) + tile * alpha).astype(np.uint8)


def lay_in(picture, element, folder):
    tile = scaled_tile(folder / element["file"], element["width"])
    left, top = element["left"], element["top"]
    rows, columns = slice(top, top + tile.shape[0]), slice(left, left + tile.shape[1])
    part = picture[rows, columns].copy()
    tile = tile[: part.shape[0], : part.shape[1]]
    zone = zone_mask(part.shape[:2], element["zone"], left, top)
    if "cut_out" in element:
        picture[rows, columns] = lay_on_cut_out(part, tile, zone, folder / element["cut_out"])
        return
    if "outline" in element:
        zone = tree_mask(folder / element["outline"], part, zone)
    reach_px = element.get("reach_px", 60)
    reach = cv2.dilate(zone, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * reach_px + 1,) * 2))
    tile = match_tone(tile, part, (reach > 0) & (zone == 0), element.get("match_colours", 1.0))
    taken = joint_of_least_difference(tile, part, zone, reach)
    border = cv2.BORDER_REFLECT
    padding = (BLEND_REACH_PX,) * 4
    blended = band_blend(*(cv2.copyMakeBorder(image, *padding, border) for image in (part, tile, taken)))
    blended = blended[BLEND_REACH_PX:-BLEND_REACH_PX, BLEND_REACH_PX:-BLEND_REACH_PX]
    # The broad bands spread past the joint; at the tile's own edge the picture must be untouched.
    near = cv2.dilate(taken, np.ones((2 * reach_px + 1,) * 2, np.uint8))
    near = cv2.GaussianBlur(near, (0, 0), reach_px / 3)[..., None] / 255
    picture[rows, columns] = (part * (1 - near) + blended * near).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("settings", type=Path, help="elements.json")
    parser.add_argument("result", type=Path, help="the finished picture, a .jpg")
    args = parser.parse_args()
    settings, folder = json.loads(args.settings.read_text(encoding="utf-8")), args.settings.parent
    picture = read_image(folder / settings["base"])
    for element in settings["elements"]:
        lay_in(picture, element, folder)
    write_jpeg(args.result, picture)


if __name__ == "__main__":
    main()
