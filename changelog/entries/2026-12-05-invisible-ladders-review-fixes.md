### Invisible ladders: the Codex review's fixes

A Codex review of the branch (gpt-6.2-astra, xhigh) found 22 things. Each was checked against the code. These were
real and are fixed, each with a test that fails without its fix.

**The Build**
- **Stacked ladders.** Ladders whose climbs share a tile (one ladder's top is the next one's foot, up a tower) failed
  the Build on a map of the game's as it is: the top volumes went first in the order the ladders were placed, so the
  shared tile was queued before the upper top. They now go highest first on every map
  ([native_copy.py](../../tools/bake/native_copy.py) `ladder_firsts`).
- **Mesh names.** Two heights a few thousandths apart shared one box mesh, because its name kept six figures, and the
  read-back then failed. The name now holds the height to a thousandth
  ([hidden_ladders.py](../../tools/bake/hidden_ladders.py) `mesh_name`).
- **A sized copy at a parapet.** A copy whose height is exactly the climb's whole storeys never got the parapet's
  storey, since no whole storey either side of its height reached it. It now plays one storey past its height there
  (`ladder_loops`).
- **The parapet record.** Each entry of the manifest's `ladderParapets` names its export and its copy, since two copies
  of one ladder name the same actor.

**The compiler**
- **Records it took and the Build refused.** A height that rounds to 0, and a recipe version written `1.0`, now get
  errors ([ladder_edits.py](../../tools/editor/ladder_edits.py)).
- **Values a ladder can't have.** A state, blasts or made numbers on an invisible ladder are now refused.
- **The short warning.** It now says what the game does: under 49 units the game plays the climb the wrong way (F-327),
  above that the climb may join tiles of one level.
- **Break together.** An invisible ladder in a group that breaks together was called "not built". It is now noted as
  staying, as an invisible floor is ([group_edits.py](../../tools/editor/group_edits.py)).
- **Floor data with no floor tiles.** An export like that now still counts the floors the project adds for a ladder's
  ends ([floor_edits.py](../../tools/editor/floor_edits.py)).
- **The tile under the top.** The page and the compiler took the tile under a ladder's top even on level 0, where the
  game's link step looks no lower than level 1, as the bake's predictor already did
  ([ladders.py](../../tools/viewer/ladders.py), [ladders.js](../../tools/viewer/web/ladders.js), a case in
  ladder_cases.json). This holds for copies of the game's ladders too.

**The page**
- **The column's lines.** A change to a ladder's type or height dropped the lines of its column (the chevrons, the
  spine, the arrow). Moving the parts into the piece skipped every other one. A cover block lost its edges on a resize
  the same way ([cover_wiring.js](../../tools/viewer/web/cover_wiring.js)).
- **Copy, then change.** A copied ladder or cover block changed with its original when the original was edited before
  the paste. The clip now keeps the record as it was copied ([clipboard.js](../../tools/viewer/web/clipboard.js)).
- **Esc in the Height field.** It committed the height being cancelled; it now puts the height back.

**Prefabs**
- **A tilted ladder's size.** It is measured upright, as it is built
  ([prefab_bounds.py](../../tools/viewer/prefab_bounds.py)).
- **Fields of other pieces.** The prefab store refuses a ladder that has them (`sizeBy`, `state`, `flags` and the rest),
  as the compiler does ([prefabs.py](../../tools/viewer/prefabs.py)).

**The census**
- A package the census can't read is named by its file alone in the error, never by its folder
  ([audit_ladders.py](../../tools/upk/audit_ladders.py)).

**The notes.** F-325 and EXP-122 no longer say the run showed the parapet's count right. The game sets a soldier at the
link's end whatever the count, so the count rests on the exe's read and the census. Section 20 of the contracts says
how the tile under the top is looked for.

**Left as they are**
- **Initial placement at the tile's middle.** Placed with Snap off, a new ladder starts at its tile's middle. That is
  the plan's decision D9, and the Add panel's tip says so; it moves freely after.
- **The writer's offsets.** The manifest's writer offsets are those of the first write, before the parapet pass grows
  the map again. They are informational, and the ladders' values are read back from the final file.
- **A backdrop with a near part.** An actor with a backdrop part and a small part near a roof's edge brings its
  backdrop into the parapet pass's world.
- **The height drag.** A smooth drag of the height keeps a small marker mesh for each height passed, as cover blocks'
  sizes do.

Checked:
- the editor, viewer, upk, node and repo suites;
- the bake tests of hidden ladders, sized copies and the native copy;
- the browser checks `ladders`, `ladder-prefab` and `cover` on a test server;
- each new test run once against the code before its fix (each failed).
