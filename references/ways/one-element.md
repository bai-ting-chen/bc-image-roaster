# One element: change it by mask, leave every other pixel alone

| In short | |
|---|---|
| **Use when** | the user wants one thing changed and every other pixel left as it is, in the original or in a try they picked (user, 2026-12-24: one of the skill's cases); the light on one person who is already in the picture; or parts of a large image that kept failing in the normal way, when the user takes the offer |
| **Not for** | light, sky or season of the whole image: the rest has to change with it, so take the normal way. Many parts of a render at once, with masks from its scene: [picture by elements](picture-by-elements.md) |
| **Into the model** | a crop around the element, cut from the untouched original |
| **First round** | one tile on Nano Banana 3, and its outline when it goes in without its ground: together $0.36 at most at `2K`, $0.60 at `4K`. Several parts: the same for each |
| **Stops for the user** | after the first result |
| **Hands back** | a `.png` of the base's size, checked to be the same as the base outside the part that may change |

It is a trial, to be called so, for the kinds of picture still open in [tile-and-mask.md](../tile-and-mask.md) ›
Tested and open: renders in general, and photos.

## What replaces the normal steps
| Normal step | Here |
|---|---|
| 1 inventory, 2 spec | for the element and what touches it, plus **what may change** (step 2) |
| 3 ladder, 4 run | one prompt, the structured rung, on one tile. When the user wants to choose between designs, one tile for each design |
| 5 check | the check below, with a before and after crop instead of the sheet of six |
| 6 retry | the same rules and limits, counted for each tile, with the passed list kept for it; or clean the crop instead of changing the prompt. GPT Image 2.6 is untested on tiles and moved the framing of two of three Google Earth screenshots: check the fit of its tile first |

## Steps
1. **Base:** the original, or the try the user picked. The script keeps the rest exactly for an 8-bit RGB
   picture. One with 16 bits, transparency or a colour profile would have to be converted first and lose
   that everywhere: say so and ask before anything is run. A picked try has to fit the original:
   [tile-and-mask.md](../tile-and-mask.md) › A try as base. If it does not, it cannot take a tile: say so,
   and offer the normal retry.
2. **What may change:** draw polygons around it, `may_change` in `elements.json`. Nothing outside them can change.
   Leave room for the joint, but no more than the request gives: for a new sofa fabric the sofa, not the
   floor. If the new or removed element would need another shadow or reflection and the user has not allowed
   that, say what will look wrong and ask.
3. **Zone or outline** ([tile-and-mask.md](../tile-and-mask.md) › By zone or by outline). By outline only
   the element's own pixels change, so prefer it when the outline of the thing stays. Something removed or
   made smaller goes by zone, because the ground behind it has to come along.
4. **No AI where the original is right:** a sign or a car that only the try got wrong can be laid back from the
   original's own crop, if the light still fits.
5. **Prompt:** the template for this kind of edit
   ([prompt-templates-per-edit.md](../prompt-templates-per-edit.md); a person's light:
   [photographed-person-light.md](photographed-person-light.md) › What to expect and Wording, with the real
   surroundings in place of the plain grey background), opened with "Edit the supplied crop of a [render /
   photo]." The Keep line names the framing and crop, the light, and what touches the element. For a Google
   Earth picture that is to stay a capture: "keep the look of the 3D capture"; for the photograph made from
   one: the opening of its tile prompt ([google-earth-screenshot.md](google-earth-screenshot.md) › Trees,
   step 3).
6. **Make, lay in and review** the tile by [tile-and-mask.md](../tile-and-mask.md), steps 2 to 9.

## Check
- The element at full size: the change, its shape, its edge, its light against its surroundings.
- The rest, on the file that is handed over, after any retouching: `scripts/review_joints.py` measures its
  joints and fails when one pixel differs outside `may_change` or in what stands in front. A place it lists
  as "cut at limit" shows the polygon's edge as a line: lower `reach_px`, or give the polygon more room
  where the request allows it.
- A render's straight lines run on through the joint; a photo's grain and blur match on both sides.
