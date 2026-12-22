---
name: bc-image-roaster
description: >-
  Quick AI edits of an existing image (render, viewport capture or photo) with Nano Banana 3 and
  GPT Image 2.6 through Rook: turns the user's rough request into three edit prompts from simple to
  detailed, runs each on both models, checks the six results for the change and for drift, puts
  them on one compare sheet with a recommendation for the user to pick, and retries from the pick. Use
  whenever the user wants to change something in an image (swap or remove an object, change a material, planting, sky,
  light or season, add people, take glare or hard sun off a cut-out person), asks to "roast", touch up or AI-edit a picture, or hands over an
  image-edit prompt to tighten, even if they do not name the skill or the model. Also the way to turn a
  Google Earth 3D screenshot or capture into a photograph (a photographic background for a render or
  collage), also when the trees of such a picture came out oily, blurry or without leaves at full
  zoom: one whole-image pass, then its trees and every other flawed element (melted buildings, distorted
  cars, shabby yards, construction sites, garbled signs) by tiles, masks and compositing. Also when
  something must look exactly the same in several images (the same people in a day and a night version).
---
<!-- bc-image-roaster-skill-loaded-marker -->

# bc-image-roaster

Light, fast edits on top of an existing image. The core is the prompt, because the user writes
rough English (not their first language). By default no compositing or masking: drift is fought
with wording, checking and retries. Two cases use tiles and masks: a Google Earth screenshot, and
any images in which an element must stay identical.
Read the reference named in the step you are in.

## Hard rule: the original goes in, once per prompt
This is the default for every edit. Every AI edit takes the whole, untouched original image as its primary image and passes it through
the model once. When the result is not right, change only the prompt and send the original again.

- Never send an AI result back in, whole or cropped, for any reason: not for a small local fix, a
  follow-up, or an upscale.
- Do not crop a part, edit it and lay it over the image, except by the tile method below.
- Only the user can lift this, by asking for it in that request. Two cases are lifted for good:
  the exceptions below.

Why: every pass redraws the whole picture a little. Passes on top of passes drift away from the
original and build up an over-processed look that cannot be taken out again. With one pass, every
result is one step from the original, however many rounds it took to get the prompt right.

### Exception 1: a Google Earth screenshot, by tile and mask
After its whole-image pass, every tree (user, 2026-12-16) and every other flawed element (user,
2026-12-17: buildings, vehicles, yards, construction sites, signs, streets) is redrawn as a tile
and laid in by a mask. Do this without being asked → [google-earth-screenshot.md](references/google-earth-screenshot.md)
for the order of work and the trees, [element-tiles.md](references/element-tiles.md) for everything else.
Why: the scan is broken in many places at once, and no single pass gets them all right; Nano
Banana 3 also draws at 2K and only enlarges to 8K, so what is small in the picture stays soft. A
tile draws one part at full pixel size and leaves the parts that already pass alone.

### Exception 2: an element that must be identical across images, by tile and mask
For any kind of image (user, 2026-12-22). When the user wants an element to look exactly the same in
several images of one view, draw it once and lay that one drawing into each of them by the same mask →
[element-tiles.md](references/element-tiles.md) › Identical across images.
Why: two passes never draw the same thing twice, even with the same words, model and reference.

**All other edits of renders and photos stay one-pass edits.** When one or more parts of a large image
keep failing, offer the tile method as a trial, and note the outcome under "Tested and open" in
element-tiles.md.

The rule's purpose holds inside both exceptions:
- Every tile is cut from the untouched original and passes the model once. A tile that is not
  right is run again from the original with a changed prompt, or with its fault cleaned out of the
  crop without AI.
- A finished tile passes the model once more only for its outline, which is used as a mask.
  No pixel of that pass enters the picture.
- No pass ever changes, sharpens or repairs an AI result.

## Prerequisites
- Rook 1.9.0 or later connected (`rhino_ping` returns pong); `google/nano-banana-3` and
  `openai/gpt-image-2.6/flare` listed by `rhino_image_models`.
- Python 3.11 with Pillow (no numpy needed) for the scripts; numpy, scipy, OpenCV and pymatting as well
  for the tile scripts, and `google/nano-banana-3/segment` listed.
- The input image on disk; any reference image (an object to insert) on disk too.

## Workflow
A Google Earth screenshot: read [google-earth-screenshot.md](references/google-earth-screenshot.md)
first. Its whole-image pass runs by the steps below; its trees and flawed elements follow that page.

A cut-out photograph of a person whose light is to be fixed: the steps below, with
[prompt-templates-per-edit.md](references/prompt-templates-per-edit.md) › Light on a photographed
person for the input, the wording, the check and the cutout to hand back.

1. **Read the image** at full size into a scene inventory: every target, look-alike and at-risk
   item, and the geometry a redraw could get wrong → [scene-inventory.md](references/scene-inventory.md).
2. **Edit spec:** what changes, what stays, anchors for size and position. Take the user's words at
   their full scope. Ask back only when the request and the image disagree (count, which object) or
   a word has two readings (evening: dusk or night); otherwise decide and say what was decided.
3. **Prompt ladder:** write the same spec as three prompts, from simple to detailed (simple,
   structured, detailed) → [prompt-writing.md](references/prompt-writing.md) › Prompt ladder,
   [prompt-templates-per-edit.md](references/prompt-templates-per-edit.md). One spec, three
   wordings: what differs is how much the words control, so the sheet shows which level this edit
   needs. Show the three prompts as they will be sent, with one plain-English line each on what it
   adds; warn when the image holds small text.
4. **Run** each of the three prompts on both `google/nano-banana-3` and
   `openai/gpt-image-2.6/flare`: six calls through Rook on the prepared input, with the defaults
   under Parameters →
   [model-and-rook-call.md](references/model-and-rook-call.md).
5. **Check and recommend:** check each of the six tries, the change and the preservation
   separately, from full-size crops against the inventory; the drift number only says where to
   look. Put the input and the six tries on one compare sheet, then recommend one with its reasons
   and name what each got wrong → [result-check-and-retry.md](references/result-check-and-retry.md).
   Stop here: the user reviews the sheet and picks.
6. **Retry** by changing the prompt only (Hard rule), starting from the wording of the try the user
   picked. Name each failure, fold its fix into the prompt, send the original once, check. Keep a
   list of the parts that already pass, so the new prompt still protects them. Retries run on the
   picked try's model. When to stop and ask the user →
   [result-check-and-retry.md](references/result-check-and-retry.md) › Protect what passed.
7. **Deliver** the chosen image, the compare sheet of the input and every try, and one line per
   try; then delete prepared copies and crops.

A prompt the user hands in: it takes the simple rung as given; write the structured and detailed
rungs from it in steps 1–3, show all three, then run them unless the user said not to.

A follow-up edit, small or large, is one more Change line in the same prompt, run on the original
(Hard rule).

## Parameters
| Parameter | Default | Where |
|---|---|---|
| model | ladder: `google/nano-banana-3` and `openai/gpt-image-2.6/flare`; retries: the picked try's model | model-and-rook-call.md |
| resolution | NB3: the smallest tier (`2K`, `4K`, `8K`) at least as large as the input; GPT: `image_size` `auto` | model-and-rook-call.md |
| aspect_ratio | the input's ratio, or `auto` | model-and-rook-call.md |
| thinking_level | NB3: `high` | model-and-rook-call.md |
| prompt ladder | 3 prompts (simple, structured, detailed) × 2 models = 6 tries | steps 3–4 |
| retry cap | 5 tries after the ladder | step 6 |
| drift review threshold | 3 % per region | result-check-and-retry.md |

## Repository map
| Topic | Reference | Code |
|---|---|---|
| Scene inventory | `references/scene-inventory.md` | — |
| Template, prompt ladder, rules, failure → prompt fix | `references/prompt-writing.md` | — |
| Templates per kind of edit | `references/prompt-templates-per-edit.md` | — |
| Model choice, input preparation, the Rook call | `references/model-and-rook-call.md` | `scripts/prep_input.py` |
| Judging a try, recommending one, drift per region | `references/result-check-and-retry.md` | `scripts/compare.py` |
| Compare sheet | `references/result-check-and-retry.md` | `scripts/sheet.py` |
| Google Earth screenshot: whole-image pass, list of flaws, trees by tile, mask and composite | `references/google-earth-screenshot.md` | `scripts/cut_tiles.py`, `scripts/blend_tree_tiles.py` (uses `tile_seams.py`, `band_blend.py`, `tree_masks.py`, `image_files.py`) |
| Review of every joint between tiles, and how to fix what shows | `references/joint-review.md` | `scripts/review_joints.py` (uses `joint_faults.py`) |
| Any other element by tile and mask: cleaning the crop, zones, joints; identical across images | `references/element-tiles.md` | `scripts/cut_tiles.py`, `scripts/blend_element_tiles.py` |

Run a script with `python -I <skill>/scripts/<name>.py --help` for its arguments.

## Example output
A work folder `<yymmdd>-<short-name>/` inside the folder that holds the input image, so the tries sit
next to the image they came from. It holds the ladder `try-01-simple-nb3.png`,
`try-02-simple-gpt.png`, `try-03-structured-nb3.png`, `try-04-structured-gpt.png`,
`try-05-detailed-nb3.png`, `try-06-detailed-gpt.png`, any retries `try-07-<model>.png` …,
`sheet.jpg` (input and every try side by side, each labelled with rung, model and verdict) and
`log.md` (request, inventory, each prompt, each check, the recommendation, the user's pick).

## Changing this skill
The repo is public (`github.com/bai-ting-chen/bc-image-roaster`). Pull before editing
(`git pull --ff-only origin main`); commit as `bai-ting-chen` / `baitingchen.arch@gmail.com`.
Add only what holds for any image: prompt rules, failure → fix rows in prompt-writing.md, model facts
with their check date. Never project images, names or paths; one edit's results stay in its work
folder.
