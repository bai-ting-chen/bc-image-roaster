"""Cut tree tiles out of a screenshot and print their places for blend.json.

A tile is 2720 x 1530 px: the size at which Nano Banana 3 draws a 16:9 picture (its 2K tier), so
a tile drawn at 2K has one drawn pixel per pixel of the finished picture.

A row of overlapping tiles across the whole width, for tree belts:
    python cut_tiles.py screenshot.jpg tiles/ --top 1950 [--count 4]
One crop of any size, for an upright tile (1530 x 2720) or a far cluster drawn at double size
(1360 x 765, run at 2K, listed with "drawn_scale": 2):
    python cut_tiles.py screenshot.jpg tiles/ --box LEFT TOP WIDTH HEIGHT --name far-row
The same --box form cuts a crop of the whole-image pass (resized to the finished picture's size)
around a tree that is to stay in front of the tiles.

--rows-added-on-top: rows of sky the whole-image pass got on top of the screenshot to reach a
ratio the model offers; they shift the tiles' place in the finished picture.
Writes tile-<name>-input.jpg and prints each tile's left and top in the finished picture.
"""

import argparse
import json
from pathlib import Path

from PIL import Image

TILE_SIZE_PX = (2720, 1530)
MIN_OVERLAP_PX = 400  # less leaves the blend no room to cut between crowns

Image.MAX_IMAGE_PIXELS = None


def row_of_boxes(screenshot_size_px, top, count):
    """count tile boxes (left, top, width, height) spread evenly from the left to the right edge."""
    width, height = TILE_SIZE_PX
    if count < 1 or screenshot_size_px[0] < width:
        raise SystemExit(f"A row needs one tile or more and a screenshot {width} px wide or wider.")
    step = (screenshot_size_px[0] - width) / (count - 1) if count > 1 else 0
    if count > 1 and step < 1:
        raise SystemExit("One tile spans this screenshot's width: use --count 1.")
    if count > 1 and width - step < MIN_OVERLAP_PX:
        raise SystemExit(f"{count} tiles overlap by less than {MIN_OVERLAP_PX} px; use more tiles.")
    return [(round(index * step), top, width, height) for index in range(count)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("screenshot", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--top", type=int, help="top row of a row of tiles")
    parser.add_argument("--count", type=int, default=4, help="tiles in the row")
    parser.add_argument("--box", type=int, nargs=4, metavar=("LEFT", "TOP", "WIDTH", "HEIGHT"))
    parser.add_argument("--name", help="name of the --box crop, one per crop")
    parser.add_argument("--rows-added-on-top", type=int, default=0)
    args = parser.parse_args()
    if (args.top is None) == (args.box is None):
        parser.error("give either --top (a row of tiles) or --box (one crop)")
    if args.box and not args.name:
        parser.error("--box needs --name, so a second crop does not replace the first")
    screenshot = Image.open(args.screenshot).convert("RGB")
    if args.box:
        named_boxes = [(args.name, tuple(args.box))]
    else:
        named_boxes = [(str(index), box) for index, box in enumerate(row_of_boxes(screenshot.size, args.top, args.count))]
    for name, (left, top, width, height) in named_boxes:
        if min(left, top) < 0 or width < 1 or height < 1 or left + width > screenshot.width or top + height > screenshot.height:
            raise SystemExit(f"Tile {name} at {left}, {top}, {width} x {height} px reaches outside the "
                             f"screenshot ({screenshot.width} x {screenshot.height} px). Nothing written.")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    places = []
    for name, (left, top, width, height) in named_boxes:
        tile_path = args.out_dir / f"tile-{name}-input.jpg"
        screenshot.crop((left, top, left + width, top + height)).save(tile_path, quality=95)
        places.append({"file": tile_path.name, "left": left, "top": top + args.rows_added_on_top})
    print(json.dumps(places, indent=1))


if __name__ == "__main__":
    main()
