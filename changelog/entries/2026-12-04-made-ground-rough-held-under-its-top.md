### Made ground: a rough face never rises through the top it hangs from, and its rough comes in by distance

Found by the made shells S8 high ground and its second pair of eyes: thin grey slivers and blades poking up through
the grass at every crest, a sawtooth crest seen from the front and a dashed grey rim seen from behind.

- **Why:** a rough part's pattern came in over two edges from a point that is not moved (the crest, kept for the top
  it meets), whatever the edges' lengths. A cliff's profile carries points 3 units apart along its lip, so the point 3
  units out from the crest took half the pattern's depth (11 of 22) and moved it up its nearly upright normal: 798 of
  the high top's face points stood over the top, up to 15 units, within 26 of its crest (the terrace's 322, up to 14).
- **The fix** ([made_shell_rough.py](../../tools/bake/made_shell_rough.py)): the pattern comes in by distance along
  the edges from the points that are not moved, smoothly over `fade_run` (one and a half times the layers' depths
  summed, `FADE_LEAST` 8 at least), so a point moves no further than it is from a still edge; and `held_under` cuts
  the move of a point at or under a level area's top, within that run of its outline in plan, so that it ends no
  higher than the top (along its normal still; a sideways move, and a point already over the top, are left).
- **Result:** the first version's high ground built again keeps every face point at or under its top (none of the
  1,120 over it).

Checked: two new bake tests in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py) (a
plateau with S8's soft lip and its 22-deep rough keeps its face under its top and still rough; the weights along a
line from a still point never move a point further than it is from it), the made shell ground tests and the shapes
suite.

Known gaps: a rough part that crosses another part's top (a ramp's side buried under a terrace) is held under it only
when that top is among its level areas.
