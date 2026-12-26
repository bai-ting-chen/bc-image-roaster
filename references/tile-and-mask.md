# Tile and mask: draw one part of a picture by itself and lay it in

The shared method of the ways that change parts of a picture instead of redrawing the whole
(SKILL.md › Choose the way). The page of the way says what gets a tile, how many tries, and where
to stop for the user; this page says how a tile is made and laid in.

Why it works: a tile is drawn at the model's full size for that part alone
([model-and-rook-call.md](model-and-rook-call.md) › Resolution), and the rest of the picture is
not redrawn at all.

## The rule for tiles
The Hard rule (SKILL.md), for tiles:
- **Every tile is cut from the untouched original and passes the model once.** A tile that is not
  right is run again from the original with a changed prompt, or with its fault cleaned out of the
  crop without AI (step 3).
- **A finished tile passes once more only for its outline,** which is used as a mask. No pixel of
  that pass enters the picture.
- **The base,** the picture the tiles are laid into, is the original or a try the user picked. It
  never goes to the model.

### A try as base
A tile's `left`, `top` and `width` are in pixels of the base. A try often has another size than the original and
may have shifted. `scripts/compare.py <original> <try> <dir> --no-crops` writes `scale`, `shift_fraction_x` and
`shift_fraction_y` to `drift.json`. For a tile at `x`, `width` in an original `original_width` wide:
```text
ratio = try_width / original_width
left  = (scale * x + (1 - scale) * original_width / 2 + shift_fraction_x * original_width) * ratio
width = scale * width * ratio
```
and the same for `top` with the heights; round to whole pixels. This is right to about a thousandth of the
picture: finish by comparing fixed edges beside the element at full size. If they do not meet, the try is no
base.

## Steps
1. **List the tiles,** with the user's remarks. Put things that touch or share a ground in one tile, so that
   they come from one drawing. Two tiles do not know each other.
2. **Cut the tile** from the original (`scripts/cut_tiles.py ... --box`) with room around the element:

   | Element | Crop | Run at |
   |---|---|---|
   | Tree, cars, a few houses | 1360 x 765 | `2K`, twice the final size |
   | A row of shops, a yard, a block | 2720 x 1530 | `2K`, the final size |
   | A building that fills much of the picture | all of it, up to 5440 wide | `4K`; whole is worth more than sharp |
   | Something tall | upright, 9:16 | `2K` |

3. **Clean the cause out of the crop first, without AI** (Pillow or OpenCV). The model copies
   what the crop shows, whatever the prompt says; changing the crop worked where two or three
   prompts had failed:

   | Fault in the crop | Do this to it |
   |---|---|
   | Streaky or lumpy texture of a scanned tree | blur inside the crown (about 16 px), leave its outline sharp |
   | A colour that keeps coming back | recolour it to what should be there |
   | Folds, flaps, torn geometry | copy the sound surface beside or above over them |
   | A thing too broken to read | draw its plain shape: a straight grey bar became a real boom lift |
   | Forms that keep coming back (lumps, caps, a row of equal bumps) | blur them into a plain placeholder that keeps place and amount (blur about 12 px); join some pieces and break others, or every one comes back in one size; make the placeholder's edge ragged where it meets the sky |
   | A contact line or a mound that keeps coming back | blur the band along it (about 10 px); left sharp, the same scallops return |
   | Depth that words do not give (a trench, a hole) | paint the shading in: a floor band darker than the surface, a broad shaded wall on one side, a thin lit wall on the other, a dark pocket for each footfall; say in the prompt what the sketch means. Four prompts on a faint sketch gave the same shallow track; one run on the painted one gave a trench |
   | Marks painted in an even row | give each its own spacing, side, size, turn and darkness, leave a few nearly out, and let the trench wander and change width: an even row comes back as an even row, and so do even notches in a wall |
   | Fine texture that must stay (needles, twigs) | leave it as it is: sharp texture is kept. Blurred and tinted it is redrawn, with more depth and less fidelity; a grainy filler comes back as speckle |
   | A figure that should move differently | sketch the new pose into the crop in the figure's own colours: the body turned and shortened a little, arms and legs as plain shapes, a pale patch where the ground closes round the legs; blur about 1 px. Half of what seems right is enough: a full stride with a swung bag came back comical |
   | Remains of the old form beside a placeholder (shaded undersides, bright specks) | fill them with the texture beside them; left in, they are drawn as shells and rings |

   The model follows the shading of the crop before the words about it: put the change into the crop.
   `scripts/prepare_element_crops.py` does the blur, the contact line and the placeholder for an element set
   (the way "Picture by elements"). This is still the original with its faults removed, not an AI result.
4. **Prompt** by the way's page, one sentence per thing. Say what a puzzling shape really is: double walls
   on a roof came out right once they were called an unfinished swimming pool. Give the new design in full
   when the user asks for one, with "same footprint, no taller than now". Run on `google/nano-banana-3`, the
   tile's ratio, thinking high ([model-and-rook-call.md](model-and-rook-call.md) › The call).
5. **Outline,** for an element that goes in without its ground (next section):
   [model-and-rook-call.md](model-and-rook-call.md) › Outlines.
6. **Blend:** `scripts/blend_element_tiles.py elements.json result.png`; its fields are at the top of
   the script. Lay large things first and what stands in front last. With several tiles, check the
   joint of the first before making the rest. A blend by zone spreads beyond the zone; where the rest has to
   stay exactly as it is, set `may_change` and save as `.png` (a `.jpg` changes nearly every pixel a little).
   The script works in 8 bits a channel, without transparency or colour profile: if the base has more, say so.
7. **Small leftovers** (number plates, stickers, far signs): fill with the surface beside them, without AI, inside
   `may_change` where it is set.
8. **Review every joint** and fix what shows, until one round is clean → [joint-review.md](joint-review.md).
   Check garbled plates and signs at the same time.
9. **Log** each prompt, what was done to the crop, each place, zone and blend setting, so that one tile
   can be run again.

If other layers are fitted to the picture (a cut edge, a render set into it), compare that edge
before and after: it must not move.

Tell the user which parts are invented: a tile draws a convincing building that may not exist.

**Cost,** quoted maximum: a tile $0.18 at `2K`, $0.30 at `4K`, and its outline the same again; about a
minute each. Ten elements with retries: about $3.50 and an hour. Blending is free.

## By zone or by outline
Ask one question: should the tile's ground come along?

| | By zone | By outline (`outline`) |
|---|---|---|
| What is laid in | everything in a polygon you draw | the element alone, leaf by leaf; the picture's own ground shows around it |
| Use for | houses in a row, streets, yards, things that overlap, a tree whose own tile also has the right ground | a tree whose tile shows other ground than the picture, a lift or lamp post with openings, one clear object |
| Draw | round the new element **and** what is left of the old one; keep the edge off painted road lines and kerbs, or the joint bends them | loosely, some 20 to 40 px inside the element where a neighbour of the same kind touches it, so that the joint finds its way between the leaves |
| Old element behind it | covered by the tile's ground | stays: make the new one as large as the old (enlarge the tile by about 5 %). A few bright leaves left over are darkened by hand |

**Where hand and model work together.** The segment model draws an edge no hand can (leaves,
railings, parapets), but it decides badly what belongs to the thing: it took half a tree along
with a building, left out a roof corner, and cut one of two overlapping vehicles in half. So the
outline gives the edge, and the polygons say what counts: `zone` for where the element may come in,
`in_front` for what must stay before it (a parapet before a trunk). Look at each outline over its
tile before using it.

**Why an outlined element is not blended in bands:** broad bands carry the tile's ground colour far
past the leaves, which shows at 400 % as a pale mist, and dissolves cars and roofs beside the tree.
The script takes the ground's colour out of the edge pixels instead (`pymatting`).
**What is behind it must be whole first:** when the foot of a tree shows torn ground, take the
tile that has a clean foot for the ground below, then lay the tree on top.

## Tested and open
Add a line after each use, so the method grows from evidence. Keep it general: no project names.

| Question | State |
|---|---|
| Many elements in one picture | Works: one 8K street view, ten tiles, approved by the user (2026-12-17) |
| Landscape or other views | Trees only, so far |
| Renders in general | Works for surfaces and planting: one winter render rebuilt from eleven elements through the scene's own masks, the look approved by the user (2026-12-26), with small faults left at native size. The building itself was not redrawn |
| Zones from rendered masks | Worked in that picture with one-off scripts; `scripts/lay_in_mask_elements.py` is the same method written anew and tested on a made-up picture only: each element owns its zone, soft edge outside (2026-12-26) |
| An object redrawn whole against the sky | Laid in by the render's mask it looked cut out, with a glow and slivers of the old outline; cut by the tile's own drawing against the sky the glow went and the needles formed the edge; the last judge still found a few leftover discs and lobes of old forms and a faint halo at one corner (2026-12-26) |
| Things far away in haze | Better left as rendered: redrawn they came back too crisp (2026-12-25) |
| One element identical across images | Works: one drawing, one mask, only light and colour fitted to each image; approved by the user (2026-12-22) |
| Photos | Open. Grain and lens blur of the tile may not match the photo |
| Pale, misty edge beside trees at 400 % | Solved by outline without bands; approved by the user on the test sheet (2026-12-17) |
| Outlines from the segment model for other things | One run each (2026-12-17): row of shops with its garden good, single van good, row of houses sharp but the trees beside it lost, overlapping vehicles cut in half. $0.18 and one to three minutes each |
| Old tree covered by ground copied from beside it | Tried, dropped: wrong pieces appear at walls and cars |
| Old tree replaced by a tile drawn without the tree | Open |
| Neighbouring tiles of one building | Avoided so far by one 4K tile; softer than 2K tiles |
| A joint across a sidewalk or through a trunk | Always showed: paving, tone and trunk differ between tiles. One tile for the whole corner, with joints on plain asphalt and between leaves, was clean (2026-12-17) |
| Finding seams without the user | Works: measured and judged by Claude, about 20 real faults found and fixed in one 8K picture in three rounds (2026-12-17), several of them older than the last change |
| Objects at a zone's edge | A lamp arm was lost once; check each zone's edge against the old picture |
