### An added EXALT mission keeps the fog pods and terror dressing the project copies, not only the map's own

Where a project adds a data recovery or a covert extraction, the Build already tagged the map's own fog pods and
terror dressing anew, so that the EXALT level, which removes everything tagged `deleteme` or `FogPod` as it loads,
leaves them standing (F-343). A copy of such a piece (copied in the map, from another map or placed from a prefab, and
an effect carried with it) has its source's tag, and the Build looked at the map's own actors only, so the copy still
went and the effects copied beside it stayed (F-373). It was seen on the converted Enemy Unknown maps, whose variants
copy their pods, but any map did it.

- **The copies are kept too.** After every copy is made, the Build reads each new actor's tag from its own bytes, else
  from its archetype's (the game's fog pods take `FogPod` from their archetype), and tags those an EXALT level would
  remove `MapWorkshopKept`, as it does the map's own
  ([native_spawns.py](../../tools/bake/native_spawns.py) `kept_added`, `grown_tag`, `grown_props_start`; called in
  [native_copy.py](../../tools/bake/native_copy.py) `edits_in_place`). The record's `retagged` lists them with
  `added`, and the Build's log counts them.
- **The compile's note says so** (mission-donor-kept: "and the copies placed of them";
  [stream_edits.py](../../tools/editor/stream_edits.py)).
- **The findings register** has F-373, and F-343 points to it ([findings-register.md](../../research/findings-register.md)).

Checked: a new bake test, `test_a_copy_an_exalt_level_would_remove_is_kept` (copies of URB_Bar's fog pod, whose tag
is its archetype's, and of a dressing emitter that saves `deleteme`, tagged anew; a copied lamp post keeps its own;
the map's own actors left to `kept`); the bake and editor suites pass. A variant of EU_Museum_Euro with a data recovery
added, quick-built again: three copies kept (its two copied fog pods and a copied body), and no actor of the built map
tagged `FogPod`, nor `deleteme` but the map's own landing, which the EXALT level is to remove. A quick build of
EU_GasStation with a data recovery added retags the map's own 84 as before.

Gaps: not seen in the game. A variant built before this keeps the old tags until it is built again. A project that
keeps the map's own EXALT mission and adds none still loses a copied fog pod in that mission, as the map's own pods go
there in the game.
