# Joint review: find and fix every visible joint before the user sees the picture

Run it after every blend of tiles, without being asked (user, 2026-12-17: the user should not have to
find seams by eye). It is done when one full round finds nothing left to fix. The script finds the
places; you judge them, because a number cannot tell a half car from a whole one. It reads the
`elements.json` of `blend_element_tiles.py`, and with `may_change` in it also measures where that limit cut the
blend, and fails when a pixel that had to stay was changed; rows of tree tiles are checked by
[google-earth-screenshot.md](ways/google-earth-screenshot.md) › Trees, step 6.

## The round
1. **Measure:** `scripts/review_joints.py elements.json finished.jpg review/`, on the picture after
   retouching and grading. It walks along every joint pixel by pixel and writes the suspicious places
   to sheets, worst first. Add `--also` for each place retouched by hand. An 8K picture with 15
   tiles takes about a minute and gives some 110 places.
2. **Look at every place on every sheet, at full size.** Do not reduce or join the sheets to save
   time: a car that was half red and half black was overlooked that way. Ask of each place:
   - Is each thing whole: car, lamp post, trunk, umbrella, window, roof corner?
   - Do lines run on: kerb, road marking, cornice, fence, paving joint?
   - Is there a step in tone or grain, also in the brightened half?
   - Is an edge misty, doubled or smeared? Most places are harmless: a real edge, one crown before another.
3. **Fix** each real fault, by the table below.
4. **Blend and measure again.** Look at all places once more, not only at the repaired ones: moving a joint
   makes new places. Make sure that the sheets are from this run before judging them.

Then look over the whole picture once, as it is and with the shadows brightened (gamma about 0.5).
The script sees joints only; a fault inside a tile or in the untouched picture is not on its list.
So look at every newly laid tile whole, at full size: half a painted road sign and false letters on a
car door came in that way.

## Fixes, in this order
| Fault | Fix |
|---|---|
| Joint cuts through a thing or crosses a kerb, sidewalk or line | Move the zone's edge to plain ground, into shade, between leaves, or onto a real edge of a building. Cheapest, and enough for most |
| Melted or half thing beside the joint | Look at what the other tiles show there, also under later ones: a whole version may already exist. Let it through with a larger zone, or `in_front` on the tile that covers it |
| Something that must stay gets cut | `in_front` on the tile that cuts it |
| Two tiles that never fit (other tone, other paving, other car) | One new tile over the whole spot, so that both sides come from one drawing |
| Straight cut where a tile ends | The zone reaches the tile's border: the script fades out there, so the element needs a new tile with more room around it |
| Tone step on plain ground | `match_colours`, or a larger `reach_px` |
| A mark of a few pixels | Retouch without AI |

Stop and tell the user when a fault is still there after three rounds. Report how many places were looked
at, what was real and what was done, with a before and after sheet of the larger ones.

## How it measures
`scripts/joint_faults.py` compares the result with the two pictures it was joined from, so that a real edge
in the picture does not count. Kinds: tone step, tone mismatch (what the blend had to bridge), broken shape
(edges that do not meet), blur, cut at tile border, cut at limit (`may_change`, `in_front`). The limits were
set on a seam a user had found, with clean road beside it; they are low on purpose. If the user finds a seam
that is not on the list, measure that place and lower the limit, then add a line here.
