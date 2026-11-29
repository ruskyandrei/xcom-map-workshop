### A piece that collides with nothing still fills its tiles by Blocks walking, and the editor says so (KB-43 out)

Copies of LAbductor_FarmOutskirts's corn closed their tiles in the game, while the compiler and the Flags section said
a piece that collides with nothing is met by no trace and its flags take no effect. The game's tile build counts
such a piece for walking all the same: its occupancy step reads no collision switch, so a level piece with walking
on and simple collision fills its tiles; only cover, sight, the floor and the mouse go by collision (findings register
F-270, read from a tactical save). The Build took such a piece for one that touches no tile, so on a map that is not
cleared its copy's tiles were never worked out again.

- [piece_flags.py](../../tools/viewer/piece_flags.py) `fills_tiles`; its limits and the page's twin
  [piece_flags.js](../../tools/viewer/web/piece_flags.js): on a piece that collides with nothing, Blocks walking now
  says the game counts it; the other roles keep "no trace meets it"
  ([piece_flag_cases.json](../../tools/viewer/tests/piece_flag_cases.json) written again).
- [flag_edits.py](../../tools/editor/flag_edits.py): `flags-no-collision-walking` when a request changes such a
  piece's walking, `flags-no-collision` for the roles that take no effect, and `flags-fills-tiles` for an added copy
  of one that keeps walking on ([compiler.py](../../tools/editor/compiler.py) asks for it).
- [native_copy.py](../../tools/bake/native_copy.py) `touches_tiles` (it collides, or fills its tiles; a copy's walking
  request counts): such a copy seeds its tiles and gets a rebuild volume, and such a delete a rebuild volume, as do a
  moved landing piece ([native_spawns.py](../../tools/bake/native_spawns.py)) and a moved stream piece
  ([stream_copy.py](../../tools/bake/stream_copy.py)); a sky dome (walking off) still gets none.
  [tile_world.py](../../tools/bake/tile_world.py) takes such a piece into the occupancy alone, so the tiles written
  before the battle's rebuild are the game's.
- [The guide](../../tools/release/guide/guide.html)'s Flags section says the same.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-43 taken out; [findings-register.md](../../research/findings-register.md):
  F-270 verified.
- Checked: test_piece_flags, test_compiler_flags and test_native_copy's `FillsTiles` (new cases), test_transplant (the
  police station's lamp, which collides with nothing, now seeds its copies' tiles), the bake, editor and viewer suites,
  the page's flags checks; a
  tactical save of a cleared farm with corn copies read tile by tile; in a hidden run on LAbductor_FarmOutskirts as it
  is, a corn copy built with the fix closed its tiles and gave no cover.
- Known gaps: a map built before keeps its tiles as built; a project on a map that is not cleared now gets its corn's
  tiles closed where they were walked, unless their Blocks walking is set off.
