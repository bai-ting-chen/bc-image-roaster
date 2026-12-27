---
name: bc-image-roaster
description: >-
  Quick AI edits of an existing image (render, viewport capture or photo) with Nano Banana 3 and
  GPT Image 2.6 through Rook. Use whenever the user wants to change something in an image (swap, add or
  remove an object, change a material, planting, sky, light or season, add people), asks to "roast",
  enhance, touch up or AI-edit a picture, or hands over an image-edit prompt to tighten, even if they do
  not name the skill or the model: three prompts on two models, checked, on one compare sheet for the
  user to pick. Also for the cases with a way of their own: turn a Google Earth 3D screenshot into a
  photograph, or mend its oily trees and melted buildings; change only one element by clip mask while
  the rest of the picture stays exactly as it is; finish a render part by part through its own masks,
  each part with its own prompt; make something look exactly the same in several images;
  take glare or hard sun off a cut-out person; make the tree bark in a finished render look real. Not for
  taking the Google Earth screenshot itself or for rendering.
---
<!-- bc-image-roaster-skill-loaded-marker -->

# bc-image-roaster

Light, fast edits on top of an existing image. The core is the prompt, because the user writes
rough English (not their first language). The normal way redraws the whole image in one pass and fights
drift with wording, checking and retries. A few kinds of request have a way of their own.
Read the reference named in the step you are in.

## Hard rule: the original goes in, once per prompt
Every AI edit starts from the untouched original image and passes it through the model once. When the
result is not right, change only the prompt and send the original again.

- Never send an AI result back in, whole or cropped, for any reason: not for a small local fix, a
  follow-up, a repair, or an upscale.
- The original goes in whole. Do not crop a part, edit it and lay it over the image, except in a way (next
  section) that works with tiles. Prepared without AI (resized, laid on a plain ground, a fault cleaned out
  of a crop) it is still the original.
- A finished drawing may go in once more only for its outline. That pass gives a mask, and no pixel of it
  enters the picture.
- Only the user can lift this, by asking for exactly that in the request ("run try 2 through the model
  again"). "Make it sharper" or "fix the car" does not lift it. Before a lifted run, say in one line what it
  costs, drift and an over-processed look, and that a run from the original is the other choice. Then one
  run, checked against that try and the original.

Why: every pass redraws the whole picture a little. Passes on top of passes drift away from the
original and build up an over-processed look that cannot be taken out again. With one pass, every
result is one step from the original, however many rounds it took to get the prompt right.

## Choose the way
Decide by what the user wants to come out, not by what is in the picture. Take the first row that fits, say
which one it is, and read its page: it says what replaces the normal steps, how many images and what they
cost. When none fits, take the normal way; it needs none of these pages.

| What the user wants | Way |
|---|---|
| one thing exactly the same in several images of one view | [Same element across images](references/ways/same-element-across-images.md) |
| the light on a cut-out photograph of a person mended: glare, hard sun, a small shadow on the body | [Light on a photographed person](references/ways/photographed-person-light.md) |
| real-looking bark on a tree in a render | [Tree bark in a render](references/ways/tree-bark.md), done by the bc-archviz skill |
| a render finished in many parts at once, each by its own mask and prompt ("split it into elements", "tree, roof snow, ground and trail each with its own prompt", "run the element set on the new render") | [Picture by elements](references/ways/picture-by-elements.md) |
| one thing changed and every other pixel left as it is ("clip mask", "don't touch anything else", "the rest of try 4 stays"); the light on one person who is already in the picture | [One element](references/ways/one-element.md) |
| a Google Earth 3D screenshot turned into a photograph, or the oily trees and melted parts of that photograph mended | [Google Earth screenshot](references/ways/google-earth-screenshot.md) |
| anything else, and always a change of the whole image's light, sky or season | the normal way, below |

"Keep the rest" said in passing is the normal way: its wording and its check look after the rest. If it is
not clear whether the rest may be redrawn, take the normal way and name one element by mask as the other choice.
Taking the Google Earth screenshot itself is the bc-google-earth skill's work.

## Prerequisites
- Rook 1.9.0 or later connected (`rhino_ping` returns pong); `google/nano-banana-3` and
  `openai/gpt-image-2.6/flare` listed by `rhino_image_models`, for outlines also
  `google/nano-banana-3/segment`.
- Python 3.11 with Pillow for the scripts; numpy, scipy, OpenCV and pymatting as well for the
  tile scripts. Where they are not installed:
  `uv run --no-project --with pillow --with numpy --with scipy --with opencv-python --with pymatting python -I <script>`
- The input image on disk; any reference image (an object to insert) on disk too.

## The normal way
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
   adds; warn when the image holds small text, or the user wants an exact tone
   ([result-check-and-retry.md](references/result-check-and-retry.md) › Pass, retry, escalate). Then go on
   without waiting.
4. **Run** each of the three prompts on both `google/nano-banana-3` and `openai/gpt-image-2.6/flare`: six
   calls through Rook on the prepared input, with the defaults under Parameters →
   [model-and-rook-call.md](references/model-and-rook-call.md).
5. **Check and recommend:** check each of the six tries, the change and the preservation
   separately, from full-size crops against the inventory; the drift number only says where to
   look. Put the input and the six tries on one compare sheet, then recommend one with its reasons
   and name what each got wrong → [result-check-and-retry.md](references/result-check-and-retry.md).
   Stop here: the user reviews the sheet and picks.
6. **Retry** by changing the prompt only (Hard rule), starting from the wording of the try the user
   picked. Name each failure, fold its fix into the prompt, send the original once, check. Keep a
   list of the parts that already pass, so the new prompt still protects them. Retries run on the
   picked try's model. When one or more parts of a large image keep failing, offer
   [one element](references/ways/one-element.md) for them, as a trial. When to stop and ask the user →
   [result-check-and-retry.md](references/result-check-and-retry.md) › Protect what passed.
7. **Deliver** the chosen image, the compare sheet of the input and every try, and one line per
   try; then delete prepared copies and crops.

A prompt the user hands in: it takes the simple rung as given; write the structured and detailed
rungs from it in steps 1–3, show all three, then run them unless the user said not to ("only make my prompt
better"). Without an image there is no inventory: keep to what the user named, and leave the rest in brackets.

A follow-up edit, small or large, is one more Change line in the same prompt, run on the original (Hard
rule). When the rest of the picked try has to stay exactly as it is: [one
element](references/ways/one-element.md).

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
| The ways, and how to add one | `references/ways/`, `references/ways/adding-a-way.md` | — |
| Tiles: the rule, cutting, cleaning the crop, zone or outline, laying in, what is tested | `references/tile-and-mask.md` | `scripts/cut_tiles.py`, `scripts/blend_element_tiles.py` |
| A render in elements, zones from its own masks | `references/ways/picture-by-elements.md` | `scripts/prepare_element_crops.py`, `scripts/lay_in_mask_elements.py`, `scripts/element_set.py`; an approved edit onto a changed render: `scripts/carry_to_changed_render.py` |
| Rows of tree tiles in a Google Earth picture | `references/ways/google-earth-screenshot.md` | `scripts/blend_tree_tiles.py`, `scripts/tile_seams.py` |
| Review of every joint between tiles, and how to fix what shows | `references/joint-review.md` | `scripts/review_joints.py`, `scripts/joint_faults.py` |
| Shared by the tile scripts | — | `scripts/band_blend.py`, `scripts/masks.py`, `scripts/image_files.py` |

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
folder. A new special case: [adding-a-way.md](references/ways/adding-a-way.md).
