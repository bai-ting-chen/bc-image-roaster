"""Measure the joint of one laid-in tile: where it can be seen, and why.

A real edge in the picture is not a fault. So the result is never judged alone, but against the two
pictures it was joined from: a fault is what neither of them shows.
"""

from dataclasses import dataclass

import cv2
import numpy as np

SIDE_DISTANCE_PX = 12  # the tone is read this far on either side of the joint
MAX_TONE_STEP = 1.8  # lightness and colour, of 100, on plain ground; a seam a user found had 2.9, clean road 1.0
MAX_MISMATCH = 6.0  # tone difference between tile and picture that the blend had to bridge; that seam 11, clean road 3
MAX_SHAPE_BREAK = 1.5  # edges of tile and picture that do not meet, against the texture around; a bent road line 1.9
MIN_SHARPNESS_SHARE = 0.45  # of the softer of the two pictures
MIN_SHARPNESS = 1.2  # below this both are plain, and there is nothing to blur
TONE_ALONG_PX, SHAPE_ALONG_PX = 25, 8  # values are averaged this far along the joint: one odd leaf is no seam
HIDING_TEXTURE = 1.5  # slope in lightness per px at which texture hides half of a tone step: leaves have about 5


@dataclass
class Fault:
    """The pixels of one kind of fault on one tile's joint."""
    kind: str
    x: np.ndarray  # in the finished picture
    y: np.ndarray
    score: np.ndarray  # 1 is the threshold


def lab(image_bgr):
    return cv2.cvtColor(image_bgr.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def soft(image, sigma):
    return cv2.GaussianBlur(image, (0, 0), sigma)


def along_line(values, x, y, shape, reach_px):
    """Each value averaged with its neighbours on the line."""
    values = values.astype(np.float32).reshape(len(x), -1)
    sums, weight = np.zeros((*shape, values.shape[1]), np.float32), np.zeros(shape, np.float32)
    sums[y, x], weight[y, x] = values, 1
    return (soft(sums, reach_px).reshape(*shape, -1)[y, x] / soft(weight, reach_px)[y, x, None]).squeeze()


def slopes(lightness):
    fine = soft(lightness, 1)
    return np.dstack([cv2.Sobel(fine, cv2.CV_32F, 1, 0), cv2.Sobel(fine, cv2.CV_32F, 0, 1)]) / 8


def texture(lightness):
    return soft(np.linalg.norm(slopes(lightness), axis=2), 12)


def joint_line(layer, covered):
    """The pixels along which the tile meets the picture, without the parts a later tile covers."""
    inside = layer.taken > 0
    line = inside & (cv2.erode(layer.taken, np.ones((3, 3), np.uint8)) == 0)
    line[:2], line[-2:], line[:, :2], line[:, -2:] = False, False, False, False
    return line & ~covered


def step_across(image_lab, at_x, at_y, normal_x, normal_y):
    read = lambda sign: cv2.remap(image_lab, at_x + sign * SIDE_DISTANCE_PX * normal_x,
                                  at_y + sign * SIDE_DISTANCE_PX * normal_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (read(1) - read(-1))[:, 0]


def sharpness(lightness):
    return soft(np.abs(lightness - soft(lightness, 1.5)), 5)


def scores_along(layer, x, y):
    """Per joint pixel and kind, the measured value as a multiple of its threshold."""
    below, tile, result = (lab(image) for image in (layer.below, layer.tile, layer.result))
    direction = soft(layer.taken.astype(np.float32), 6)
    towards_x, towards_y = cv2.Sobel(direction, cv2.CV_32F, 1, 0)[y, x], cv2.Sobel(direction, cv2.CV_32F, 0, 1)[y, x]
    length = np.maximum(np.hypot(towards_x, towards_y), 1e-6)
    normal_x, normal_y = (towards_x / length)[:, None], (towards_y / length)[:, None]
    at_x, at_y = x.astype(np.float32)[:, None], y.astype(np.float32)[:, None]

    steps = [step_across(soft(image, 4), at_x, at_y, normal_x, normal_y) for image in (result, tile, below)]
    averaged = lambda values, reach_px: along_line(values, x, y, layer.taken.shape, reach_px)
    unexplained = np.minimum(*(np.linalg.norm(averaged(steps[0] - source, TONE_ALONG_PX), axis=1) for source in steps[1:]))
    mismatch = np.linalg.norm(averaged(soft(tile, 6)[y, x] - soft(below, 6)[y, x], TONE_ALONG_PX), axis=1)

    roughness = np.maximum(*(texture(image[..., 0])[y, x] for image in (tile, below)))
    shown = 1 / (1 + averaged(roughness, TONE_ALONG_PX) / HIDING_TEXTURE)
    not_meeting = np.linalg.norm(slopes(tile[..., 0])[y, x] - slopes(below[..., 0])[y, x], axis=1)

    sharp_result, *sharp_sources = (sharpness(image[..., 0])[y, x] for image in (result, tile, below))
    softer_source = np.minimum(*sharp_sources)
    blurred = np.where(softer_source > MIN_SHARPNESS, MIN_SHARPNESS_SHARE * softer_source / np.maximum(sharp_result, 1e-3), 0)
    return {
        "tone step": unexplained * shown / MAX_TONE_STEP,
        "tone mismatch": mismatch * shown / MAX_MISMATCH,
        "broken shape": averaged(not_meeting / (roughness + 0.35), SHAPE_ALONG_PX) / MAX_SHAPE_BREAK,
        "blur": blurred,
    }


def cut_at_tile_border(layer, covered, picture_shape):
    """The blend must have faded out before the tile ends; otherwise a straight line shows there."""
    left, top, result = layer.columns.start, layer.rows.start, lab(layer.result)
    change = soft(result - lab(layer.below), SHAPE_ALONG_PX)
    height, width = change.shape[:2]
    at_picture_edge = {"top": top == 0, "left": left == 0, "bottom": top + height >= picture_shape[0], "right": left + width >= picture_shape[1]}
    borders = {"top": (slice(0, 1), slice(None)), "bottom": (slice(-1, None), slice(None)),
               "left": (slice(None), slice(0, 1)), "right": (slice(None), slice(-1, None))}
    border = np.zeros((height, width), bool)
    for side, place in borders.items():
        if not at_picture_edge[side]:
            border[place] = True
    y, x = np.nonzero(border & ~covered)
    score = np.linalg.norm(change[y, x], axis=1) / (1 + texture(result[..., 0])[y, x] / HIDING_TEXTURE) / MAX_TONE_STEP
    return x, y, score


def cut_at_limit(layer, covered):
    """Where may_change or in_front stops the blend, it must have faded out; otherwise its line shows."""
    may_change = np.where(layer.kept, 0, 255).astype(np.uint8)
    line = (may_change > 0) & (cv2.erode(may_change, np.ones((3, 3), np.uint8)) == 0) & ~covered
    y, x = np.nonzero(line)
    if not len(x):
        return x, y, np.zeros(0, np.float32)
    result, below = lab(layer.result), lab(layer.below)
    change = along_line((result - below)[y, x], x, y, may_change.shape, TONE_ALONG_PX)
    shown = 1 / (1 + texture(result[..., 0])[y, x] / HIDING_TEXTURE)
    return x, y, np.linalg.norm(change.reshape(-1, 3), axis=1) * shown / MAX_TONE_STEP


def faults_of(layer, covered, picture_shape):
    """covered: True where a later tile lies over this one."""
    left, top = layer.columns.start, layer.rows.start
    y, x = np.nonzero(joint_line(layer, covered))
    measured = [(kind, x, y, score) for kind, score in scores_along(layer, x, y).items()] if len(x) else []
    measured.append(("cut at tile border", *cut_at_tile_border(layer, covered, picture_shape)))
    if layer.kept is not None:
        measured.append(("cut at limit", *cut_at_limit(layer, covered)))
    return [Fault(kind, left + x[score > 1], top + y[score > 1], score[score > 1])
            for kind, x, y, score in measured if (score > 1).any()]
