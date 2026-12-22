# Prompt templates per edit: wording and vocabulary for each kind of edit

One short template per common edit. Fill the brackets from the scene inventory; the general rules
are in [prompt-writing.md](prompt-writing.md). Examples are for illustration, not to copy.

## Replace an object
```text
Change: replace [the exact object, count, location] with [new object + 2–3 visual traits].
Placement and size: each [new object] stands on the same [contact point] as the [old one]; [a limit to stay under].
Keep: [look-alikes]. Keep the rest unchanged.
```
Vocabulary: name species, material and form, not a brand ("royal palm", "Scots pine with
reddish-brown bark", "white marble sculpture, a tall twisting ribbon").
Example: two palms → pines: contact point = trunk base on the pool deck; limits = same
strip of sky above the crown, crown no wider than the palm's.

## Remove an object
```text
Change: remove [the exact object and what sits on it, location]. The space stays empty.
Keep: [what stands behind and beside it]. Keep the rest unchanged.
```
Remove whole groups: when the target stands among look-alikes, remove the group or ask
([prompt-writing.md](prompt-writing.md) rule 16).
Example: "remove the dark carved stone reception desk in the centre, with its wooden top and the
brass table lamp on it. The space stays empty."

## Add people or objects
```text
Change: add [count] [who/what, clothing or type] [doing what].
Placement and size: [where each one goes, or the area they spread over]; scale each to [a nearby anchor]; none in [area to keep empty].
Keep: [furniture and objects they must not move]. Keep the rest unchanged.
```
Vocabulary: pose (swimming, standing in waist-deep water, lying asleep on their back), clothing
(swimwear, business casual), age range only if the user asks.
Anchor: a person lying down is as long as a lounger; a standing adult reaches a little below the
top of a door. Several people: give each a location, or they cluster.

## Change a material or colour
```text
Change: change [every part of the surface or object, location] from [current material] to [new material + finish + colour, in the new material's real format]. Only the material changes: [each part] keeps its shape, profile and size.
Keep: [the other parts of the same object]; [nearby things of the old or the new material, with their current material]. Keep the rest unchanged.
```
Read the object's parts first (a handrail = a metal support and a timber top cap; a floor = field
tiles, stone bands, inlay). Name every part that changes and every part that stays.

**A surface with a pattern of parts gets a material map,** one new finish per part, so the pattern
still has something to show. Never write "everything becomes X, keep the pattern": in testing that
contradiction made the model keep old bands or redraw the pattern. If the user names one material
for a patterned surface, ask whether the pattern parts take a lighter or darker tone.

**Use the new material's real format,** not the old one's joints:

| Material | Format to write |
|---|---|
| terrazzo, poured resin, microcement | one seamless poured surface, no tile or panel joints; the pattern shows only where the colour changes |
| stone, porcelain tiles | slabs of [size], [laying pattern], fine joints |
| timber flooring, decking | boards of [width] running [direction] |
| timber veneer on a column or wall | vertical grain, no visible joints unless the user asks |

Example (a patterned floor to terrazzo): "change the whole floor in view to one seamless poured
terrazzo surface with no tile or panel joints: the field areas and the inlay squares in polished
dark charcoal terrazzo with small white and grey chips; the stone bands and the inlay outlines in a
light grey terrazzo with the same chips. The bands and the rounded-square inlay keep their shapes,
widths and positions."

## Planting
Use Replace or Add. Name the plant type, height against an anchor, crown shape and density
("low clipped box hedge, knee high", "multi-stem olive tree, crown below the first-floor window").

## Sky, time of day, light, season
```text
Change: make it [late afternoon / dusk / overcast / winter], with [sun direction or light quality, sky colour].
Keep: [all objects and materials], the camera and framing. Change only light, shadows, sky [and season cues].
```
Describe what the sky and the lights look like, not just the word:

| User's word | Write in the prompt |
|---|---|
| sunset, golden hour | low warm sun from [side], long shadows, sky warm near the horizon |
| dusk, blue hour | sun gone, sky deep blue with a faint warm band at the horizon, existing lights on |
| evening, night | dark navy night sky, no sunlight, no shadows from the sun, existing lights on |
| overcast | even grey sky, soft light, no hard shadows |

"Evening" has two readings, dusk or night. Name the existing light
fixtures that should glow and add "Add no other lights." This edit changes every region on
purpose: the drift flag will light up everywhere, so check the objects, not the numbers. Season
cues to name: bare branches, snow on flat surfaces only, autumn leaf colour.

## Light on a photographed person (a cutout)
For a cut-out photograph of a person (a PNG with transparency) whose own light does not suit the picture
it is going into. Input: the cutout. Output: a cutout of the same size with the same transparency, so it
can be placed wherever the source would have been. Tested on few photographs (Nano Banana 3 and GPT Image
2.6, 2026-12): read the lines below as what to try first, not as limits.

**Prepare the input.** Lay the whole cutout on a plain mid-grey ground at the photograph's own size, with
a margin, and keep that picture: it is the original for every try (Hard rule). Use the largest source
there is. One person 294 px tall inside a scene crop came back unchanged with two wordings and moved a
little when sent alone at 1,900 px; a person 638 px tall in a scene crop did respond. A person who is
already in a render is a different case: that is a tile, by the tile method.

**What to expect.**

| Asked for | Result so far |
|---|---|
| remove glare and burnt-out white | works |
| take the lit and the shaded side off a face or an arm | not achieved with any wording: use another photograph |
| add one small body shadow (the head's on the shoulder, an arm's on the shirt) | worked once, with the short prompt below, on a person inside a scene crop; long prompts ignored it |
| haze or fog on the person | weak; leave it to the picture it goes into |
| a shadow on the ground, or foot contact | do not ask: drawn by the model, it tied a lifted shoe to the ground with a dark line |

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
- "Remove" left less burnt white than describing the result ("both sides equally bright") and darkened
  the person a little.
- Tone numbers in the prompt and long prompts made results worse. A second image showing the wanted
  light, and a second pass, gave no gain.
- Before rewriting a prompt that nearly worked, run it once more with another seed: in the one
  comparison made, two seeds of one wording differed about as much as the wordings did.
- GPT Image 2.6, tried once, evened a white shirt most but turned it bluish and smoothed the face.

**Return a cutout.** Register the chosen result to the prepared original (same size, shift corrected),
take the colours from the result and the transparency from the source cutout, and save a PNG with
transparency at the source's size. Never keep the grey ground.

**Check** (at the source's size, against the prepared original):
- Outline: the distance between the source's outline and the outline found in the result, 95th
  percentile, in pixels. In tests accepted edits measured 1 to 2 px at the size the person had in the
  final picture; scale that to the source's size. Look at shoes, hands and hair as well: the number
  misses one local fault.
- Face, clothes, logos and accessories match the photograph at 100 %; skin is not smoother.
- On the compare sheet, show the tries over a dark and a light ground, so a leftover grey rim shows.
