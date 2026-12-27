"""Carry an edit that is finished and approved over to a changed render of the same view, without a new model run.

    python carry_to_changed_render.py edited.png drawn-over.png present.png changed.png result.png [--only brighter|darker]

  edited      the picture with the edit laid in, before grain or sharpening
  drawn-over  the render the edit was laid into, without what the edit replaced (for redrawn snow: without that snow)
  present     the changed render, prepared the same way; same camera and size
  changed     the mask the lay-in wrote: black wherever nothing was edited. Grey values count as the share with which the edit covers
  result      the present render with the edit in it

Where the edit differs clearly from what it was drawn over, it is new matter (snow, leaves) and comes as drawn. Everywhere else inside the
mask only its light and shade are taken, as a factor on the present render: laid in as they are, those pixels would bring pieces of the
old render back, and added as a difference they would bring its colour. `--only brighter` when the new matter is lighter than all it lies
on, so that its shadows count as shade; `darker` the other way round.

The script says how strongly the present render differs from the old one inside the mask. Look there: matter drawn to sit on a thing that
has moved or gone now hangs on nothing."""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from image_files import read_image, read_mask, write_image

SHADE_LEVELS, MATTER_LEVELS = 16, 46        # differences up to the first are shade, from the second on new matter
MOST_FACTOR = 5.0                           # shade never lightens or darkens the present render by more
EDGE_PX = 4                                 # a soft edge of new matter is at most about so wide
FULL_SHARE = .85                            # matter that differs by this share of its neighbourhood's strongest covers fully; less is a soft edge


def coverage(edited, drawn_over, only=None):
    """(share 0..1 of every pixel that is new matter and not shade, share of the ground that this matter hides)."""
    difference = edited - drawn_over
    lighter, darker = difference.max(2).clip(0), (-difference).max(2).clip(0)
    strongest = {None: np.maximum(lighter, darker), "brighter": lighter, "darker": darker}[only]
    matter = np.clip((strongest - SHADE_LEVELS) / (MATTER_LEVELS - SHADE_LEVELS), 0, 1)
    nearby = cv2.dilate(strongest.astype(np.float32), np.ones((2 * EDGE_PX + 1,) * 2, np.uint8))
    if only != "darker":
        # Next to matter, whatever is lighter than the ground is its soft edge: shade only darkens.
        matter = np.maximum(matter, np.clip((lighter - darker) / 4, 0, 1) * (nearby >= MATTER_LEVELS))
    hides = np.clip(strongest / np.maximum(FULL_SHARE * nearby, MATTER_LEVELS), 0, 1)
    return matter[..., None], hides[..., None]


def carried(edited, drawn_over, present, mask, only=None):
    """The present render with the edit in it; `mask`: 0 where nothing may change, 1 or the share with which the edit covers elsewhere."""
    matter, hides = coverage(edited, drawn_over, only)
    mask = mask[..., None]
    hides = np.where(mask < 1, mask, hides)                         # a share that is known need not be guessed
    new = edited + (1 - hides) * (present - drawn_over)             # a soft edge mixes with what lies there now
    shade = np.clip((edited + 1) / (drawn_over + 1), 1 / MOST_FACTOR, MOST_FACTOR)
    return np.where(mask > 0, new * matter + ((present + 1) * shade - 1) * (1 - matter), present)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("edited", "drawn_over", "present", "changed", "result"):
        parser.add_argument(name)
    parser.add_argument("--only", choices=("brighter", "darker"))
    given = parser.parse_args()
    edited, drawn_over, present = (read_image(path).astype(np.float32) for path in (given.edited, given.drawn_over, given.present))
    mask = read_mask(given.changed)
    if len({picture.shape[:2] for picture in (edited, drawn_over, present, mask)}) > 1:
        raise SystemExit("The four pictures differ in size: they must show the same view at the same resolution.")
    if Path(given.result).resolve() in [Path(path).resolve() for path in (given.edited, given.drawn_over, given.present, given.changed)]:
        raise SystemExit("The result would replace one of the pictures it is made from.")
    if Path(given.result).suffix.lower() != ".png":
        raise SystemExit("Give the result as .png: a .jpg changes the pixels outside the mask too.")
    moved = np.abs(present - drawn_over).max(2)[mask > 0] > MATTER_LEVELS
    print(f"inside the mask {100 * moved.mean():.1f} % of the present render differs clearly from the one drawn over")
    write_image(given.result, np.clip(carried(edited, drawn_over, present, mask, given.only).round(), 0, 255).astype(np.uint8))


if __name__ == "__main__":
    main()
