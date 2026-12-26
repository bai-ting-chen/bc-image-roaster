"""Lay AI-drawn tiles into a picture element by element, each inside a zone taken from rendered masks.

For a picture that comes with masks of its classes and objects, as a render does. Every element is one
drawing with its own zone. They are laid in the order of the file, and a later element owns its whole
zone: nothing of an earlier drawing shows inside it, and its soft edge lies outside. Tone is taken from
the original, grain is set to one strength per group. references/ways/picture-by-elements.md explains the method. For
polygons drawn by hand, with a joint the script finds, use blend_element_tiles.py.

    python lay_in_mask_elements.py element-set.json result.png changed.png

changed.png is not black wherever the result may differ from the base. The script stops, and writes
nothing, if a pixel differs where changed.png is black or in what `keep` names, or if the result would
replace the original or the base. Pictures are read as 8 bits a
channel, without transparency or colour profile.

element-set.json, file paths relative to it, every box [left, top, width, height] in pixels:
  original     the untouched picture the crops were cut from; it sets every tile's broad tone
  base         optional: the picture the elements are laid into, when it already holds earlier
               layers of this same original (default: the original)
  mask_folder  folder of the masks named below: grey pictures of the original's size, white = the class
  keep         optional {"masks": [...], "boxes": [...]}: what no element may change
  sky          optional {"brighter_than": 225, "boxes": [...]}: where plain sky is looked for; needed for
               own_outline_px and for the finish steps that name the sky
  elements     in the order they are laid in:
    name
    tiles      [{"box": ..., "drawn": the tile as the model returned it}, ...]; where two tiles of one
               element overlap in part, they are joined along the line on which they differ least
    zone       "masks": [...] the classes the element is made of, then, in this order:
               "contact_band_px" only the band each side of the line where they meet something else,
               "boxes" / "not_boxes" where in the picture, "grow_px" wider by this much,
               "close_px" gaps up to this width come along (twigs and the sky between them)
    feather_px     width of the soft edge outside the zone (default 3; 0 for a hard edge)
    draw_in_px     optional: the zone is drawn in by this much first, for a wide feather
    tone_inside    true when the element's broad tone is to stay the original's (ground, a roof);
                   left out, the tone is measured only around the zone (a redrawn tree may be darker)
    tone_blur_px, most_tone_levels   how slowly the tone correction varies, and the most a tile's
                   tone is moved in all (50 px, 25 grey levels)
    grain_group    optional name: all tiles of all elements of one group are brought to one strength of
                   fine grain, each changed by 0.6 to 1.6 times at most; the script says where that falls short
    own_outline_px optional: this near to plain sky the element is cut out by its own drawing, not
                   by the mask, which is the outline of what stood there before. No zone of any
                   element counts as sky
    finish     optional: "saturation" 0 to 1, "sharpen" amount, "match_darks" true (the darks lifted
               towards the sky until they match the base's, as haze does), "contrast_towards_sky" 0 to 1,
               "soften_px"; applied in this order
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from blend_element_tiles import joint_of_least_difference
from element_set import blurred_over, boxes_area, element_zone, grown, kept_area, read_element_set
from image_files import read_image, write_image
from masks import ellipse

TILE_BORDER_PX = 4  # a tile's own border is not used, except where it is the picture's edge
MOST_ASPECT_ERROR = 0.02  # a drawn tile whose shape differs more from its box was cut wrongly
SAME_THING_WITHIN = 12  # grey levels: tile and original show the same thing there
TILE_JOINT_FEATHER_PX = 3
JOINT_MARGIN_PX = 8  # the joint between two tiles is looked for in their overlap and this much around it
FINE_GRAIN_BELOW_PX = 2
GRAIN_WINDOW_PX = 8
LEAST_GRAIN_AREA_PX = 5000  # a smaller part of a zone has too little plain surface to measure
GRAIN_CHANGE_LIMITS = (0.6, 1.6)
GRAIN_MISS_SHARE = 0.1  # a tile further than this from the group's grain after the change is reported,
GRAIN_MISS_LEVELS = 0.05  # if that is also more than this many grey levels: no eye sees less
SKY_EVEN_WITHIN = 4  # grey levels between a pixel and its surroundings
SKY_EVEN_OVER_PX = 2  # blur against which a pixel is compared
SKY_SHRUNK_PX = 2
SKY_EDGE_PX = 7  # plain sky ends about this far before an object: twice the blur, the shrinking, one pixel of edge
SKY_CARRIED_PX = 30  # how far the sky's tone is carried across what stands before it
MATTE_FROM, MATTE_TO = 6, 16  # grey levels off the sky: nothing of the tile below, all of it above
DARKEST_SHARE = 2  # per cent of a zone that count as its darks


def tile_layer(original, tile, folder, name):
    """The drawn tile at its place in a copy of the original, and where it is valid."""
    left, top, width, height = tile["box"]
    drawn = read_image(folder / tile["drawn"])
    if min(left, top) < 0 or left + width > original.shape[1] or top + height > original.shape[0]:
        raise SystemExit(f'{name}: the box {tile["box"]} reaches outside the picture.')
    if abs(drawn.shape[1] / drawn.shape[0] / (width / height) - 1) > MOST_ASPECT_ERROR:
        raise SystemExit(f'{name}: {tile["drawn"]} is {drawn.shape[1]} x {drawn.shape[0]} px, another shape than its '
                         f"box of {width} x {height} px. Laid in, it would be stretched.")
    method = cv2.INTER_AREA if width < drawn.shape[1] else cv2.INTER_LANCZOS4
    layer = original.copy()
    layer[top:top + height, left:left + width] = cv2.resize(drawn, (width, height), interpolation=method)
    valid = np.zeros(original.shape[:2], bool)
    valid[top + TILE_BORDER_PX * (top > 0):top + height - TILE_BORDER_PX * (top + height < original.shape[0]),
          left + TILE_BORDER_PX * (left > 0):left + width - TILE_BORDER_PX * (left + width < original.shape[1])] = True
    return layer, valid


def in_original_tone(layer, valid, original, measured, element):
    """The tile shifted to the original's broad tone, measured where both show the same thing."""
    area = valid & measured
    if not area.any():
        print(f'  {element["name"]}: no surroundings in the tile to measure its tone by; left as drawn')
        return layer
    blur_px, most = element.get("tone_blur_px", 50), element.get("most_tone_levels", 25)
    offset = np.median((original - layer)[area], axis=0)
    if np.abs(offset).max() > most:
        print(f'  {element["name"]}: a tile is {np.abs(offset).max():.0f} grey levels off the original; moved by {most} only')
    offset = np.clip(offset, -most, most)
    shifted = layer.copy()
    shifted[valid] += offset
    same = (area & (np.abs(original - shifted).max(axis=2) < SAME_THING_WITHIN)).astype(np.float32)
    slow_difference = blurred_over(original - shifted, same, blur_px) * np.clip(cv2.GaussianBlur(same, (0, 0), blur_px)[..., None] * 3, 0, 1)
    return layer + np.where(valid[..., None], np.clip(offset + slow_difference, -most, most), 0)


def joined(layer, valid, next_layer, next_valid, name):
    """Two tiles of one element as one layer, cut along the line on which they differ least."""
    both = valid & next_valid
    only_next, only_earlier = next_valid & ~valid, valid & ~next_valid
    if not both.any():
        return np.where(next_valid[..., None], next_layer, layer), valid | next_valid
    if not (only_next.any() and only_earlier.any()):
        raise SystemExit(f"{name}: one of its tiles lies wholly on the others. Leave one out, or make it an element of its own.")
    rows, columns = np.nonzero(both)
    window = (slice(max(rows.min() - JOINT_MARGIN_PX, 0), rows.max() + 1 + JOINT_MARGIN_PX),
              slice(max(columns.min() - JOINT_MARGIN_PX, 0), columns.max() + 1 + JOINT_MARGIN_PX))
    as_bytes = [np.clip(image[window], 0, 255).astype(np.uint8) for image in (next_layer, layer)]
    takes_next = joint_of_least_difference(*as_bytes, only_next[window].astype(np.uint8), (~only_earlier[window]).astype(np.uint8))
    share = np.zeros(valid.shape, np.float32)
    share[window] = cv2.GaussianBlur(takes_next, (0, 0), TILE_JOINT_FEATHER_PX) / 255
    share = np.where(both, share, only_next.astype(np.float32))[..., None]
    return layer * (1 - share) + next_layer * share, valid | next_valid


def fine_part(image):
    return image - cv2.GaussianBlur(image, (0, 0), FINE_GRAIN_BELOW_PX)


def grain_strength(image, where):
    """The typical strength of the fine grain: the median of its local strength, so that edges do not count."""
    if where.sum() < LEAST_GRAIN_AREA_PX:
        return None
    local = np.sqrt(cv2.GaussianBlur(fine_part(image.mean(axis=2)) ** 2, (0, 0), GRAIN_WINDOW_PX))
    return float(np.median(local[where]))


def toned_tiles(original, element, folder, zone, kept):
    """Each tile of the element in the original's tone: its layer, where it is valid, and its grain if it is in a group."""
    measured = ~kept if element.get("tone_inside") else ~kept & ~grown(zone, element.get("feather_px", 3))
    boxes = [tile["box"] for tile in element["tiles"]]
    for inner in boxes:
        for outer in boxes:
            if inner is not outer and outer[0] <= inner[0] and outer[1] <= inner[1] and \
                    inner[0] + inner[2] <= outer[0] + outer[2] and inner[1] + inner[3] <= outer[1] + outer[3]:
                raise SystemExit(f'{element["name"]}: the tile at {inner} lies wholly on the one at {outer}. '
                                 "Leave one out, or make it an element of its own.")
    tiles = []
    for tile in element["tiles"]:
        layer, valid = tile_layer(original, tile, folder, element["name"])
        layer = in_original_tone(layer, valid, original, measured, element)
        grain = grain_strength(layer, zone & valid) if "grain_group" in element else None
        tiles.append((layer, valid, grain, zone & valid, tile["box"]))
    return tiles


def element_layer(tiles, grain_wanted, name):
    """One layer from the element's tiles, each brought to the group's grain first, and where it is valid."""
    layer = valid = None
    for tile_image, tile_valid, grain, measured, box in tiles:
        if grain is not None:
            change = np.clip(grain_wanted / max(grain, 1e-6), *GRAIN_CHANGE_LIMITS)
            tile_image = tile_image + fine_part(tile_image) * (change - 1)
            reached = grain_strength(tile_image, measured)
            if abs(reached - grain_wanted) > max(GRAIN_MISS_SHARE * grain_wanted, GRAIN_MISS_LEVELS):
                print(f"  {name}, tile at {box}: grain {grain:.2f} brought to {reached:.2f}, not to {grain_wanted:.2f}: draw it again")
        layer, valid = (tile_image, tile_valid) if layer is None else joined(layer, valid, tile_image, tile_valid, name)
    return layer, valid


def plain_sky(base, sky_settings, not_sky):
    """True on even, bright pixels inside the boxes where sky is looked for, and in no element's zone."""
    even = np.abs(base - cv2.GaussianBlur(base, (0, 0), SKY_EVEN_OVER_PX)).max(axis=2) < SKY_EVEN_WITHIN
    sky = even & (base.mean(axis=2) > sky_settings["brighter_than"]) & ~not_sky
    if "boxes" in sky_settings:
        sky &= boxes_area(sky.shape, sky_settings["boxes"])
    return cv2.erode(sky.astype(np.uint8), ellipse(SKY_SHRUNK_PX)) > 0


def finished(layer, finish, base, zone, sky_colour):
    """The layer brought into the picture's air and sharpness, as the element's finish says."""
    if (finish.get("match_darks") or "contrast_towards_sky" in finish) and sky_colour is None:
        raise SystemExit('"match_darks" and "contrast_towards_sky" need "sky" in the settings.')
    if "saturation" in finish:
        grey = layer.mean(axis=2, keepdims=True)
        layer = grey + (layer - grey) * finish["saturation"]
    if "sharpen" in finish:
        layer = layer + (layer - cv2.GaussianBlur(layer, (0, 0), 1.0)) * finish["sharpen"]
    if finish.get("match_darks") and zone.any():
        darks = [np.percentile(image[zone].mean(axis=1), DARKEST_SHARE) for image in (base, layer)]
        layer = sky_colour - (sky_colour - layer) * (sky_colour.mean() - darks[0]) / max(sky_colour.mean() - darks[1], 1.0)
    if "contrast_towards_sky" in finish:
        layer = sky_colour - (sky_colour - layer) * finish["contrast_towards_sky"]
    if finish.get("soften_px"):
        layer = cv2.GaussianBlur(layer, (0, 0), finish["soften_px"])
    return layer


def owned_share(zone, element):
    """How much of each pixel the element takes: all of its zone, fading out over feather_px outside it."""
    if "draw_in_px" in element:
        zone = cv2.erode(zone.astype(np.uint8), ellipse(element["draw_in_px"])) > 0
    feather_px = element.get("feather_px", 3)
    if feather_px <= 0:
        return zone.astype(np.float32)
    # The blurred zone is one half at the zone's edge: doubled, it is whole inside and fades outside.
    return np.clip(2 * cv2.GaussianBlur(zone.astype(np.float32), (0, 0), feather_px), zone, 1)


def with_own_outline(layer, share, base, zone, sky, sky_behind, depth_px):
    """Near plain sky, the element cut out by its own drawing, with the base's sky behind it.

    A mask is the outline of what stood there before. The new drawing does not sit on the same pixels:
    laid in by the mask alone its rim is faded, and the tile's own sky tone shows as a glow. Here the
    share of each pixel is how far the tile differs from the sky. Returns the layer and its share.
    """
    sky_or_element = grown(sky, SKY_EDGE_PX) | zone  # the edge between them is neither: it counts too
    rim = grown(zone, depth_px) & grown(sky, depth_px) & sky_or_element
    rim = (cv2.GaussianBlur(rim.astype(np.float32), (0, 0), 3) * sky_or_element)[..., None]
    matte = np.clip((np.abs(layer - sky_behind).max(axis=2) - MATTE_FROM) / (MATTE_TO - MATTE_FROM), 0, 1)
    matte = cv2.GaussianBlur(matte * matte * (3 - 2 * matte), (0, 0), 0.7)[..., None]  # about one pixel of antialiasing
    behind = np.where(sky[..., None], base, sky_behind)
    own = behind * (1 - matte) + layer * matte
    return layer * (1 - rim) + own * rim, share * (1 - rim[..., 0]) + rim[..., 0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("settings", type=Path, help="element-set.json")
    parser.add_argument("result", type=Path, help="the finished picture, .png")
    parser.add_argument("changed", type=Path, help="mask of what was changed, .png")
    args = parser.parse_args()
    if args.result.suffix.lower() != ".png":
        parser.error("the result must be a .png: a .jpg changes nearly every pixel a little")
    settings, folder = read_element_set(args.settings)
    sources = [(folder / settings[key]).resolve() for key in ("original", *(["base"] if "base" in settings else []))]
    if {args.result.resolve(), args.changed.resolve()} & set(sources) or args.result.resolve() == args.changed.resolve():
        parser.error("result and changed must be files of their own: the original and the base are never written over")
    original = read_image(sources[0]).astype(np.float32)
    base_bytes = read_image(sources[-1])
    base = base_bytes.astype(np.float32)
    shape = original.shape[:2]
    if base.shape != original.shape:
        parser.error("base and original differ in size")
    mask_folder = folder / settings["mask_folder"]
    kept = kept_area(mask_folder, settings.get("keep", {}), shape)
    zones = [element_zone(mask_folder, element["zone"], shape) & ~kept for element in settings["elements"]]
    sky = sky_colour = sky_behind = None
    if "sky" in settings:
        sky = plain_sky(base, settings["sky"], np.any(zones, axis=0) | kept)
        if not sky.any():
            parser.error('"sky" finds no plain sky in the base: lower "brighter_than" or move its boxes')
        sky_colour = np.median(base[sky], axis=0)
        sky_behind = blurred_over(base, sky.astype(np.float32), SKY_CARRIED_PX)
        sky_behind[cv2.GaussianBlur(sky.astype(np.float32), (0, 0), SKY_CARRIED_PX) < 0.02] = sky_colour

    toned = [toned_tiles(original, element, folder, zone, kept) for element, zone in zip(settings["elements"], zones)]
    grains = {}
    for element, tiles in zip(settings["elements"], toned):
        for _, _, grain, _, _ in tiles:
            if grain is not None:
                grains.setdefault(element["grain_group"], []).append(grain)
    for group, strengths in grains.items():
        print(f"grain of {group}: {[round(strength, 2) for strength in strengths]}, brought towards {np.median(strengths):.2f}")

    result = base.copy()
    changed = np.zeros(shape, np.float32)
    for element, zone, tiles in zip(settings["elements"], zones, toned):
        layer, valid = element_layer(tiles, np.median(grains.get(element.get("grain_group"), [1])), element["name"])
        zone = zone & valid
        layer = finished(layer, element.get("finish", {}), base, zone, sky_colour)
        share = owned_share(zone, element)
        if "own_outline_px" in element:
            if sky is None:
                parser.error(f'{element["name"]}: "own_outline_px" needs "sky" in the settings')
            layer, share = with_own_outline(layer, share, base, zone, sky, sky_behind, element["own_outline_px"])
        # What is kept, and what the element's own not_boxes keep out, takes no soft edge and no outline either.
        share = share * valid * ~kept * ~boxes_area(shape, element["zone"].get("not_boxes", []))
        result = result * (1 - share[..., None]) + layer * share[..., None]
        changed = np.maximum(changed, share)
        print(f'{element["name"]}: {100 * (share > 0.5).mean():.1f} % of the picture')

    result = np.clip(np.rint(result), 0, 255).astype(np.uint8)
    changed = np.ceil(changed * 255).astype(np.uint8)  # the faintest share still shows in the mask
    differs = (result != base_bytes).any(axis=2)
    outside, on_kept = int((differs & (changed == 0)).sum()), int((differs & kept).sum())
    print(f"pixels changed where changed.png is black: {outside}; on what is kept: {on_kept}")
    if outside or on_kept:
        raise SystemExit("A pixel changed that had to stay. Nothing written.")
    write_image(args.result, result)
    write_image(args.changed, changed)


if __name__ == "__main__":
    main()
