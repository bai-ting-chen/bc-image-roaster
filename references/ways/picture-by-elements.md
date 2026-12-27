# Picture by elements: finish a render part by part, each with its own mask and prompt

| In short | |
|---|---|
| **Use when** | a render is to read as a photograph in many parts at once (snow, ground, planting, trees), it comes with masks of its classes and objects, and one prompt for all of it failed or would (user, 2026-12-25: split the picture into elements, send each through a prompt aimed at its own problem, put them back together; the look was approved on 2026-12-26) |
| **Not for** | one thing: [one element](one-element.md). A picture without masks from its scene: one element, with polygons. Light, sky or season of the whole picture: the normal way |
| **Into the model** | one crop for each element, cut from the untouched render and cleaned or painted without AI |
| **First round** | one tile for each crop on Nano Banana 3 at `2K`, $0.18 at most each; an object in two tiles counts twice, a figure laid in by its outline needs the outline as well. About $2 for ten elements. Say before the first round that several rounds follow: the first use took about sixty tiles until the user approved the picture |
| **Stops for the user** | after the first full lay-in, and after every round |
| **Hands back** | a `.png` of the render's size, the mask of what was changed, and `element-set.json`, with which the run repeats on a later render of the view |

The render stays the source of truth: camera, building, amounts and every pixel outside the masks are its
own. The edit gives what a model could not: fine form and surface.

## What replaces the normal steps
| Normal step | Here |
|---|---|
| 1 inventory, 2 spec | the list of elements (step 2) |
| 3 ladder, 4 run | one prompt for each element, on its own crop |
| 5 check | each element beside its photograph, then the whole picture (Check) |
| 6 retry | for one element at a time: change its crop first, then its prompt. Every other element keeps its tile |

## Steps
1. **Masks from the scene.** One grey picture for each class (white = the class) and one for each object
   that is redrawn whole. Draw none by hand: the classes are everywhere in the picture. With the bc-archviz
   skill they come with the render (Together with bc-archviz).
2. **List the elements** in `element-set.json`, one for each thing that has a fault of its own. Fields: the
   top of `scripts/lay_in_mask_elements.py` and `scripts/prepare_element_crops.py`. For each element write:

   | | |
   |---|---|
   | its fault | in a few words, as a stranger would name it ("a row of equal peaks where snow meets the boards") |
   | its photograph | one real photograph of that part, to judge the result by. It is not sent to the model |
   | its zone | class masks cut by boxes; for a contact (snow against a wall, a trunk in the ground) only the band each side of the line |
   | its crop | the scale at which it is drawn (step 4), and what is cleaned or painted first (step 5) |
   | its prompt | aimed at that fault (step 6) |
   | its finish | how it is fitted to the picture's air (step 8) |

   **An object goes with what is attached to it:** a tree with its snow, needles and bark, by a mask of the
   whole object. With only the snow on a tree redrawn, the joint lay inside the tree: new snow beside old
   forms, crisp snow on muddy needles.
3. **Write down what stays as rendered,** and give the model no tile for it. Things far away in haze were
   better as rendered: redrawn they came back crisper than the air allows. **A tile changes everything it
   shows:** a tile of a wall foot drew a shrub beside the step that stood in it, and a tile of a roof drew
   a cap on its flue. So each thing in a tile is either an element with its own zone and prompt, or it is
   kept out of the zone (`not_boxes`, which no soft edge crosses) and named in the prompt as what must not
   appear.
4. **Scale.** The size at which something is drawn sets its detail
   ([model-and-rook-call.md](../model-and-rook-call.md) › Resolution).

   | Element | Crop |
   |---|---|
   | Small things and contacts (a step, the foot of a trunk or wall) | their own tile, drawn at three to four times the picture's size |
   | Something tall with a fine rim (a tree against the sky) | two tiles, each drawn at about 1.6 times; one tile near the picture's size was too soft |
   | Open ground | at about twice |

   A crop lies inside the picture; one that ran over the edge was sent in another shape and came back stretched.
   Things that touch share a tile.
5. **Clean or paint the crop** by [tile-and-mask.md](../tile-and-mask.md) step 3. The model copies the forms it is shown, so the best ground is the
   scene rendered once more **without the element** (without the drawn snow, without the plants), with soft placeholders painted in where it belongs.
   Set against the full render, that extra one also gives the element's mask; it holds the element's reflections too, so keep glass and gloss out.
   `scripts/prepare_element_crops.py element-set.json` cuts the crops with the plain steps (blur, contact
   line, placeholder); depth or a pose is painted into the written crop afterwards. What `keep` names (a
   person, a car) stays the render's pixels in every crop.
6. **Prompt** for each element by [prompt-writing.md](../prompt-writing.md), opened with "Edit the supplied
   crop of an architectural render so that ... reads as a photograph." Then:
   - what the crop shows, and what a placeholder or a sketch in it stands for ("the soft blurred white shapes
     mark where snow lies", "the dark side is the shaded wall of a trench");
   - the change as a description of the real thing, with the amount held ("the same total amount as the
     placeholder shows, no more and no less");
   - the fault by name, as what must not come back ("no row of equal peaks, waves or scallops"), and what must
     not be added there ("nothing grows beside the step");
   - the Keep line: what touches the element, the framing and crop, the light and the tone.
7. **Run** each crop once on `google/nano-banana-3`, the crop's ratio, thinking high.
8. **Lay in:** `scripts/lay_in_mask_elements.py element-set.json result.png changed.png`.
   - **Order:** large and far first, what stands in front last. A later element owns its whole zone, and
     its soft edge lies outside it. One element is one drawing: two tiles cross-faded over one small thing
     left ghost twigs.
   - **Tone** is the render's: the script fits every tile's broad tone to it. `tone_inside` for surfaces
     whose tone is to stay (ground, a roof); without it for an object that may come back darker or lighter.
   - **Grain:** one `grain_group` for all elements of one surface, so that ground drawn in four tiles has one
     grain; it is measured tile by tile and changed by 0.6 to 1.6 times at most. A tile further off is
     named by the script: draw it again.
   - **Against the sky:** `own_outline_px`. The mask is the outline of the old object. Laid in by it, a
     redrawn tree looked cut out with a blurred mask, its sky tone showed as a glow, and slivers of the old
     outline stayed. Cut by its own drawing against the sky, the new needles and twigs form the edge.
   - **Into the air:** `finish`. A model draws near-black darks and saturated colour; a scene in haze has
     neither. `match_darks` lifts the darks to the render's, `saturation` and `soften_px` do the rest.
9. **When the render changes under an approved edit** (a material, damage, a sign; same camera): carry the edit over without a new model run.
   `scripts/carry_to_changed_render.py edited.png drawn-over.png present.png changed.png result.png` takes new matter as drawn, and everywhere else in the mask only
   its light and shade, as a factor on the present render (`--only brighter` for snow). For that keep, with every approved edit, the render it was laid
   into, rendered without what the edit replaced. Cut out by the mask alone, the soft edge of a drawing brings pieces of the old render back.
   Look where the thing under the drawing has changed: snow on a ledge that is gone hangs in the air.
10. **Keep the set.** For a later render whose elements must be drawn anew: copy `element-set.json`, point `original` and
   `mask_folder` at the new render, take `base` out (a base holds layers of the old render), and draw again
   the elements whose surroundings changed. A kept tile needs no new crop; look at each kept tile's zone
   in the new picture, since it was drawn for the old one.

## Check
- The script's own line: no pixel changed outside `changed.png` or on what is kept.
- Each element at full size beside its photograph: is its named fault gone, and is anything there that the
  render does not have?
- Outlines against the sky with the sky's contrast stretched (a window of about 30 grey levels): no glow,
  no arc of an old outline, no ring.
- The whole picture reduced to a quarter: what repeats shows there first. An even row of footfalls read as
  regular from afar although each was right close by.
- One air: sharpness and colour strength of neighbours. A crisp tree beside soft ones gives the edit away.
- `scripts/review_joints.py` does not read an element set; look along every zone's edge yourself.

## Limits
- Used on one winter render in overcast, misty light (2026-12-26). Sun, hard shadows and interiors: open.
- An element is a new drawing each time: it cannot be changed in part, and a second run differs in detail.
- A figure comes back whole: with the lower legs covered by snow colour in the crop, the model still showed
  them to the shin. A figure in a new pose was laid in last, by a script written for that figure, not by this skill's: the new figure by the
  outline of its own drawing (segment model), and where the old figure stood, the tile's own background in
  the base's tone, or the old arm and bag stay visible beside the new one. Look at the outline before use: it
  took snow and twigs behind the head along, and only the figure's own dark cloth in one solid piece was kept.
- The approved picture was not faultless at native size: the last judge still listed leftover discs and
  lobes of old forms, a cut edge, small holes and a faint halo. The user's approval was for the look.
- Two judges disagreed on the same redrawn thicket and roof surface, and agreed that the roof's lip was
  wrong: have each element judged against its photograph, not against the render alone.
- Variants of one view (other weather, other light) need the run again and will not match each other in
  detail.

## Together with bc-archviz
The render and its masks come from that skill; this way is the finishing step of its picture.
- **Before:** the scene gives what an edit cannot: amounts, depths, contacts that have a cause, and the
  masks. Depth that is missing in the render is cheaper to paint into a crop than to ask for in words, but
  a wrong amount belongs in the scene.
- **From it:** the picture, the masks of its classes and whole objects (its page
  `references/renderer/mask-passes.md`), and the photographs its study kept, to judge by.
- **Afterwards:** the result goes back as the finished still; the scene is not changed to match it.
- **Without that skill:** masks from any renderer serve, as grey pictures of the render's size.
