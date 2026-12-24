# Google Earth screenshot: from a 3D screenshot to a photograph

| In short | |
|---|---|
| **Use when** | a Google Earth 3D screenshot is to look like a photograph, as a background or by itself; or the trees or other parts of such a picture came out oily, blurry or melted |
| **Not for** | taking the screenshot (bc-google-earth skill); changing one thing and keeping the look of the capture ([one-element.md](one-element.md)) |
| **Into the model** | the whole screenshot at 5440 px wide; then crops of it at full size |
| **First round** | the structured prompt twice on Nano Banana 3 at `8K`, $1.20 at most |
| **Stops for the user** | after the first round, with the list of flaws, before any tile |
| **Then** | a tile for every flaw and every tree cluster, with an outline where it goes in without its ground: $0.36 each at most at `2K`; four to five tiles for the trees of a view |
| **Hands back** | the finished picture at the screenshot's own size, plus any rows of sky the pass got on top |

A Google Earth 3D screenshot is a scan: melted facades, lumpy trees, garbled signs. It takes three
steps: one whole-image pass, a list of what is still flawed, and tiles laid in by masks for
every tree (user, 2026-12-16) and every other flawed element (user, 2026-12-17: buildings, vehicles,
yards, construction sites, signs, streets), without being asked. No single pass gets all of it right.
Tested on two views (an open landscape with tree belts, a street view) on Nano Banana 3, checked
2026-12-17. Say so when the user expects it to be automatic.

## What replaces the normal steps
| Normal step | Here |
|---|---|
| 1 inventory, 2 spec | the same, for the whole picture |
| 3 ladder, 4 run | The whole-image pass, below |
| 5 check | the same, then The list of flaws and its review gate |
| 6 retry | tiles: the flaws, then the trees, then the joint review |
| 7 deliver | the same |

## Why trees need their own method
- **Nano Banana 3 draws at 2K and enlarges the rest** ([model-and-rook-call.md](../model-and-rook-call.md)
  › Resolution). In an 8K result a tree 600 px wide was drawn 200 px wide; its leaves are what the
  enlargement makes up: soft, oily, no twigs. No wording and no tree photo changes that, because
  neither reaches the enlargement.
- **Size on the picture decides the leaf detail.** The same far tree row was soft in every
  whole-image run and sharp in every tile, also with the prompt cut to "the trees are natural
  green trees" and no tree photo.
- **Being free of the scan's shape is needed, but not enough.** Trees that trace the scan's lumps
  are the worst case, and whether the model traces them is chance (two of five runs of one prompt).
- **Description and tree photos decide the species, not the sharpness.** Without them a eucalyptus
  row came back as ordinary broadleaf trees, just as sharp.
- **Leaf size follows the drawn size, not the words.** The model draws leaves at about one size in
  pixels. Far trees with coarse or streaky leaves are fixed by drawing a smaller crop larger and
  reducing it (step 3), not by describing them as far.

A real aerial photo at this scale shows clumps of leaves, dark gaps, limbs and a ragged outline,
not single leaves. That is the goal.

## The whole-image pass
It gives light, sky, buildings, ground and framing. It follows the normal way (SKILL.md)
with these differences:
- **Model and tries:** Nano Banana 3 only, the structured prompt run twice. GPT Image returns
  about 1088 px and moved the framing in two of three tries; and which trees get traced is chance,
  so two runs of one prompt show more than three wordings. The try the user picks is the `base`
  of the tiles.
- **Input:** the screenshot at 5440 px wide. At full size the model copies the scan's defects.
- **Output:** `8K`, not the tier the Resolution table gives for a 5440 px input: the finished
  picture has the screenshot's own size, and the tiles are cut at that size.
- **Light references:** pictures the user gave for the time of day and light, such as the render this
  background is for. Every tile gets the same ones. Without any, describe the light in words, leave the
  sentence about them out of the tile prompt. The tile prompt below is for two light pictures and two tree
  photos: name the images by the number and order really attached.
- **Opening:** "Turn the first image, a Google Earth 3D capture, into a sharp real aerial photograph
  of the same place, with every melted surface rebuilt straight and clean."
- **Each tree cluster gets one sentence** with its build ("layered branches carrying tufts of long
  needles, with dark gaps between the branch layers"), also when tiles will replace it: the tiles
  go over these trees, and a tree drawn with a real shape gives a cleaner edge than a traced lump.
- **Broken scan fragments of a tree:** describe a full, healthy tree, or "removed: open ground".
  Described as a thin tree, the model copies the fragments.
- **Text:** the scan's text comes back garbled. Unless the user wants a sign kept, end with "Every
  facade, rooftop sign, shop front, street sign, vehicle, banner and road surface is plain and
  blank, without letters, numbers or logos." A sign to keep is quoted exactly instead
  ([prompt-writing.md](../prompt-writing.md) rule 11) and checked in a crop.

## The list of flaws
Cut the picked try into full-size crops that cover the whole picture, not only the parts the user
named, and compare each with the screenshot. List every fault with its place:

| Look at | Typical faults |
|---|---|
| Buildings, roofs | melted or wavy walls, torn roofs, floating fragments, double walls, storeys added |
| Vehicles | bent, merged, half a car, hovering, motion ghosts |
| Yards, lots, sites | debris, sheets, ragged fences, loose or sagging mesh, odd machines |
| Street | broken lines, signals with two lamps lit, stumps, half lamp posts |
| Text | signs, plates, road words, stickers, vehicle graphics |
| Trees | all of them (next section), also bare or brown ones |

**Review gate: stop here.** Show the user the picked try and the list, with your proposal for anything that
would be invented (a new shop front, a finished building), and wait for their feedback before drawing any
tile (user, 2026-12-17: keep this gate). Their remarks on the first round decide what the tiles have to do,
and the tiles are most of the cost. A user who names one fault ("the trees look oily") before seeing the
list still gets the whole list first; when the list has had its yes, later remarks go straight on from
there. After the yes:
1. the flaws, large things first → [tile-and-mask.md](../tile-and-mask.md); the prompt is the opening and
   ending of the whole-image pass, with the same light references, and one sentence per thing;
2. the trees; a street or yard tile that already shows its trees well covers those too;
3. what stands in front of everything, last;
4. the joint review, until one round is clean → [joint-review.md](../joint-review.md).

## Trees: tile, mask, composite
Use it whenever the screenshot has trees. [tile-and-mask.md](../tile-and-mask.md) › The rule for tiles holds.

The steps below are for belts and rows. A single near tree, or one whose tile shows other ground than the
picture, goes in with `blend_element_tiles.py` by outline ([tile-and-mask.md](../tile-and-mask.md) › By zone
or by outline): its edge stays clean at 400 %.

1. **List every tree cluster** in the screenshot: belts, rows, single trees, palms, trees between
   buildings, far ones too. Every cluster gets a tile, also one that already looks sharp in the
   whole-image pass (user, 2026-12-16), so all trees of a picture are made the same way. Belts and
   rows go into rows of tiles, a single tree in front of them into a tile of its own, laid in
   last (`single_trees`).
2. **Cut tiles** from the screenshot at its full size, never from an AI result: `scripts/cut_tiles.py
   screenshot.jpg tiles/ --top <row>`. A tile is 2720 x 1530 px, the size Nano Banana 3 draws at 2K, so one
   drawn pixel is one final pixel. Tiles in a row overlap by about 900 px; the blend needs that width to cut
   between crowns. A tree taller than a tile gets an upright one: `--box <left> <top> 1530 2720 --name
   <tree>`, run at ratio 9:16. The script prints each tile's `left` and `top` for `blend.json`. They are in
   the finished picture's pixels: the screenshot's, plus the rows of sky the whole-image pass got on top to
   reach a ratio the model offers (`--rows-added-on-top`). `size_px` in `blend.json` is that same size:
   screenshot width, screenshot height plus those rows. **A crown whose scan shows streaks or lumps:** blur
   inside it first ([tile-and-mask.md](../tile-and-mask.md), step 3). In a side-by-side test the same trees
   came back streaky from the raw crop and natural from the blurred one.
3. **Run each tile** on `google/nano-banana-3`: resolution `2K`, the tile's ratio, thinking high,
   the same light references as the whole-image pass, plus the tree photos of that tile. Prompt,
   one line (a different sentence for the same species in two tiles gives two species):

   ```text
   Turn the first image, a crop of a Google Earth 3D capture, into a sharp real telephoto photograph of the same place, with every melted surface rebuilt straight and clean. Images two and three show the time of day and light only: <the light of the whole-image pass>.
   Images four and five show the real trees only: <what each photo shows>.
   The trees in the first image are a failed 3D scan, lumpy shells with flat facets; keep only where each tree stands, its height and its outline, and rebuild each one as a real tree, with separate leaves, twigs and branches visible.
   <One sentence per cluster: where, species, trunk, branch build, leaf colour; "every tree in full green leaf, none bare or brown".>
   <One sentence for the ground between and under the trees, one for the buildings behind.>
   Keep the camera, framing and crop exactly, and the position, outline and height of every building and tree. Every surface is plain and blank, without letters, numbers or logos. Add nothing else.
   ```

   - **Far trees with coarse or streaky leaves:** cut a crop of half the size around them
     (`cut_tiles.py ... --box <left> <top> 1360 765 --name <cluster>`), run it at `2K` (twice the final size) and
     list it under `patches` with `"drawn_scale": 2` and the printed `left` and `top`.
   - **A sign the user wants kept:** quote it in every tile that shows it, in place of "plain and
     blank" for that surface; it can show through the gaps between trunks.
   - **Dark ground between far trunks:** name it ("dark bare earth, a low clipped hedge and
     straight dark trunks, nothing else between the trunks"), or the scan's shards stay there.
4. **Outline each finished tile** → [model-and-rook-call.md](../model-and-rook-call.md) › Outlines. The prompt:
   - Belt: "Every tree, palm and shrub in the picture, with crowns, fronds, limbs and trunks down
     to the ground or to the roof they stand behind. Nothing else: no lawn, no roads, no cars, no
     buildings, no hills, no sky."
   - One tree: "The one large tree in the foreground that stands beside the path: its whole crown
     with every leaf and twig at the outline, and its trunk down to the ground. Nothing else: no
     lawn, no path, no trees behind it."
5. **Blend:** write `blend.json` (its fields are listed at the top of `scripts/blend_tree_tiles.py`) and run
   `scripts/blend_tree_tiles.py blend.json result.jpg`. It cuts neighbouring tiles along the path where they
   differ least, matches their colours to the whole-image pass and blends in frequency bands, so no joint is
   blurred. What it takes from a tile: the trees inside their outline, the openings between trunks and limbs
   up to `trunk_gap_px`, and what the tile shows where a soft old tree stuck out beside the new one, up to
   `old_tree_reach_px`. Everything else stays that of the whole-image pass; within about 60 px of the trees
   its tone is evened towards the tile's.

   | Scene | `trunk_gap_px` | `old_tree_reach_px` | `new_tree_reach_px` |
   |---|---|---|---|
   | Trees before ground and sky (park, landscape) | 61 | 60 | leave out |
   | Street: cars, lamps and facades between and before the trees | 9 | 20 | 25 |

   - **Belt tiles** are landscape tiles of one row. Any other tile (upright, double size, a
     second row) goes under `patches` or, for one tree, `single_trees`.
   - **A cluster whose tile does not fit** (its trees cover a building that stands before them):
     run the tile again first; if it still does not fit, tell the user, then `leave_out`.
6. **Check at 100 %:** along each cut between tiles, the tree tops against buildings and sky, the
   ground between trunks, lamp posts and signals in front of crowns, the same species on both sides
   of a cut, and every sign in the tiles' reach for garbled text. A fault inside one tile is fixed
   by running that tile again from the screenshot with one more sentence, never by a pass over
   the result.
7. **Log** as in [tile-and-mask.md](../tile-and-mask.md), step 9.

| Step | Cost, quoted maximum | Time |
|---|---|---|
| Whole-image pass, 8K | $0.60 per run, two runs | 2 to 4 min each |
| Tile and outline | [tile-and-mask.md](../tile-and-mask.md) › Cost; four to five tiles for the trees | about 1 min each |
| Blend | free | 1 to 2 min |

## Limits
- **Tiles do not know each other:** a cut hides the border between two tiles, not a change of
  species or of tone across it.
- **Where an old tree was larger than the new one,** tile ground fills the rest and can show as a
  faint patch.
- **A single tree** is laid on the whole-image pass's ground without its own earth ring or shade.
- **In a street** trees of middle size in the picture gain most and the nearest ones little; a
  tile of a tall palm or of trees behind buildings can break trunks or cover a building. Check
  those at 100 % first, and use `leave_out` only after telling the user.
- What the tiles do not cover stays as the whole-image pass drew it, so the list of flaws decides
  how good the picture gets.
