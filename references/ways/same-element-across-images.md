# Same element across images: draw it once, lay it into each

| In short | |
|---|---|
| **Use when** | several images of one view, and one thing has to look exactly the same in all of them (user, 2026-12-22); any kind of image |
| **Not for** | images from different cameras: one drawing fits one view only |
| **Into the model** | one untouched original, whole or a crop of it |
| **First round** | one drawing, for any number of images, and an outline unless the original has an ID channel: as a tile at `2K` $0.36 at most together; as a whole-image pass at its tier |
| **Stops for the user** | after all images are laid in, side by side |
| **Hands back** | every image with the same element, `.png` |

Why: two passes never draw the same thing twice, even with the same words, model and reference.

## What replaces the normal steps
Steps 3 to 6 of the normal way: one drawing, by one structured prompt on Nano Banana 3, instead of the
ladder; laid in by [tile-and-mask.md](../tile-and-mask.md); checked side by side. A drawing that is not right is run
again from the original, before it goes into any image.

## Steps
1. **Same framing?** All images must have the same size and camera (`scripts/compare.py` prints scale and shift).
   One that does not fit is left out, and the user is told.
2. **Draw the element once,** from the untouched original of the image that shows it best (say which), in soft even
   light, so that no light of one image is baked into it. Draw it as a tile when its detail is small,
   otherwise in a whole-image pass. An element with a way of its own (tree bark) gets its one drawing by that
   way, with that way's model, price and stop; it is then laid into all images as below.
3. **Make one mask** of it: by outline, or from an ID channel when the original has one.
4. **Lay the same drawing with the same mask at the same pixels into every image.** Never draw it again for
   the next image. Draw the `zone` around the whole outline, or the script finds another joint in each
   image. Where an image's old element sticks out beside the new one:
   [tile-and-mask.md](../tile-and-mask.md) › By zone or by outline, last row.
5. **Fit it to each image's light** with smooth changes of brightness and colour only. An AI relight may
   show how the light should fall, but none of its pixels enter the picture: it redraws the details.

## Check
The images side by side at full size: same outline, same details, no shift, no old edge around it.
Then the joints of each image → [joint-review.md](../joint-review.md).
