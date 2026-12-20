### A placed model that is a floor brings its cursor floors

Fixes KB-172. A raised placed model that collides and has its Floor on is a deck in the Build, as a made shape is.
The map's cursor floors break 2 units under its underside over its box, so the cursor stops on its top.
[made_cursors.py](../../tools/bake/made_cursors.py) `build_slabs` asked `is_deck` of made shapes alone. It now asks it
of models too, by the box the Build made the model in. The compiler counted such a model already.

Checked on the install's URB_Bar by [test_model_floors.py](../../tools/bake/tests/test_model_floors.py) `ModelDecks`.
A platform 16 high at 260 to 276, its Floor on, is the only made floor of the build. Before the fix the manifest had no
`madeCursors`, and the written map's cursor floors over the platform broke at 210 as the map's do. Now they break at
258: 0 to 258, 258 to 402, 402 to 594 and 594 to 768. They are read back from the written map's listed cursor volumes.
Its twin with the Floor off, and one asked to be a floor that collides with nothing, keep the map's floors. The new
[test_made_cursors.py](../../tools/bake/tests/test_made_cursors.py) case failed before the fix. The compiler's
`Decks` case in [test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py) shows that the compiler gives
the same box and break.

Agent use: `flags={'floor': True}` on `d.model` or `p.model`, or a change list's `flags`, makes a colliding model a
deck. The [models reference](../../tools/mapmaking/skill/references/models.md) now says so, and the Build's manifest
lists its cursor floors under `nativeCopies.madeCursors`. A project without models builds the same, because only
records of kind `model` reach the new branch.
