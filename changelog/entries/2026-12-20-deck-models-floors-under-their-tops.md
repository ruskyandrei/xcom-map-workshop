### A deck model's cursor floors break under its tops, whatever stands under them in the model

Fixes the first half of KB-204 (F-980). A placed model that collides with its Floor on is a deck (KB-172), but the
Build broke the cursor's floors 2 under its whole box. A deck drawn with its legs down to the ground broke them at
-2, which changed nothing: over storeys breaking at 192 the cursor's first storey stopped on its plate at 184, and the
ground under it could not be picked. The compiler counted the same box, and warned that a ladder to such a top "may
not climb" where the game's tiles have it climb.

Now a deck's floors break under each of its tops. A top is a tile the tile forecast makes a floor on the model,
worked out from its whole collision at its pose on the map's tile grid
([model_tiles.py](../../tools/bake/model_tiles.py) `tops`). Its slab runs from the underside of the solid under it
along the tile's middle line to its top, over the tile cut to the collision's box
([made_cursors.py](../../tools/bake/made_cursors.py) `deck_slabs`). A gap in the solid narrower than 150, where nobody
stands, counts as solid. Split's rule does the rest: 2 under the underside, and never within half a storey of the
floor's bottom. A plate on legs drawn in the model now breaks 2 under its plate, as a plate on posts of its own did.
A solid block, or each solid step of a stepped platform, has its underside at its foot and keeps the map's floors.
That is how the game's maps read a raised solid platform: of the 436 raised solid pieces in the 57 cached maps with
cursor volumes, 320 have no break between the ground round them and their top. The cache's exports were read for
this (the findings register, F-980).

The compiler works the tops out once ([model_edits.py](../../tools/editor/model_edits.py) `deck_tops`) and keeps them
in the model's first copy's request, `build.tops`, which [model_writer.py](../../tools/bake/model_writer.py) `check`
accepts. The Build's `build_slabs`, the compiler's cursor floors
([made_edits.py](../../tools/editor/made_edits.py) `made_slab_boxes`) and its ladder and floor checks
([floor_edits.py](../../tools/editor/floor_edits.py) `added_floors`, a top counted as a flat piece's) all read them
there, so the two cannot part again. A deck's floors now stand over the tiles it is a floor on, not its whole box:
KB-172's 128-square platform brings them over its part of the two tiles whose middles it covers. A model that is no
deck, or has nothing to stand on, brings none, as before. A made shape that is a deck keeps its box.

Checked: [test_made_cursors.py](../../tools/bake/tests/test_made_cursors.py) `DeckTops` covers a deck drawn with its
legs, a solid under its plate too close to stand under, a solid block, a stepped platform, a turned deck and one with
nothing to stand on. The recorded test, its mark taken off, failed on its assertion before the fix.
[test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py) `LeggedDecks` has the floors breaking at 162
under the plate, and an invisible ladder to its top on Bar's grid climbing. Both failed before the fix: the slab from
0, and `ladder-climb`. [test_model_floors.py](../../tools/bake/tests/test_model_floors.py) `ModelDecks`, built on the
install's URB_Bar, reads the written map's listed cursor volumes over a legged deck 164 to 180: 0 to 162 and 162 to
402. The deck model is [shared_fixtures.py](../../tools/tests/shared_fixtures.py) `legged_deck_model`.

Recorded inputs, base against head: every compile of the editor suite is the same except in the calls that place a
deck model. Those gain the note and `build.tops`, and once a `floor-headroom` warning, where a test's two crate decks
stand in each other: a deck's top now counts as a flat piece's. The 16 project inputs of `build_outputs.py` build
the same packages, manifests and compiles, quick and baked. Stage T7's trial map, built again, reads 0 to 166 and 166
to 384 over its deck drawn with its legs. Not played.

Agent use: nothing new to call. A generator places a deck as before, `d.model(..., flags={'floor': True})`, with its
legs drawn in the model or as models of their own. `mapmaker compile <key>` lists a note `model-deck` for each deck in
its kept compile report, with its tops and where the cursor's floors break. The Build makes its cursor floors from
the same tops (its fixture's `nativeCopies.madeCursors`, in the work folder it removes on publishing; the package's
`manifest.json` lists none), so the note is what an agent reads. The shipped skill's models page
already says that a colliding model with its Floor on gives the cursor a floor on its top, which is now true of a
deck drawn with its legs, so its words stay. KB-204 keeps its other half, the support check (F-981).
