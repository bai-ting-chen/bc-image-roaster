# Model and Rook call: which model, resolution, the call, limits

Checked 2026-12-13 on Rook 1.9.0. Prices change; quote the price from `rhino_image_estimate`,
not from this page.

## Which model
| Model id | Use | Max price per try | Time per call |
|---|---|---:|---:|
| `google/nano-banana-3` | default: every ladder prompt, retry and fix | 1K $0.12 · 2K $0.18 · 4K $0.30 · 8K $0.60 | 2K and 4K ≈ 40 s · 8K ≈ 90 s |
| `fal-ai/nano-banana-2` | fallback when a Nano Banana 3 job fails or the model is not listed | 2K $0.12 | 23–28 s |

Why Nano Banana 3: on the same edit and prompt (remove pots, dark terrazzo floor with an inlay
pattern) it made every change NB2 and Pro had missed, changed the untouched regions least (drift
under 2.5 % against up to 4.3 %) and kept small wall text readable, which broke in all 16 earlier
NB2/Pro outputs. One test case so far, and Rook marks the model experimental.

Not used: GPT Image 2 Edit and GPT Image 2.6 Flare/Sunburst. In the same test they returned
1088 px images, garbled the text and lost or lightened the floor pattern.

## Resolution
Pick the smallest tier whose output's long side reaches the input's long side, so the edit
comes back at the input's size instead of half of it:

| Input's long side | Tier | Output, 16:9 example |
|---|---|---|
| up to 2720 px | `2K` | 2720 × 1530 |
| up to 5440 px | `4K` | 5440 × 3060 |
| larger | `8K` | 10880 × 6120, a PNG of about 150 MB |

Small wall text stayed readable at all three tiers in testing.

`1K` only when the user asks for a quick look. The ladder runs at the chosen tier: a try judged at
a lower tier can come out differently at a higher one.

## The call
Check Rook first (`rhino_ping`); pass `port` on every call when several Rhino windows are open.

1. **Import** the prepared `input.jpg` (from `scripts/prep_input.py`) and any references with
   `rhino_vision_import_image`; keep each `artifact_id`.
2. **Estimate** with `rhino_image_estimate`, then **submit** with `rhino_generate_image`; same
   arguments in both:

| Argument | Value |
|---|---|
| `model` | `google/nano-banana-3` |
| `operation` | `image_to_image` |
| `media` | `{semantic_role: "primary_image", artifact_id, artifact_role: "image"}`, then one `reference_image` entry per reference |
| `prompt` | the prompt as shown to the user, each line break replaced by a space |
| `resolution` | per Resolution above |
| `aspect_ratio` | the input's ratio, e.g. `16:9`, or `auto` |
| `quote_fingerprint`, `max_estimated_cost_usd` | from the estimate (submit only) |

3. **Wait** by calling `rhino_image_result` with the `job_id`: it answers "not complete" until the
   image is ready, then gives `result_artifact_id`. Do not wait with `rhino_image_status`: it
   returns the whole request, several KB, on every call.
4. **Copy** `%APPDATA%\Rook\artifacts\<yyyy-mm-dd>\<result_artifact_id>\image.png` into the work
   folder as `try-NN-<rung>-nb3.png` (ladder) or `try-NN-nb3.png` (retries).

Fallback to NB2: `rhino_render_view` (if hidden, find it with `rook_tools_search`) with
`input_image_path` = the prepared `input.jpg`, `model` `fal-ai/nano-banana-2`, `resolution` `2K`,
`aspect_ratio` as above (never `match_input_image`), `reference_image_paths` at most 8, `port`.
Label the try `nb2`; its output comes back at about half the width of a large input.

## Limits
- A prompt with line breaks is refused ("control characters"): send it as one line.
- Nano Banana 3: 30 MB per image, 13 references, prompt up to 8000 characters. `prep_input.py`
  keeps images within NB2's tighter limits (10 MB each, 15 MB together, 8 references), which
  serve both.
- The quoted price is a confirmed maximum; fal bills by tokens, so the charge is often lower.
- Rook uploads about three jobs at once. A further submit is refused with "Source preparation
  capacity is busy" (retryable): submit it again after an earlier job finishes. A job still
  running when Rhino closes is lost; submit it again.
