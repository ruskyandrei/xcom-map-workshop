### Invisible ladders, the compiler's side, and the climbs over a parapet

The second stage of the invisible ladder plan. A project's added record of `template` {kind: ladder, version: 1}
with `ladder` {type: ladder, pipe or lift, height} is an invisible ladder. Its own edit family checks it
([ladder_edits.py](../../tools/editor/ladder_edits.py)): a record that can't be read is left out, a tilted one is
built upright (a note), one under a storey is warned of (`ladder-short`). Its climb is worked out with the ladder
copies' by the floors family ([floor_edits.py](../../tools/editor/floor_edits.py): `ladder_ends` now takes the
height, a copy's from `copy_height`), with their warnings (`ladder-climb`, `ladder-new-floor`). The spec's `ladders`
object goes to the Build as the native edit's `hiddenLadders` lane ([native_edit.py](../../tools/editor/native_edit.py),
[build.py](../../tools/editor/build.py)). The project schema is 15 and the prefab schema 9
([projects.py](../../tools/viewer/projects.py), [prefabs.py](../../tools/viewer/prefabs.py), the page's twins).

What the stage's reads of the game changed (research/native/ladder-links.md, "The climb itself"):
- The game reads an invisible ladder's height as its record's + 32, not + 16: its box mesh stands 30 over the height
  ([hidden_ladders.py](../../tools/bake/hidden_ladders.py)). The climb takes a unit for going up only when the
  ladder's height is over 80, so a one-storey path at + 16 was climbed as if going down. The 32 is shared by the
  compiler, the Build and the page ([ladders.py](../../tools/viewer/ladders.py) `PATH_OVER`, `path_height`; the
  twin [ladders.js](../../tools/viewer/web/ladders.js) `pathHeight`; cases in
  [ladder_cases.json](../../tools/viewer/tests/ladder_cases.json) `paths`).
- A climb's get-off over a parapet rises as high as the plain one and drops a storey onto the roof, so a climb of n
  storeys needs n - 3 loops, or n - 2 over a parapet. The Build now looks for the parapet as the game does, with a
  level line 32 over the top floor, in the written map with every piece of it
  ([native_copy.py](../../tools/bake/native_copy.py) `ladder_parapets`, hidden_ladders `parapets`, `set_loops`).
  It sets the loops again where the parapet changes them, for the invisible ladders and the sized ladder copies
  alike (`ladder_loops` takes `parapet`). This closes F-325's gap. An invisible ladder's loops now go by its climb
  alone. The manifest's `ladderParapets` says what each line met.
- The alien lift's ride effect is cooked in a package every battle loads, so it shows on any map.

Checked: [test_compiler_ladders.py](../../tools/editor/tests/test_compiler_ladders.py) (a climb, its ends, no top
floor, onto an invisible floor of the project, turned, the three types, malformed records, tilted, under a storey);
[test_hidden_ladders.py](../../tools/bake/tests/test_hidden_ladders.py) gains a path up URB_Bar's wall where its own
ladder climbs, where both lines meet the roof edge and the loops go from 3 to 4, as the bar's own ladder's are; the
ladders' and twin constants' tests (Python and node), the store tests, the editor, repo and node suites. The
build-outputs record's bar-groups input holds an invisible ladder (`hiddenLadders` lane).
