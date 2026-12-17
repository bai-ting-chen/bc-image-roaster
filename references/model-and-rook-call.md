# Model and Rook call: which model, resolution, the call, limits

Checked 2026-12-13 on Rook 1.9.0. Prices change; quote the price from `rhino_image_estimate`,
not from this page.

## Which model
| Model id | Use | Max price per try | Time per call |
|---|---|---:|---:|
| `google/nano-banana-3` | every ladder prompt; retries when the picked try is NB3 | 1K $0.12 · 2K $0.18 · 4K $0.30 · 8K $0.60 | 2K and 4K ≈ 40 s · 8K ≈ 90 s |
| `openai/gpt-image-2.6/flare` | every ladder prompt; retries when the picked try is GPT | high quality $0.55 | under 2 min |
| `fal-ai/nano-banana-2` | fallback when a Nano Banana 3 job fails or the model is not listed | 2K $0.12 | 23–28 s |

The ladder runs on both: at 4K about 3 × $0.30 + 3 × $0.55 ≈ $2.55 at most per edit, before
retries. Why both: one model's look and its mistakes are not known in advance for a new edit, and
the second model shows what the first one could not do.

Why Nano Banana 3: on the same edit and prompt (remove pots, dark terrazzo floor with an inlay
pattern) it made every change NB2 and Pro had missed, changed the untouched regions least (drift
under 2.5 % against up to 4.3 %) and kept small wall text readable, which broke in all 16 earlier
NB2/Pro outputs. One test case so far, and Rook marks the model experimental.

GPT Image 2.6 Flare in the same test: all changes made, but a lighter floor than asked, a 1088 px
image, and garbled text. Sunburst has the same settings and price (fal: "tightest control" over
many revision rounds); untested. GPT Image 2 Edit: inlay pattern lost; not used.

## Resolution
Nano Banana 3: pick the smallest tier whose output's long side reaches the input's long side, so the edit
comes back at the input's size instead of half of it:

| Input's long side | Tier | Output, 16:9 example |
|---|---|---|
| up to 2720 px | `2K` | 2720 × 1530 |
| up to 5440 px | `4K` | 5440 × 3060 |
| larger | `8K` | 10880 × 6120, a PNG of about 150 MB |

Small wall text stayed readable at all three tiers in testing.

**Only 1K and 2K are drawn.** 4K and 8K are a generative enlargement of the 2K drawing; the
enlargement takes no prompt and no reference images (Google's launch post and prompting guide,
2026-12-08). Buildings and large shapes survive it. Fine texture that was drawn small does not:
foliage comes out soft and oily at full zoom, whatever the prompt says. The size at which
something is drawn sets its detail: a 2720 x 1530 crop run at `2K` is drawn at one pixel per
pixel, a 1360 x 765 crop at twice its size. For the trees of a Google Earth screenshot this is a
method of its own → [google-earth-screenshot.md](google-earth-screenshot.md).

`1K` only when the user asks for a quick look. The ladder runs at the chosen tier: a try judged at
a lower tier can come out differently at a higher one.

GPT Image 2.6 has no tiers: `image_size` `auto` takes the shape from the input. Its output is small
(1088 × 608 with the 16:9 preset in testing; `auto` not yet measured), so compare it with the NB3
tries in crops at the same scale, and say in the recommendation what size a picked GPT try has.

## The call
Check Rook first (`rhino_ping`); pass `port` on every call when several Rhino windows are open.

1. **Import** the prepared `input.jpg` (from `scripts/prep_input.py`) and any references with
   `rhino_vision_import_image`; keep each `artifact_id`.
2. **Estimate** with `rhino_image_estimate`, then **submit** with `rhino_generate_image`; same
   arguments in both. Submit three jobs, then the other three as the first ones finish (Limits):

| Argument | Nano Banana 3 | GPT Image 2.6 |
|---|---|---|
| `model` | `google/nano-banana-3` | `openai/gpt-image-2.6/flare` |
| `operation` | `image_to_image` | `image_to_image` |
| `media` | `{semantic_role: "primary_image", artifact_id, artifact_role: "image"}`, then one `reference_image` entry per reference | same, at most 8 references |
| `prompt` | the prompt as shown to the user, each line break replaced by a space | same |
| size | `resolution` per Resolution above; `aspect_ratio` the input's ratio, e.g. `16:9`, or `auto` | `options`: `{image_size: "auto", quality: "high"}` |
| reasoning | `options`: `{thinking_level: "high"}` on every call: it keeps repeated elements consistent (lit windows on a facade stay evenly bright instead of going dark at random); same price (checked 261214) | — |
| `quote_fingerprint`, `max_estimated_cost_usd` | from the estimate (submit only) | same |

3. **Wait** by calling `rhino_image_result` with the `job_id`: it answers "not complete" until the
   image is ready, then gives `result_artifact_id`. Do not wait with `rhino_image_status`: it
   returns the whole request, several KB, on every call.
4. **Copy** `%APPDATA%\Rook\artifacts\<yyyy-mm-dd>\<result_artifact_id>\image.png` into the work
   folder as `try-NN-<rung>-<model>.png` (ladder) or `try-NN-<model>.png` (retries), model `nb3`
   or `gpt`.

Fallback to NB2: `rhino_render_view` (if hidden, find it with `rook_tools_search`) with
`input_image_path` = the prepared `input.jpg`, `model` `fal-ai/nano-banana-2`, `resolution` `2K`,
`aspect_ratio` as above (never `match_input_image`), `reference_image_paths` at most 8, `port`.
Label the try `nb2`; its output comes back at about half the width of a large input.

## Outlines: `google/nano-banana-3/segment`
Returns the named subject on a transparent background, in place; its transparency serves as a
mask. Used for trees and for other elements laid in by outline
([element-tiles.md](element-tiles.md) › By zone or by outline). Same import, estimate, submit and
wait as above, with: `operation` `image_to_image`; `media` the primary image only; `prompt` what
to cut out and what to leave ("... Nothing else: no lawn, no roads, no buildings, no sky.");
`resolution` and `aspect_ratio` those of the image; `options`
`{thinking_level: "high", placement: "original"}`. Priced as an edit of the same tier (2K $0.18
at most). In testing the outline sat exactly on the source, leaf tips and trunks included.

## Limits
- A prompt with line breaks is refused ("control characters"): send it as one line.
- Nano Banana 3: 30 MB per image, 13 references, prompt up to 8000 characters. `prep_input.py`
  keeps images within NB2's tighter limits (10 MB each, 15 MB together, 8 references), which
  serve both.
- The quoted price is a confirmed maximum; fal bills by tokens, so the charge is often lower.
- Rook uploads about three jobs at once. A further submit is refused with "Source preparation
  capacity is busy" (retryable): submit it again after an earlier job finishes. A job still
  running when Rhino closes is lost; submit it again.
