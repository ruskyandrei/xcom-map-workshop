### A model's collision may be boxes of the user's own: the record and what it makes

The asset library's stage C1, item 1. A model's `collision` gains the mode `own` and a list `boxes`, each a centre, a
size and a turn about the up axis, kept in the model's own frame (game units at size 1 from the file's origin), so the
boxes stay on the mesh when the asset's size or pivot changes
([asset_store.py](../../tools/viewer/asset_store.py) `own_boxes`, `OWN_BOXES` 256, `OWN_SIDE`; asset schema 1 grown in
place). The boxes are kept whatever the mode, as a filled box's cell is, so a mode tried and left loses none. A record
without them reads, digests and builds as before.

What the mode makes ([model_collision.py](../../tools/bake/model_collision.py) `own`, `own_piece`, `own_boxes`): each box
taken into the asset's frame ([asset_model.py](../../tools/bake/asset_model.py) `collision`: its centre less the pivot,
centre and size times the size); one on the model's axes, or turned by a whole number of quarter turns, is a box (its
sides swapped on an odd one); one turned by any other angle is the hull of its eight corners, said
(`collision-own-turned`): nothing is rounded to an axis. The spaces the drawing leaves open that the boxes fill are found
as filled boxes' closed spaces are, at half of 24 (`collision-own-closed`, the check now taking hulls too); no boxes is no
solid (`collision-none`). `as_own` gives a collision's solids back as boxes of the user's own, the record's form (a box
as it is, a box turned about the up axis as that box and turn, any other hull as the box round it, said): what the
asset view's Start from begins with. `moved_boxes` takes them along a wreck's offset.

In passing: a turned `UBX_` helper taller than its face is wide was said to be skewed, not turned (`_is_turned_box` took
the three corners nearest one corner as its edges, and a tall box's face diagonal is nearer than its height); it now
tries every three, so such a helper says `collision-helper-turned`. Its solid was a hull either way.

Contracts section 24 (the record) and 26.3 (the mode's row) ([editor-contracts.md](../../research/editor-contracts.md)).

Checked by [test_model_collision.py](../../tools/bake/tests/test_model_collision.py) `OwnBoxes` (a box exact and kept on
the mesh at another size and pivot; quarter turns as boxes with their sides swapped and a turn of 30 degrees as the hull
of its corners, turning +X toward +Y as a placement's yaw; a mirror and an uneven scale keeping each solid whole and
facing out; no boxes; a box filling a doorway said and boxes keeping to its sides saying nothing; a trunk's box a little
larger than its trunk closing nothing; Start from giving a box, a turned box and a wedge's box back; a wreck's offset)
and [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py) (the boxes round-tripped, kept under another
mode, the digest changed, every malformed box and one too many refused, the most taken).

For agents: nothing to find yet; the map maker's `asset set --collision own --solids` and `asset show`'s boxes come with
this stage's fourth item, and the Build's use of the mode with its second.
