### Size tool review: floor listings of mirrored copies, typed sizes, the cover flag, Reset size and tiny sizes

Five findings of a review of the size tool and Mirror work, fixed:

- **A mirrored copy keeps its map's hand-made floor listing.** The source building a project building comes from was
  matched with the copy's move as a turn and a shift only, so a copy mirrored about its pivot was matched against
  the source's unmirrored boxes. The listing then fell back to the geometric rule. Both matchers now carry the boxes
  by the copy's full move with its size, where that keeps them boxes (up kept up, the floor's axes on its axes):
  - [building_edits.py](../../tools/editor/building_edits.py) `source_floor_match`, given the copy's `sizeBy`;
  - its twin [floors.js](../../tools/viewer/web/floors.js) `sourceFloorMatch` (`floorMove`, with
    [poserule.js](../../tools/viewer/web/poserule.js) `moveParts` now exported), given the piece's size by
    [floor_listings.js](../../tools/viewer/web/floor_listings.js).
- **A typed dimension keeps Snap's steps at the least size** as a drag does. Typing 1 into a length of 20 with
  24-unit steps left 1, where a drag leaves 20 ([size_rules.js](../../tools/viewer/web/size_rules.js) `typedLength`
  is now `draggedLength`'s rule).
- **The cover-gap warning reads the Cover after the project's flags edit.** A request of Cover off kept the warning
  and Cover on silenced it. The warning now runs after the copy's flags are planned and reads their Cover after the
  edit ([compiler.py](../../tools/editor/compiler.py) `cover_gap_warning`, in `override` and `add`).
- **Reset size keeps a mirror, and its button agrees.** It was off for a mirror alone, and on a mirrored piece sized
  further it cleared the mirror too. It now sets each factor back to 1 in its own sign: a mirror is undone by
  mirroring again ([size_rules.js](../../tools/viewer/web/size_rules.js) `resized`, `unsizedKeepingMirror`, used by
  [size_tool.js](../../tools/viewer/web/size_tool.js); the button's tip and the guide's Size panel say so).
- **A multiplier that saves as zero is no size, on both sides.** `[0.0000001, 2, 1]` compiled to `[0, 2, 1]`, which
  the Build then refused, while the page dropped the whole size. Now the compiler, the page and the prefab check all
  refuse a factor that rounds to zero at the saved precision (1/1,000,000):
  - [compiler_tables.py](../../tools/editor/compiler_tables.py) `valid_size`;
  - [project.js](../../tools/viewer/web/project.js) `validSize`;
  - [prefabs.py](../../tools/viewer/prefabs.py).

Checked:
- `source_floor_match_cases.json`, four mirrored cases for both twins, with
  [test_compiler.py](../../tools/editor/tests/test_compiler.py) `test_a_mirrored_copy_keeps_its_authored_floor_listing`;
- [size_rules_test.mjs](../../tools/viewer/tests/size_rules_test.mjs) (typed lengths against the drag, Reset size
  with mirrors);
- [test_compiler_sizes.py](../../tools/editor/tests/test_compiler_sizes.py) (Cover on and off by flags, a tiny
  factor refused) and [project_flags_test.mjs](../../tools/viewer/tests/project_flags_test.mjs);
- the browser checks size-tool (Reset size with a mirror alone and a mirror sized), sized-pieces, mirror and
  mirror-building on a test server;
- the node, editor, viewer and repo suites.
