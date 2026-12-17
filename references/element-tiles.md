# Element tiles: redraw any part of an image by tile and mask

The standard way to repair every flawed element of a Google Earth screenshot after its whole-image
pass: a building, vehicles, a yard, a construction site, a street, a sign. On any other image it is
a trial (SKILL.md › The exception): say so, and check the first tile's joint before making the rest.

Why it works: a tile is drawn at the model's full size for that part alone
([model-and-rook-call.md](model-and-rook-call.md) › Resolution), and the rest of the picture is
not redrawn at all.

The Hard rule holds (SKILL.md): every tile is cut from the untouched original and passes the model
once. A wrong tile is run again from the original. An outline pass gives a mask, never pixels.

## Steps
1. **Take the list of flaws** ([google-earth-screenshot.md](google-earth-screenshot.md)) with the user's
   remarks, and give each a tile. Put things that touch or
   share a ground in one tile, so that they come from one drawing. Two tiles do not know each other.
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

   This is still the original with its faults removed, not an AI result.
4. **Prompt:** the opening and ending of the whole-image pass, with the same light references, and
   one sentence per thing. Say what a puzzling shape really is: double walls on a roof came out
   right once they were called an unfinished swimming pool. Give the new design in full when the
   user asks for one, with "same footprint, no taller than now".
5. **Blend:** `scripts/blend_element_tiles.py elements.json result.jpg`; its fields are at the top of
   the script. Draw each zone round the new element **and** what is left of the old one. The script
   puts the joint outside the zone, where tile and picture agree best. Lay large things first and
   what stands in front last.
   - Tree with a loose outline: add `outline` from the segment model
     ([google-earth-screenshot.md](google-earth-screenshot.md) › Trees, step 4). Where the old crown
     sticks out beside the new one, enlarge the tile by about 5 %.
   - Thing with openings (a lift, a lamp post, railings): lay its surroundings by zone, then the thing
     itself by `cut_out`.
6. **Check at 100 %** along every joint, and for: things cut in half at a zone's edge (a lamp post, a
   trunk, a signal arm), lines that should run on (road markings, kerbs, cornices), tone steps on
   plain ground (lower `match_colours`), and garbled plates and signs.
7. **Small leftovers** (number plates, stickers, far signs): fill with the surface beside them, without AI.
8. **Log** each prompt, what was done to the crop, each place and zone, so that one tile can be run again.

If other layers are fitted to the picture (a cut edge, a render set into it), compare that edge
before and after: it must not move.

Tell the user which parts are invented: a tile draws a convincing building that may not exist.

Cost: $0.18 a tile, $0.18 an outline, $0.30 a 4K tile, at most. Ten elements with retries: about
$3.50 and an hour.

## Tested and open
Add a line after each use, so the method grows from evidence. Keep it general: no project names.

| Question | State |
|---|---|
| Many elements in one picture | Works: one 8K street view, ten tiles, approved by the user (2026-12-17) |
| Landscape or other views | Trees only, so far |
| Renders | Open. A render's geometry is exact: check first whether a tile keeps it |
| Photos | Open. Grain and lens blur of the tile may not match the photo |
| Zones drawn by hand | The slowest step. Open: zones from the segment model for buildings and vehicles |
| Neighbouring tiles of one building | Avoided so far by one 4K tile; softer than 2K tiles |
| Objects at a zone's edge | A lamp arm was lost once; check each zone's edge against the old picture |
