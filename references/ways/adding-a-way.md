# Adding a way: the form, and working with another skill

A way is a procedure for one kind of request that the normal steps do not serve. Add one only after a
real edit needed it and the user accepted the result. A new wording for a new kind of edit is not a way: it
goes into [prompt-templates-per-edit.md](../prompt-templates-per-edit.md).

1. **Write the page** `references/ways/<name>.md` in the form below.
2. **Add one row** to SKILL.md › Choose the way. The first match wins, so for each row that can match the
   same request decide which must win (identical in all images beats bark), and place it by that. Add one
   phrase to the description when the request would not be recognised as an image edit.
3. **Test the choice:** give three requests in the user's words, one of them a near miss and one that also
   matches a neighbouring row, to a fresh agent that sees only the skill. Run the near misses of the
   neighbouring ways again.

## The form
```markdown
# <Name>: <what it does in a few words>

| In short | |
|---|---|
| **Use when** | <how the request or the picture is recognised; the user's word with its date> |
| **Not for** | <the near misses, each with the way it takes instead> |
| **Into the model** | <whole original, or crops of it> |
| **First round** | <models, number of images, most it can cost> |
| **Stops for the user** | <where> |
| **Hands back** | <the file> |

## What replaces the normal steps
<only the steps that differ; all others run as in SKILL.md>
## Steps
## Check
<what the normal check does not cover>
## Limits
<what is tested, what is not>
```
Leave out a section that has nothing to say. Shared methods are not repeated but linked: tiles and masks
([tile-and-mask.md](../tile-and-mask.md)), joints ([joint-review.md](../joint-review.md)), the model call
([model-and-rook-call.md](../model-and-rook-call.md)). The Hard rule holds in every way; a way that needs
more freedom needs the user's word for it, with the date.

## When another skill owns the method
[tree-bark.md](tree-bark.md) is the example. The page here is only the hand-over, with four lines in
place of the model and price lines:
- **Owner:** the skill and its page. The method stands there and only there; nothing of it is copied here.
- **Hands over:** the files and facts the other skill starts from.
- **Comes back:** what it returns, and what is still to do here, if anything.
- **Without that skill:** what to tell the user, and which way of this skill to offer instead.

## When this skill does one step of another skill's work
[photographed-person-light.md](photographed-person-light.md) is the example: the method stands here, and a section
"Together with <skill>" says what the step belongs to, whether the user comes from there or here first:
- what that skill settles **before**, so that no image is paid for in vain;
- which facts the edit takes **from** it;
- what it does **afterwards** with the result, to be offered when the edit is accepted;
- what to say **without** that skill.

The other skill names the way by its heading. Before renaming a way, search the other skills for its name.
