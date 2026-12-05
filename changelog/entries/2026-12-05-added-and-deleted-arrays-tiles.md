### A project with an added array builds, and a deleted array's tiles are rebuilt

Found preparing the EXALT missions plan's covert extraction run (EXP-126): the Build of a covert extraction with an array added
stopped in `native_copy.py` with a TypeError. The array's tile box that `stream_copy.tile_boxes` gives has no old place
(`old: null`: nothing stood there), and the native edit called `hide_tiles` on it all the same.
- [native_copy.py](../../tools/bake/native_copy.py): the stream tiles are worked in `stream_tile_edits` (new). An end
  with no box is left: an added array's old place, a deleted array's new place.
- [stream_copy.py](../../tools/bake/stream_copy.py) `tile_boxes` takes the level's hidden actors too. A deleted array
  (a class that fills its tiles by its footprint) gets its old box and no new one. Its tile column, saved as filled
  in the base map, is rebuilt without it; before, it stayed filled where nothing stands.
- [build.py](../../tools/editor/build.py) `deleted_arrays`: the arrays among the compiler's `streamHides`, read by the
  export as arrays (in the level's objects or an added kind's donor's). Only these go to `tile_boxes`; a ladder's
  helper hidden in a patch level does not.
- [test_native_copy.py](../../tools/bake/tests/test_native_copy.py): `LANES` lists the native edit's `retag` lane.
  Part E added the lane, and `test_every_lane_reaches_its_field` had failed since.

Checked: `StreamTileEdits` (new: an added, a deleted and a moved array's ends), `ExaltLevels` (a deleted array's box
on Liquor Store's level) and `test_every_lane_reaches_its_field` in the bake suite; `DeletedArrays` (new) and the
editor suite. EXP-126's project built quick: the copy's tiles seeded, the deleted array's rebuilt. Not played.
