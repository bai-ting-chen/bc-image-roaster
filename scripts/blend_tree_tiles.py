"""Lay tree tiles, drawn by the AI at full pixel scale, into a whole-image pass.

The whole-image pass gives light, sky, buildings and ground. Each tile is a crop of the untouched
screenshot that the AI turned into a photograph on its own, so its trees are drawn at one pixel
per final pixel. What goes into the picture is each tile's trees by their outline, the openings
between their trunks and limbs, and what the tile shows where an old tree was larger:

1. each tile's colours are matched to the whole-image pass;
2. neighbouring belt tiles are cut along the path where they differ least (tile_seams.py), so a
   tree comes whole from one tile;
3. the trees are blended in frequency bands (band_blend.py): tone evens out over a wide zone,
   leaves and twigs change over within a few pixels, so no joint is blurred.

blend.json, file paths relative to it; references/google-earth-screenshot.md explains the choices:
  size_px             [width, height] of the finished picture: the screenshot's size, plus any
                      rows the whole-image pass got on top; the whole-image pass is resized to it
  base                the whole-image pass
  max_tree_brightness the brightest foliage, of 255; ground and walls are brighter (95 at dusk)
  trunk_gap_px        openings between trunks and limbs up to this width come from the tile too
  old_tree_reach_px   the whole-image pass's soft trees are covered this far beside the new ones
  belt_tiles          optional: [{"file", "left", "top", "outline"}], landscape tiles of one row
                      from left to right, each overlapping the one before; left and top place the
                      tile in the finished picture; outline is the tile's trees on a transparent
                      background from the segment model, the same size as the tile
  new_tree_reach_px   optional, streets: a new tree reaches only this far beyond the old one, and
                      thin pale things in front of the trees (lamp posts, signal arms) stay
  patches             optional: tiles laid over the belts afterwards, same fields, for a cluster
                      drawn again on its own; "drawn_scale": 2 marks a crop that was drawn at
                      twice the final size; it and its outline are reduced to fit
  single_trees        optional: same fields; one tree each, by its outline alone, laid in last
  leave_out           optional: polygons in shares of the picture where the whole-image pass
                      stays exactly as it is, whatever the tiles show there

An 8192 px wide picture with a row of four belt tiles needs about 4 GB of free memory; patches
and single trees are worked one at a time and add little.
"""

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from band_blend import BLEND_REACH_PX, band_blend
from image_files import read_alpha, read_image, write_jpeg
from tile_seams import owner_of_each_pixel
from tree_masks import foliage_mask, polygon_mask

MIN_POST_BRIGHTNESS = 120  # of 255
MAX_POST_SATURATION = 50  # of 255
MAX_POST_WIDTH_PX = 21
OUTLINE_GROWTH_PX = 2  # the segment outline is grown by this much, so no leaf tip is lost
SURROUNDINGS_RING_PX = 120
MIN_COLOUR_SAMPLES = 2000  # fewer pixels cannot tell a tile's colours from the picture's
MAX_OUTLINE_SHARE = 0.97  # an outline that covers more than this share of its tile is no outline


class Tile:
    """One AI-drawn crop with its tree outline, at its place in the finished picture."""

    def __init__(self, entry, folder, picture_size_px):
        if "outline" not in entry:
            raise SystemExit(f"{entry['file']}: no outline. Every tile needs one from the segment model.")
        self.name = entry["file"]
        self.image = read_image(folder / entry["file"])
        outline = read_alpha(folder / entry["outline"])
        if outline.shape != self.image.shape[:2]:
            raise SystemExit(f"{entry['outline']}: {outline.shape[1]} x {outline.shape[0]} px, its tile is "
                             f"{self.image.shape[1]} x {self.image.shape[0]} px.")
        if np.count_nonzero(outline > 127) > MAX_OUTLINE_SHARE * outline.size:
            raise SystemExit(f"{entry['outline']}: nearly all of it is opaque, so it is no outline of trees. "
                             "Run the segment model on the tile again.")
        drawn_scale = entry.get("drawn_scale", 1)
        drawn_height, drawn_width = self.image.shape[:2]
        fits = type(drawn_scale) is int and 1 <= drawn_scale <= 4 and drawn_width % drawn_scale == 0 and drawn_height % drawn_scale == 0
        if not fits:
            raise SystemExit(f"{self.name}: drawn_scale must be a whole number from 1 to 4 that divides "
                             f"{drawn_width} x {drawn_height} px, not {drawn_scale}.")
        if drawn_scale != 1:
            final_size = (drawn_width // drawn_scale, drawn_height // drawn_scale)
            self.image = cv2.resize(self.image, final_size, interpolation=cv2.INTER_AREA)
            outline = cv2.resize(outline, final_size, interpolation=cv2.INTER_AREA)
        self.left, self.top = entry["left"], entry["top"]
        self.height, self.width = self.image.shape[:2]
        inside = (0 <= self.left and 0 <= self.top and self.left + self.width <= picture_size_px[0]
                  and self.top + self.height <= picture_size_px[1])
        if not inside:
            raise SystemExit(f"{self.name}: at {self.left}, {self.top} it reaches outside the picture "
                             f"({picture_size_px[0]} x {picture_size_px[1]} px).")
        grown = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * OUTLINE_GROWTH_PX + 1,) * 2)
        self.trees = cv2.dilate(np.where(outline > 127, 255, 0).astype(np.uint8), grown)

    @property
    def rows(self):
        return slice(self.top, self.top + self.height)

    @property
    def columns(self):
        return slice(self.left, self.left + self.width)

    def has_trees(self):
        if not self.trees.any():
            print(f"{self.name}: its outline is empty; nothing laid in.")
        return bool(self.trees.any())


def match_colours(tile_bgr, picture_bgr, measured, match_spread):
    """Shift the tile's mean (and spread) per Lab channel to the picture's, over the measured
    pixels. With too few of them the tile keeps its own colours."""
    if np.count_nonzero(measured) < MIN_COLOUR_SAMPLES:
        return tile_bgr
    tile_lab = cv2.cvtColor(tile_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    picture_lab = cv2.cvtColor(picture_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    for channel in range(3):
        tile_values, picture_values = tile_lab[..., channel][measured], picture_lab[..., channel][measured]
        spread = picture_values.std() / max(tile_values.std(), 1e-3) if match_spread else 1.0
        tile_lab[..., channel] = (tile_lab[..., channel] - tile_values.mean()) * spread + picture_values.mean()
    return cv2.cvtColor(np.clip(tile_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def blend_where_replaced(below_bgr, above_bgr, replaced):
    """band_blend, worked out only around the replaced pixels to save memory."""
    rows, columns = np.nonzero(replaced.any(axis=1))[0], np.nonzero(replaced.any(axis=0))[0]
    if len(rows) == 0:
        return below_bgr
    top, bottom = max(0, rows[0] - BLEND_REACH_PX), min(replaced.shape[0], rows[-1] + BLEND_REACH_PX)
    left, right = max(0, columns[0] - BLEND_REACH_PX), min(replaced.shape[1], columns[-1] + BLEND_REACH_PX)
    region = (slice(top, bottom), slice(left, right))
    blended = below_bgr.copy()
    blended[region] = band_blend(below_bgr[region], above_bgr[region], replaced[region])
    return blended


def lay_in_belts(frame, tiles, settings):
    """Replace the tree belts of the frame by the tiles' trees."""
    top = min(tile.top for tile in tiles)
    bottom = max(tile.top + tile.height for tile in tiles)
    band = frame[top:bottom]
    max_tree_brightness = settings["max_tree_brightness"]
    mosaic, trees = band.copy(), np.zeros(band.shape[:2], np.uint8)
    for tile in tiles:
        tile.top -= top
        part = band[tile.rows, tile.columns]
        both_trees = (tile.trees > 0) & (foliage_mask(part, max_tree_brightness) > 0)
        tile.image = match_colours(tile.image, part, both_trees, match_spread=True)
    owner = owner_of_each_pixel(tiles, band.shape[:2])
    for index, tile in enumerate(tiles):
        owned = owner[tile.rows, tile.columns] == index
        mosaic[tile.rows, tile.columns][owned] = tile.image[owned]
        trees[tile.rows, tile.columns][owned] = tile.trees[owned]
    replaced = cv2.bitwise_and(replaced_zone(trees, band, settings), np.where(owner >= 0, 255, 0).astype(np.uint8))
    frame[top:bottom] = blend_where_replaced(band, mosaic, replaced)


def lay_in_patch(frame, tile, settings):
    """Replace one cluster's trees by a tile drawn for it alone."""
    part = frame[tile.rows, tile.columns]
    both_trees = (tile.trees > 0) & (foliage_mask(part, settings["max_tree_brightness"]) > 0)
    matched = match_colours(tile.image, part, both_trees, match_spread=True)
    frame[tile.rows, tile.columns] = blend_where_replaced(part, matched, replaced_zone(tile.trees, part, settings))


def replaced_zone(new_trees, picture_bgr, settings):
    """What new trees replace in the picture below them: themselves, the gaps between trunks and
    limbs, and the soft old trees that stick out beside them; in a street (new_tree_reach_px) only
    close to the old trees, and never a lamp post or signal arm in front."""
    old_trees = foliage_mask(picture_bgr, settings["max_tree_brightness"])
    gaps = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (settings["trunk_gap_px"],) * 2)
    closed = cv2.morphologyEx(new_trees, cv2.MORPH_CLOSE, gaps)
    reach = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * settings["old_tree_reach_px"] + 1,) * 2)
    old_trees_beside = cv2.bitwise_and(old_trees, cv2.dilate(closed, reach))
    zone = cv2.bitwise_or(closed, old_trees_beside)
    if "new_tree_reach_px" in settings:
        reach = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * settings["new_tree_reach_px"] + 1,) * 2)
        zone = cv2.bitwise_and(zone, cv2.dilate(old_trees, reach))
        zone = cv2.bitwise_and(zone, cv2.bitwise_not(thin_pale_things(picture_bgr)))
    return zone


def thin_pale_things(picture_bgr):
    """255 on lamp posts, signal arms and the like: pale, grey and no wider than a post."""
    _, saturation, brightness = cv2.split(cv2.cvtColor(picture_bgr, cv2.COLOR_BGR2HSV))
    pale = np.where((brightness >= MIN_POST_BRIGHTNESS) & (saturation <= MAX_POST_SATURATION), 255, 0).astype(np.uint8)
    wider_than_a_post = cv2.morphologyEx(pale, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (MAX_POST_WIDTH_PX,) * 2))
    thin = cv2.bitwise_and(pale, cv2.bitwise_not(wider_than_a_post))
    return cv2.dilate(thin, np.ones((3, 3), np.uint8))


def surroundings(mask):
    """The ring of ground around a single tree, where the tile and the whole-image pass show the same."""
    ring = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * SURROUNDINGS_RING_PX + 1,) * 2)
    return (cv2.dilate(mask, ring) > 0) & (mask == 0)


def lay_in_single_tree(frame, tile):
    part = frame[tile.rows, tile.columns]
    matched = match_colours(tile.image, part, surroundings(tile.trees), match_spread=False)
    frame[tile.rows, tile.columns] = blend_where_replaced(part, matched, tile.trees)


def blend(settings, folder):
    size_px = tuple(settings["size_px"])
    whole_pass = cv2.resize(read_image(folder / settings["base"]), size_px, interpolation=cv2.INTER_LANCZOS4)
    frame = whole_pass.copy()

    # A belt tile without trees stays in its row, so its neighbours still meet; it adds nothing.
    belt_tiles = [Tile(entry, folder, size_px) for entry in settings.get("belt_tiles", [])]
    if belt_tiles:
        lay_in_belts(frame, belt_tiles, settings)
    del belt_tiles
    for entry in settings.get("patches", []):
        tile = Tile(entry, folder, size_px)
        if tile.has_trees():
            lay_in_patch(frame, tile, settings)
    for entry in settings.get("single_trees", []):
        tile = Tile(entry, folder, size_px)
        if tile.has_trees():
            lay_in_single_tree(frame, tile)
    left_out = polygon_mask(size_px[1], size_px[0], settings.get("leave_out", [])) > 0
    frame[left_out] = whole_pass[left_out]
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("settings", type=Path, help="blend.json")
    parser.add_argument("result", type=Path, help="the blended picture, a .jpg")
    args = parser.parse_args()
    write_jpeg(args.result, blend(json.loads(args.settings.read_text(encoding="utf-8")), args.settings.parent))


if __name__ == "__main__":
    main()
