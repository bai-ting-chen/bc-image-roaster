"""Find every place where a joint between tiles may show, and lay the places out for a close look.

    python review_joints.py elements.json finished.jpg review/ [--also LEFT TOP RIGHT BOTTOM ...]

elements.json is the file of blend_element_tiles.py; finished.jpg the picture after blending,
retouching and grading, at the same size. Every pixel of every visible joint is measured
(joint_faults.py). The limits are low on purpose: the list holds harmless places too, and each one
has to be looked at. references/joint-review.md says how to judge and fix them.
--also adds places retouched by hand, which have no joint; repeat it for each.
With may_change in elements.json the joints are measured on the finished picture itself, and the script
fails when one pixel differs that had to stay: outside may_change, or in_front of an element.

Writes into review/:
  spots.json     per place: number, window, kinds with their score (1 is the limit), tiles
  sheet-NN.jpg   the places, worst first: left as it is, right with the shadows brightened
  overview.jpg   all joints on the picture, the faulty parts red
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))  # the skill runs scripts with python -I

from blend_element_tiles import lay_in
from image_files import read_image, write_image
from joint_faults import faults_of, joint_line
from masks import polygon_mask

CELL_PX = 200  # faults in one cell of this size are one place
WINDOW_PX = 240
SHEET_SCALE = 2
SPOTS_PER_SHEET, SHEET_COLUMNS = 8, 2
LABEL_PX, MARGIN_PX = 26, 8
SHADOW_GAMMA = 0.5
OVERVIEW_WIDTH_PX = 2400


def lay_in_all(settings, folder):
    """The layers, per pixel the number of the last tile seen there, and the picture they make."""
    picture = read_image(folder / settings["base"])
    owner, layers = np.zeros(picture.shape[:2], np.int16), []
    for number, element in enumerate(settings["elements"], 1):
        layer = lay_in(picture, element, folder, settings.get("may_change"))
        owner[layer.rows, layer.columns][layer.visible] = number
        layers.append(layer)
    return layers, owner, picture


def gather_spots(faults_per_tile):
    """Faults of all kinds and tiles, gathered by place, worst first."""
    cells = defaultdict(list)
    for tile_name, faults in faults_per_tile:
        for fault in faults:
            for cell in set(zip(fault.x // CELL_PX, fault.y // CELL_PX)):
                here = (fault.x // CELL_PX == cell[0]) & (fault.y // CELL_PX == cell[1])
                cells[cell].append((tile_name, fault.kind, fault.x[here], fault.y[here], fault.score[here]))
    spots = []
    for parts in cells.values():
        x, y = (np.concatenate([part[index] for part in parts]) for index in (2, 3))
        kinds = defaultdict(float)
        for _, kind, _, _, score in parts:
            kinds[kind] = max(kinds[kind], round(float(score.max()), 2))
        spots.append({"centre": [int((x.min() + x.max()) / 2), int((y.min() + y.max()) / 2)],
                      "kinds": dict(sorted(kinds.items(), key=lambda item: -item[1])),
                      "tiles": sorted({part[0] for part in parts})})
    return sorted(spots, key=lambda spot: -max(spot["kinds"].values()))


def changed_where_kept(finished, blended, layers, may_change):
    """How many pixels were changed after the blend in places that had to stay."""
    kept = polygon_mask(blended.shape[:2], may_change) == 0
    for layer in layers:
        kept[layer.rows, layer.columns] |= layer.kept
    return np.count_nonzero((finished != blended).any(axis=2) & kept)


def brighten_shadows(image):
    return (np.power(image / 255, SHADOW_GAMMA) * 255).astype(np.uint8)


def spot_panel(finished, spot):
    half = WINDOW_PX // 2
    padded = cv2.copyMakeBorder(finished, half, half, half, half, cv2.BORDER_CONSTANT)
    x, y = spot["centre"]
    window = padded[y:y + WINDOW_PX, x:x + WINDOW_PX]
    window = cv2.resize(window, None, fx=SHEET_SCALE, fy=SHEET_SCALE, interpolation=cv2.INTER_CUBIC)
    panel = np.hstack([window, brighten_shadows(window)])
    label = np.full((LABEL_PX, panel.shape[1], 3), 255, np.uint8)
    kinds = ", ".join(f"{kind} {score}" for kind, score in spot["kinds"].items())
    cv2.putText(label, f"{spot['number']}  at {x}, {y}  {kinds}", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    return cv2.copyMakeBorder(np.vstack([label, panel]), 0, MARGIN_PX, 0, MARGIN_PX, cv2.BORDER_CONSTANT, value=(255, 255, 255))


def write_sheets(finished, spots, folder):
    for first in range(0, len(spots), SPOTS_PER_SHEET):
        panels = [spot_panel(finished, spot) for spot in spots[first:first + SPOTS_PER_SHEET]]
        panels += [np.full_like(panels[0], 255)] * (-len(panels) % SHEET_COLUMNS)
        rows = [np.hstack(panels[index:index + SHEET_COLUMNS]) for index in range(0, len(panels), SHEET_COLUMNS)]
        write_image(folder / f"sheet-{first // SPOTS_PER_SHEET + 1:02}.jpg", np.vstack(rows))


def write_overview(finished, layers, owner, faults_per_tile, spots, path):
    """Joints green, faulty parts red, each place with its number."""
    scale = OVERVIEW_WIDTH_PX / finished.shape[1]
    overview = cv2.resize(finished, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    for number, layer in enumerate(layers, 1):
        y, x = np.nonzero(joint_line(layer, owner[layer.rows, layer.columns] > number))
        rows, columns = ((y + layer.rows.start) * scale).astype(int), ((x + layer.columns.start) * scale).astype(int)
        overview[np.minimum(rows, overview.shape[0] - 1), np.minimum(columns, overview.shape[1] - 1)] = (0, 220, 0)
    for _, faults in faults_per_tile:
        for fault in faults:
            for x, y in zip(fault.x[::4], fault.y[::4]):
                cv2.circle(overview, (int(x * scale), int(y * scale)), 2, (0, 0, 255), -1)
    for spot in spots:
        place = tuple(int(value * scale) for value in spot["centre"])
        cv2.putText(overview, str(spot["number"]), place, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
    write_image(path, overview)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("settings", type=Path, help="elements.json")
    parser.add_argument("finished", type=Path)
    parser.add_argument("review_dir", type=Path)
    parser.add_argument("--also", type=int, nargs=4, action="append", default=[], metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    args = parser.parse_args()
    settings, finished = json.loads(args.settings.read_text(encoding="utf-8")), read_image(args.finished)
    layers, owner, blended = lay_in_all(settings, args.settings.parent)
    if finished.shape[:2] != owner.shape:
        raise SystemExit(f"{args.finished} is {finished.shape[1]} x {finished.shape[0]} px, the blend {owner.shape[1]} x {owner.shape[0]} px.")
    if "may_change" in settings:  # nothing was graded afterwards, so retouching can be measured as it is
        for layer in layers:
            layer.result = finished[layer.rows, layer.columns]
    faults_per_tile = [(Path(element["file"]).stem, faults_of(layer, owner[layer.rows, layer.columns] > number, owner.shape))
                       for number, (element, layer) in enumerate(zip(settings["elements"], layers), 1)]
    spots = gather_spots(faults_per_tile)
    spots += [{"centre": [(left + right) // 2, (top + bottom) // 2], "kinds": {"retouched": 0}, "tiles": []}
              for left, top, right, bottom in args.also]
    for number, spot in enumerate(spots, 1):
        spot["number"] = number
    args.review_dir.mkdir(parents=True, exist_ok=True)
    (args.review_dir / "spots.json").write_text(json.dumps(spots, indent=1), encoding="utf-8")
    write_sheets(finished, spots, args.review_dir)
    write_overview(finished, layers, owner, faults_per_tile, spots, args.review_dir / "overview.jpg")
    print(f"{len(spots)} places to look at, {-(-len(spots) // SPOTS_PER_SHEET)} sheets in {args.review_dir}")
    if "may_change" in settings:
        count = changed_where_kept(finished, blended, layers, settings["may_change"])
        if count:
            raise SystemExit(f"{count} pixels are changed outside may_change or in_front of an element. They must stay.")
        print("Every pixel that had to stay is unchanged.")


if __name__ == "__main__":
    main()
