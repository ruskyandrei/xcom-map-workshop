### The Build warns of a copied floor under one of the map's own pieces (F-71; export 51)

A flat piece a project adds gets no floor on a tile the game finds no standing room on: one that a piece fills, or
whose tile above a piece fills (F-71, EXP-28: Bar's upstairs floor strip copied under the ceiling's air duct got floor
on 4 of its 10 tiles). The compiler warned of it only when the low thing overhead was the project's own. It now knows
the map's own occupied tiles and warns of those too.

- **The export** (version 51): `tactical.fullTiles`, the map's fully occupied tiles from the world data's static flags
  (OCCUPIED without PARTLY), as runs up a column; the export stepped over that store before. Every map exports again
  when it is next opened.
- **The compiler**: a flat piece's tile (a copy, a piece the project's flags make floor, an invisible floor) is no
  floor when that tile or the one above is full, less the tiles a deleted or moved piece of the map, or one whose
  flags change, stood on (the map's flags are stale there); a map whose pieces are cleared is asked nothing. The
  warning `floor-headroom` names the piece and its tiles: one of the map's own pieces fills those tiles or the ones
  over them. A made floor or roof is asked the same, as a step of its own (`slab-headroom`, made_edits.py
  `made_slabs_under_map_pieces`). An older export says nothing.
- **The page**: the ladder chip counts the same floor (web/ladders.js `fullTiles` and `addedFloors`, selection.js),
  so a ladder whose top lands on such a copy is not shown climbing where the Build warns.
- Where: [scene_metadata.py](../../tools/viewer/scene_metadata.py) (`saved_full_tiles`, `tactical_metadata`),
  [export.py](../../tools/viewer/export.py) (version 51), [ladders.py](../../tools/viewer/ladders.py) (`full_tiles`),
  [compiler.py](../../tools/editor/compiler.py), [floor_edits.py](../../tools/editor/floor_edits.py)
  (`added_floors`, `map_full_tiles`, `floor_headroom`), [made_edits.py](../../tools/editor/made_edits.py),
  [ladders.js](../../tools/viewer/web/ladders.js), [selection.js](../../tools/viewer/web/selection.js);
  [editor-contracts.md](../../research/editor-contracts.md) (section 14), the guide's Ladders section
  ([guide.html](../../tools/release/guide/guide.html)) and [findings-register.md](../../research/findings-register.md)
  (F-71: what warns it now, and its last line corrected: the export did not hold the occupied tiles before 51).
- Checked: [test_tactical.py](../../tools/viewer/tests/test_tactical.py) (the flags store gives the full tiles as runs, a
  partly occupied tile and one past the grid left out; URB_Bar of the install: the duct fills (13..18, 23, 4) and not
  (19..22, 23, 4)); [test_compiler.py](../../tools/editor/tests/test_compiler.py) (a copy under full tiles warned with
  its tiles, not where the project deletes the piece standing there, nor on a cleared map, nor on an older export; an
  invisible floor the same; behind the pinned URB_Bar export at 51, EXP-28's strip copied two tiles north is warned for
  (13..18, 23, 3) and not for (19..22, 23, 3), run on a scratch cache with Bar exported by this version);
  [test_compiler_generated.py](../../tools/editor/tests/test_compiler_generated.py) (a made floor);
  [added_floor_cases.json](../../tools/viewer/tests/added_floor_cases.json), which the compiler and
  [added_floors_test.mjs](../../tools/viewer/tests/added_floors_test.mjs) both pass.
- Known gaps: the project's own overhangs still go by the round 150 units (HEADROOM), not the game's level rule. A
  copied floor has no floor line in its panel; the warning is in the Build window's list.
