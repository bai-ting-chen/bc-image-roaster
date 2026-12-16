---
name: bc-image-roaster
description: >-
  Quick AI edits of an existing image (render, viewport capture or photo) with Nano Banana 3 and
  GPT Image 2.6 through Rook: turns the user's rough request into three edit prompts from simple to
  detailed, runs each on both models, checks the six results for the change and for drift, puts
  them on one compare sheet with a recommendation for the user to pick, and retries from the pick. Use
  whenever the user wants to change something in an image (swap or remove an object, change a material, planting, sky,
  light or season, add people), asks to "roast", touch up or AI-edit a picture, or hands over an
  image-edit prompt to tighten, even if they do not name the skill or the model. Also the way to turn a
  Google Earth 3D screenshot or capture into a photograph (a photographic background for a render or
  collage), also when the trees of such a picture came out oily, blurry or without leaves at full
  zoom: one whole-image pass, then its trees by tiles, masks and compositing.
---
<!-- bc-image-roaster-skill-loaded-marker -->

# bc-image-roaster

Light, fast edits on top of an existing image. The core is the prompt, because the user writes
rough English (not their first language). By default no compositing or masking: drift is fought
with wording, checking and retries. The one exception is the trees of a Google Earth screenshot.
Read the reference named in the step you are in.

## Hard rule: the original goes in, once per prompt
This is the default for every edit. Every AI edit takes the whole, untouched original image as its primary image and passes it through
the model once. When the result is not right, change only the prompt and send the original again.

- Never send an AI result back in, whole or cropped, for any reason: not for a small local fix, a
  follow-up, or an upscale.
- Never crop a part, edit it and lay it over the image.
- Only the user can lift this, by asking for it in that request. One case is lifted for good:
  the exception below.

Why: every pass redraws the whole picture a little. Passes on top of passes drift away from the
original and build up an over-processed look that cannot be taken out again. With one pass, every
result is one step from the original, however many rounds it took to get the prompt right.

### The exception: trees in a Google Earth screenshot
It covers Google Earth 3D screenshots only; a soft tree in a render or a photo is still a
one-pass edit. Whenever such a screenshot has trees, make its trees by tile, mask and composite,
not by the whole-image pass alone (its first step leaves a cluster that is already sharp at
100 % as it is) → [google-earth-screenshot.md](references/google-earth-screenshot.md).
Why: Nano Banana 3 draws at 2K and only enlarges to 4K and 8K, so trees come out soft and oily in
any whole-image pass, whatever the prompt; drawn as tiles at full pixel size they get real
leaves and twigs.

The rule's purpose holds inside the exception:
- Every tile is cut from the untouched screenshot and passes the model once. A tile that is not
  right is run again from the screenshot with a changed prompt.
- A finished tile passes the model once more only for its tree outline, which is used as a mask;
  so may a crop of the whole-image pass around a tree that is to stay in front of the tiles. No
  pixel of an outline pass enters the picture.
- No pass ever changes, sharpens or repairs an AI result.
- What is laid in is planting: trees, palms and shrubs, the openings between their trunks and
  limbs, and what a tile shows where an old tree was larger. Never a building, vehicle, sign or
  stretch of ground for its own sake.

## Prerequisites
- Rook 1.9.0 or later connected (`rhino_ping` returns pong); `google/nano-banana-3` and
  `openai/gpt-image-2.6/flare` listed by `rhino_image_models`.
- Python 3.11 with Pillow (no numpy needed) for the scripts; numpy and OpenCV as well for the
  tree scripts of a Google Earth screenshot, and `google/nano-banana-3/segment` listed.
- The input image on disk; any reference image (an object to insert) on disk too.

## Workflow
A Google Earth screenshot: read [google-earth-screenshot.md](references/google-earth-screenshot.md)
first. Its whole-image pass runs by the steps below; its trees follow that page.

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
| Google Earth screenshot: whole-image pass, trees by tile, mask and composite | `references/google-earth-screenshot.md` | `scripts/cut_tiles.py`, `scripts/blend_tree_tiles.py` (uses `tile_seams.py`, `band_blend.py`, `tree_masks.py`, `image_files.py`) |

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
