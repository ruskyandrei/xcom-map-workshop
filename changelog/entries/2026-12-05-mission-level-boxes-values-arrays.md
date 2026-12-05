### A mission level's hold areas sized and valued, its arrays numbered, added and counted (Build and compiler)

The project model and the Build for the EXALT missions plan's Parts C and F (`private/plans/todo/exalt-missions-plan.md`),
ahead of the page's controls:
- **A volume's box.** A stream override of a hold area's capture volume or a trigger volume may carry `box`
  ([x0, y0, z0, x1, y1, z1]): the Build stretches the volume over it in the variant's copy of the level (its Location
  and DrawScale3D, unturned, as a no-spawn volume's; the game reads and touches a stretched volume at its new size:
  F-334). A trigger volume of the evac follows the landing and is refused (`stream-evac`). A sized volume is never
  counted as split from its group. `mission-capture` reads the box as the project leaves it and says when it takes
  in no floor tile; `mission-capture-outside` (new) warns when the actor a hold area captures stands outside its box.
- **Values.** `values` on a hold area: `turnsToCapture` (1 to 9) and `sequence` (0 first, 1 second); on a covert
  extraction's array: `array`, a number its level's wave sets answer, which the Build writes as its events
  `Array<N>Hacked` and `Array<N>Proximity` so it calls that set's reinforcements. A record with values alone moves
  nothing. The spec's `streamValues`.
- **Arrays deleted and added.** An added record of kind `radar` copying one of a mission level's arrays (`from`
  {package, level: "stream", actor}) is cloned with its components in the level's copy, placed and given its number:
  the spec's `streamAdds`. An array deleted is no longer warned of as any mission object is: `mission-arrays` warns
  when a covert extraction is left with fewer than two (it switches none on then and can't be won: F-331).
- **The array's tiles.** An array's meshes come from its class's defaults, so the Build read no mesh on it and rebuilt
  no tile when one was moved; it now takes its class's footprint (one tile column, two levels, as the base maps save
  under each array) at its old and new place, and where an added one stands.

Where: [stream_edits.py](../../tools/editor/stream_edits.py) (new compiler family, in `tools/repo/structure.json`'s
list), [compiler.py](../../tools/editor/compiler.py) `stream_override`, [mission_edits.py](../../tools/editor/mission_edits.py),
[native_edit.py](../../tools/editor/native_edit.py), [build.py](../../tools/editor/build.py),
[stream_copy.py](../../tools/bake/stream_copy.py) (`--values`, `--adds`, a move's `box`, `CLASS_FOOTPRINTS`);
`finite` and `ACTOR_NAME` moved into [compiler_tables.py](../../tools/editor/compiler_tables.py) for the family.

Checked: [test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) (new: a box, values, an array's number,
deletes below two, an added array, the hold area's checks), [test_stream_copy.py](../../tools/bake/tests/test_stream_copy.py)
`ExaltLevels` on Liquor Store's and Police Station's levels (a clone listed with its number, the footprints, a hold area
stretched over its box with its values, read back); the editor, repo and upk suites. Not yet in the page; not played.
