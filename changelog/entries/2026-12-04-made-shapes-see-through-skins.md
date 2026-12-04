### Made shapes: see-through skins, and lofts, openings and linings wherever a made shape reaches

The made shells plan's stage S5, its see-through and glowing skins and the rest of the editor round its new parts.

- **See-through skins** ([made_shell.py](../../tools/bake/made_shell.py) `check_skin`, `SEE_THROUGH`, `see_through`): a
  skin's `seeThrough` is `'glass'` (a material seen through) or `'field'` (seen and walked through, as the game's
  energy fields). The record says it on the skin and the Build turns the record's flags off over its role's
  ([piece_flags.py](../../tools/viewer/piece_flags.py) `MADE_SHELL.seeThrough`, `shell_roles`; the page's twin
  [piece_flags.js](../../tools/viewer/web/piece_flags.js) `shellRoles`, by the contract): glass its sight; a field
  its walking, cover, sight and mouse, as the small scout's XComOpacityFadeLevelActors save them
  (bAlwaysConsiderForCover false, bIgnoreForCover and bIgnoreFor3DCursorCollision true). The record's own `flags`
  still go over them, and its collision stays as its mode says (whether a field must also collide with nothing is
  experiment E5's to say). A glowing skin needs nothing of its own: a skin whose material glows, a band of it the lit
  strip. A baked Build already lets light through and reflects none from a translucent or additive material
  (`albedo.NON_REFLECTING`).
- **The compiler** ([made_edits.py](../../tools/editor/made_edits.py) `shell_notes`): note `shell-see-through` (the
  kinds in `seeThrough`, saying what units can do through it) and `shell-openings-solid` (openings in a part whose
  collision is solid, which units don't pass); a loft, a thickness or an opening it can't build is refused by the
  shape's own code (`malformed`, `shape: "opening"` and so on), as before.
- **The page** ([made_shells.js](../../tools/viewer/web/made_shells.js)): a turn's and a loft's box until their mesh
  loads (a turn within its reach all round, a loft round each section where it stands, scaled and turned); the panel's
  words count openings and say a see-through skin and what units do through it.
- **A path straight up after a level run** ([made_shell_sweep.py](../../tools/bake/made_shell_sweep.py) `Path`) kept
  the level run's up, which lies along it, and so had no frame; it now keeps the level run's across. (A loop standing
  in an upright plane still turns its profile over on its upper run: the sweep keeps its up level first; such a frame
  is made level and its part turned upright.)
- The prefab's check takes the new fields as data under the shape's limits, unchanged
  ([prefabs.py](../../tools/viewer/prefabs.py) `check_shell`); the editor's contract
  ([editor-contracts.md](../../research/editor-contracts.md)) and ARCHITECTURE.md say the stage.

Checked by test_made_shell_parts.py (a field skin's copy built into URB_Bar with walking, cover, sight, floor and
mouse off and its collision on; a skin's seeThrough checked; a run straight up after a level one watertight and facing
out), test_piece_flags.py (shell_roles for glass and a field, the contract carrying MADE_SHELL; the parity cases with
see-through skins written again, piece_flags_test.mjs agreeing), test_compiler_generated.py MadeShapes (a lined loft
with an opening and a field skin built and noted, openings with solid collision noted, a bad opening refused by its
code), test_generated.py Shells (a lined loft with an opening and a see-through skin drawn with every triangle the
Build makes), test_prefabs.py (a loft, a lined wall with a door and a field skin saved and read back), and
made_shells_test.mjs (a turn's and a loft's boxes, the words); the node, repo, viewer and editor suites, and the bake
suite's made-shell, piece-flag and cursor tests.

Known gaps: neither a see-through nor a glowing made skin has been seen in the game (experiments E5 and E6, whose
specimens are a private generator); a field keeps its collision unless its record says none.
