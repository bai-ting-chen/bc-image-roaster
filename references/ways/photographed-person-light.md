# Light on a photographed person (a cutout)

| In short | |
|---|---|
| **Use when** | a cut-out photograph of a person (a PNG with transparency) has light of its own that does not suit the picture it is going into: glare, hard sun, burnt-out white, or a missing small shadow on the body |
| **Not for** | a person who is already in a render or photo: that is a tile → [one-element.md](one-element.md), and the table under What to expect holds there too. Placing the person in a render: the bc-archviz skill, see below |
| **Into the model** | the whole cutout on a plain mid-grey ground |
| **First round** | the normal ladder, six tries |
| **Stops for the user** | after the first round, as in the normal way |
| **Hands back** | a cutout of the same size with the source's own transparency, so it can be placed wherever the source would have been |

Tested on few photographs (Nano Banana 3 and GPT Image 2.6, 2026-12): read the lines below as what to
try first, not as limits.

## Together with bc-archviz
A person who goes into a render is that skill's work, `references/scene/people.md` (user, 2026-12-24); this edit is its
step 2. It holds just the same when the user comes here first with the cutout.
- **Before the edit,** its step 1: the light of the photograph must suit the scene. Sun from the wrong side cannot be
  edited away, so say so and take another cutout before any image is paid for.
- **From the scene:** its light in words for the prompt (soft or hard, side and height of the sun, cool or warm), and how
  tall the person will be in the frame, in pixels.
- **Afterwards,** its steps 3 to 8: place, shadow, foot contact, tones, composite, check. Offer them when the cutout is accepted.
- **Without that skill:** hand back the cutout and say that placing, shadow and foot contact are still to be done.

For a cutout that goes anywhere else (a photo, a collage) this page stands alone.

## What replaces the normal steps
| Normal step | Here |
|---|---|
| before 1 | Prepare the input |
| 3 ladder | the wording below |
| 5 check | the normal check, and the one below |
| 6 retry | before rewriting a prompt that nearly worked, one unchanged run (Wording); it counts as a retry |
| 7 deliver | Return a cutout |

## Prepare the input
Lay the whole cutout on a plain mid-grey ground at the photograph's own size, with
a margin, and keep that picture: it is the original for every try (Hard rule). Use the largest source
there is. One person 294 px tall inside a scene crop came back unchanged with two wordings and moved a
little when sent alone at 1,900 px; a person 638 px tall in a scene crop did respond.

## What to expect
When the request needs something that does not work, say so before running.

| Asked for | Result so far |
|---|---|
| remove glare and burnt-out white | works |
| take the lit and the shaded side off a face or an arm | not achieved with any wording: use another photograph |
| add one small body shadow (the head's on the shoulder, an arm's on the shirt) | worked once, with the short prompt below, on a person inside a scene crop; long prompts ignored it |
| haze or fog on the person | weak; leave it to the picture it goes into |
| a shadow on the ground, or foot contact | do not ask: drawn by the model, it tied a lifted shoe to the ground with a dark line |

## Wording
Remove sun (one line):
```text
This is [the light of the destination: a foggy, overcast day with no direct sun]. Remove the sunlight from the [man/woman]: [each place by name, in image terms: the glare on his forehead, cheek and upper arm, the burnt-out white on the chest of his T-shirt, the shiny highlights on the leather bag]. Everything else stays exactly as it is: [his] face, clothes, colours, pose and outline, and the plain grey background.
```
Add a body shadow (one line; a separate edit from removing sun, never both in one prompt):
```text
The sun comes from [high camera-left]. The [man]'s head throws a soft cool-grey shadow onto [his image-right shoulder and upper chest], and [his image-left arm] throws a narrow shadow onto [the white shirt beside it]. Everything else stays exactly as it is: [his] face, clothes, colours, pose and outline, and the plain grey background.
```
- These two are the structured rung of the ladder. The simple rung is the general form ("remove the
  direct sunlight and its shadows from the man, so he is lit only by soft grey light"): on a grey ground
  it did as well as naming each place; inside a scene crop it also repainted the ground at the shoes.
  The detailed rung is the structured one plus the few things that must survive by name (a logo, a beard,
  a bag strap), no longer than that.
- "Remove" left less burnt white than describing the result ("both sides equally bright") and darkened
  the person a little.
- Tone numbers in the prompt and long prompts made results worse. A second image showing the wanted
  light, and a second pass, gave no gain.
- Before rewriting a prompt that nearly worked, run it once more unchanged, as every run draws anew: in the one
  comparison made, two seeds of one wording differed about as much as the wordings did.
- GPT Image 2.6, tried once, evened a white shirt most but turned it bluish and smoothed the face.

## Return a cutout
Register the chosen result to the prepared original (same size, shift corrected),
take the colours from the result and the transparency from the source cutout, and save a PNG with
transparency at the source's size. Never keep the grey ground.

## Check
At the source's size, against the prepared original:
- Outline: the distance between the source's outline and the outline found in the result, 95th
  percentile, in pixels. In tests accepted edits measured 1 to 2 px at the size the person had in the
  final picture; scale that to the source's size. Look at shoes, hands and hair as well: the number
  misses one local fault.
- Face, clothes, logos and accessories match the photograph at 100 %; skin is not smoother.
- On the compare sheet, show the tries over a dark and a light ground, so a leftover grey rim shows.
