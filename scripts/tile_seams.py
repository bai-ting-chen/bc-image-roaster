"""Decide which of the overlapping tiles each pixel comes from.

Two neighbouring tiles show different trees in their overlap, because the AI drew each on its
own. The cut between them follows the path from top to bottom along which the two differ least
(minimum error boundary cut, Efros and Freeman 2001), so it runs through shade and gaps between
crowns instead of through a crown.
"""

import cv2
import numpy as np

MIN_OVERLAP_PX = 200  # less leaves no room to cut between crowns
DIFFERENCE_BLUR_PX = 4  # the cut reacts to shapes, not to single leaves
MAX_SIDE_STEP_PX = 2  # how far the cut may move sideways from one row to the next


def least_difference_path(cost):
    """One column per row: the top-to-bottom path through cost with the smallest sum."""
    height, width = cost.shape
    total = cost.copy()
    for row in range(1, height):
        reachable = cv2.erode(total[row - 1][None, :], np.ones((1, 2 * MAX_SIDE_STEP_PX + 1), np.uint8))[0]
        total[row] += reachable
    path = np.empty(height, np.int64)
    path[-1] = int(np.argmin(total[-1]))
    for row in range(height - 2, -1, -1):
        low = max(0, path[row + 1] - MAX_SIDE_STEP_PX)
        high = min(width, path[row + 1] + MAX_SIDE_STEP_PX + 1)
        path[row] = low + int(np.argmin(total[row, low:high]))
    return path


def owner_of_each_pixel(tiles, band_shape):
    """Index of the tile each pixel of the band is taken from, -1 where no tile reaches.

    tiles run from left to right, each overlapping the one before and reaching further right;
    each has image, left, top, width, height, rows, columns in band coordinates.
    """
    owner = np.full(band_shape, -1, np.int16)
    first = tiles[0]
    owner[first.rows, first.columns] = 0
    for index in range(1, len(tiles)):
        left_tile, right_tile = tiles[index - 1], tiles[index]
        owner[right_tile.rows, right_tile.columns] = index
        overlap_left, overlap_right = right_tile.left, left_tile.left + left_tile.width
        top = max(left_tile.top, right_tile.top)
        bottom = min(left_tile.top + left_tile.height, right_tile.top + right_tile.height)
        in_a_row = (left_tile.left < right_tile.left and overlap_right - overlap_left >= MIN_OVERLAP_PX
                    and right_tile.left + right_tile.width > overlap_right and bottom > top)
        if not in_a_row:
            raise SystemExit(f"{left_tile.name} and {right_tile.name} are not neighbours in one row: belt tiles "
                             f"run from left to right, overlap by {MIN_OVERLAP_PX} px or more and share rows. "
                             "List any other tile under patches.")
        from_left = left_tile.image[top - left_tile.top : bottom - left_tile.top, overlap_left - left_tile.left :]
        from_right = right_tile.image[top - right_tile.top : bottom - right_tile.top, : overlap_right - right_tile.left]
        difference = np.abs(from_left.astype(np.float32) - from_right.astype(np.float32)).sum(axis=2)
        path = least_difference_path(cv2.GaussianBlur(difference, (0, 0), DIFFERENCE_BLUR_PX))
        keeps_left_tile = np.arange(overlap_right - overlap_left)[None, :] < path[:, None]
        owner[top:bottom, overlap_left:overlap_right][keeps_left_tile] = index - 1
        # Rows that only the left tile reaches stay with it across the whole overlap.
        only_left = np.ones(band_shape[0], bool)
        only_left[right_tile.rows] = False
        only_left[: left_tile.top] = False
        only_left[left_tile.top + left_tile.height :] = False
        owner[only_left, overlap_left:overlap_right] = index - 1
    return owner
