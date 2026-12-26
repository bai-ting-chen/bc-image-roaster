"""Cut the crops of an element set and take each element's fault out of them, without AI.

The image model copies what a crop shows, whatever the prompt says. So a form that has to change is
blurred out or replaced by a plain placeholder before the crop is sent.
references/ways/picture-by-elements.md explains the method.

    python prepare_element_crops.py element-set.json [element ...]

Without element names every element is cut. Writes each tile's `crop`; a tile without `crop` (one
whose drawing is kept from an earlier run) is left alone. Depth, pockets or a pose are painted into
the written crop afterwards, by hand or with a few lines of Pillow.

element-set.json, file paths relative to it, every box [left, top, width, height] in pixels:
  original     the untouched picture
  mask_folder  folder of the masks named below: grey pictures of the original's size, white = the class
  keep         optional {"masks": [...], "boxes": [...]}: stays the original's pixels in every crop
  elements     each with
    name
    tiles      [{"box": ..., "crop": file to write}, ...]
    clean      optional steps, applied in order before the tiles are cut:
      {"what": "blur", "boxes": [...], "sigma_px": 8}
          a form the model must draw anew: a mound, a row of equal bumps
      {"what": "blur_contact", "masks": [...], "boxes": [...], "reach_px": 18, "sigma_px": 10}
          the line where the masks' class meets what is not in it, reach_px each side
      {"what": "placeholder", "masks": [...], "boxes": [...], "sigma_px": 12,
       "close_px": 5, "grow_px": 5, "ragged_px": 7, "seed": 1}
          the class filled with its own blurred colour: where it lies and how much stay, its forms go.
          close_px joins neighbouring pieces, grow_px widens them, ragged_px breaks their smooth outline;
          boxes is optional here
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from element_set import blurred_over, boxes_area, class_area, contact_band, grown, kept_area, read_element_set
from image_files import read_image, write_image
from masks import ellipse

STEP_EDGE_PX = 3  # a cleaned area fades into the untouched picture over this width
COLOUR_NEEDS_SHARE = 0.05  # with less of the class within the blur, its colour is taken from further away
RAGGED_NOISE_SHARE = 0.25  # how far the noise moves a placeholder's edge, of its soft width


def blurred_in(image, area, sigma_px):
    share = cv2.GaussianBlur(area.astype(np.float32), (0, 0), STEP_EDGE_PX)[..., None]
    return image * (1 - share) + cv2.GaussianBlur(image, (0, 0), sigma_px) * share


def ragged(area, reach_px, seed):
    """The area with its outline moved in and out unevenly, by about reach_px; nothing appears away from it."""
    noise = cv2.GaussianBlur(np.random.default_rng(seed).standard_normal(area.shape).astype(np.float32), (0, 0), reach_px)
    soft = cv2.GaussianBlur(area.astype(np.float32), (0, 0), reach_px)
    return (soft + RAGGED_NOISE_SHARE * noise / noise.std() > 0.5) & grown(area, 2 * reach_px)


def with_placeholder(image, area, step):
    """The image with the area filled by its own colour, blurred until no form is left."""
    # The class's own colour, taken before the area is widened over its neighbours, and carried as far as it is widened.
    counts = area.astype(np.float32)
    reach_px = step["sigma_px"] + step.get("close_px", 0) + step.get("grow_px", 0) + 2 * step.get("ragged_px", 0)
    near = cv2.GaussianBlur(counts, (0, 0), step["sigma_px"])[..., None] > COLOUR_NEEDS_SHARE
    own_colour = np.where(near, blurred_over(image, counts, step["sigma_px"]), blurred_over(image, counts, reach_px))
    if "close_px" in step:
        area = cv2.morphologyEx(area.astype(np.uint8), cv2.MORPH_CLOSE, ellipse(step["close_px"])) > 0
    area = grown(area, step.get("grow_px", 0))
    if "ragged_px" in step:
        area = ragged(area, step["ragged_px"], step.get("seed", 0))
    share = cv2.GaussianBlur(area.astype(np.float32), (0, 0), 2)[..., None]
    return image * (1 - share) + own_colour * share


def cleaned(image, steps, mask_folder):
    """The picture with one element's faults taken out, as its clean steps say."""
    shape = image.shape[:2]
    for step in steps:
        inside = boxes_area(shape, step["boxes"]) if "boxes" in step else np.ones(shape, bool)
        if step["what"] == "blur":
            image = blurred_in(image, inside, step["sigma_px"])
        elif step["what"] == "blur_contact":
            line = contact_band(class_area(mask_folder, step["masks"], shape), step["reach_px"])
            image = blurred_in(image, line & inside, step["sigma_px"])
        elif step["what"] == "placeholder":
            image = with_placeholder(image, class_area(mask_folder, step["masks"], shape) & inside, step)
        else:
            raise SystemExit(f'Unknown clean step "{step["what"]}".')
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("settings", type=Path, help="element-set.json")
    parser.add_argument("elements", nargs="*", help="names of the elements to cut; all when none is given")
    args = parser.parse_args()
    settings, folder = read_element_set(args.settings)
    names = [element["name"] for element in settings["elements"]]
    unknown = [name for name in args.elements if name not in names]
    if unknown:
        parser.error(f"no element named {', '.join(unknown)}; the set has {', '.join(names)}")
    original = read_image(folder / settings["original"]).astype(np.float32)
    mask_folder = folder / settings["mask_folder"]
    kept = kept_area(mask_folder, settings.get("keep", {}), original.shape[:2])
    for element in settings["elements"]:
        if args.elements and element["name"] not in args.elements:
            continue
        image = cleaned(original.copy(), element.get("clean", []), mask_folder)
        image[kept] = original[kept]
        image = np.clip(np.rint(image), 0, 255).astype(np.uint8)
        for tile in element["tiles"]:
            if "crop" not in tile:
                continue
            left, top, width, height = tile["box"]
            if min(left, top) < 0 or left + width > image.shape[1] or top + height > image.shape[0]:
                raise SystemExit(f'{element["name"]}: the box {tile["box"]} reaches outside the picture, '
                                 "so the crop would not have the shape that is drawn. Nothing more written.")
            write_image(folder / tile["crop"], image[top:top + height, left:left + width])
            print("wrote", tile["crop"])


if __name__ == "__main__":
    main()
