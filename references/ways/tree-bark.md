# Tree bark in a render: handed over to bc-archviz

| In short | |
|---|---|
| **Use when** | the bark of a tree in a render is to look real (user, 2026-12-23) |
| **Not for** | leaves, a whole tree, or bark in a photo: the normal way, or one element |
| **Owner** | the bc-archviz skill: `references/materials/vegetation/tree-bark-ai-edit.md`, all of it: crop, photos, scale, prompt, number of images and price, laying in, check |
| **Hands over** | the finished render, its Blender scene (the bark mask is rendered from it), what the user said about the bark |
| **Comes back** | the render with new bark, checked; this skill does nothing more to it |

Its procedure asks for the user's yes to the price and draws one image, so do not run the ladder.
For the Rook call it uses [model-and-rook-call.md](../model-and-rook-call.md).

**Without that skill, or without the Blender scene:** say so, and offer [one-element.md](one-element.md)
with the trunk as the element. Say that this is not tested, and that a model draws bark too large and in
one size from foot to limb.
