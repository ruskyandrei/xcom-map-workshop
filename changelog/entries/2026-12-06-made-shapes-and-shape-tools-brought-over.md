### Made shapes and the shape tools brought over from the made-shells branch

The made shells plan is not finished, but what its branch had committed by 4 December is whole enough to work with,
so it is merged here (branch `shells-tooling`, a merge of `made-shells` at 57bfda54 into main at d6e7e7e8) for scripts
that make maps. Each part keeps its own entry of 4 December; this entry says what came, what stayed behind and what
the merge itself changed.

**What came.**

- The fourth made kind, `shell`: a shape a script writes as numbers (sweep, turn, loft, plate, surface; openings,
  linings, see-through skins; the ground role with rough and paint by slope), built by the Build as plain static
  meshes with collision of their own and drawn by the editor from the same generator
  ([made_shell.py](../../tools/bake/made_shell.py) and its part modules, [outline.py](../../tools/bake/outline.py),
  the compiler's check in [made_edits.py](../../tools/editor/made_edits.py), the page's
  [made_shells.js](../../tools/viewer/web/made_shells.js)). The editor shows, moves, copies and groups such a piece
  and says what it is; it offers no tool that makes or shapes one.
- The tool folder [tools/shapes](../../tools/shapes), not shipped in a release:
  - reading the game's pieces: `kit.py`, `kit_family.py`, `kit_land.py`, `bands.py`;
  - making and fitting shapes: `make.py`, `fit.py`, `land.py`;
  - a built map or prefab test as data, checks on it and pictures of it drawn by rays without the game:
    `geometry.py`, `check.py`, `play_checks.py`, `texture_checks.py`, `ground_checks.py`, `belong.py`, `sheets.py`.
- The band and paint catalogues ([bands.json](../../tools/bake/looks/bands.json),
  [paint.json](../../tools/bake/looks/paint.json)), `shadows.Occluder.first_hit`, marked shots of a prefab
  ([mark_shots.py](../../tools/viewer/mark_shots.py)), a map's materials by path for the page
  (`POST /library/materials.json`), the `shapes` test suite.
- The audits and their evidence, findings F-295 to F-316, experiments EXP-111 to EXP-116, KB-55.

**What stayed behind.** The things being made with the tools, which were paused: the third pass of the high ground
(three commits on its own branch: a loft's `textureTurn`, rough that never passes through itself, a loft along a
straight line) and the crescent ship. Stage S8 of the plan and the ship's plan are open.

**What the merge changed.**

- Nine conflicts, each side kept: the game-test skill's start command (the LWR v3 lab copy, the longer timeout),
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-55 put in by its number; KB-54 stays out),
  the findings register's open list (F-314's line; F-294's stays out), the compiler's tests (both classes),
  [generated.py](../../tools/viewer/generated.py)'s text, a prefab's made fields
  ([prefabs.py](../../tools/viewer/prefabs.py): `shell` beside `breaksInBattle` and `posts`), and three places in the
  page ([floor_listings.js](../../tools/viewer/web/floor_listings.js),
  [prefab_place.js](../../tools/viewer/web/prefab_place.js), [scene_pieces.js](../../tools/viewer/web/scene_pieces.js)).
- Mirror and the Size tool, which main gained after the branch left it, say why they leave a made shape alone in its
  own words: Mirror "A made shape is not mirrored here: the script that makes it mirrors its numbers"
  ([made_mirror.js](../../tools/viewer/web/made_mirror.js) `MIRROR_WORDS.shell`; it said only walls, floors, roofs and
  ground shapes are mirrored), the Size tool "a made shape is sized by the script that makes it"
  ([size_tool.js](../../tools/viewer/web/size_tool.js); it said a made piece keeps its own white handles, which a made
  shape has none of). The compiler already refuses a `sizeBy` on any piece made from numbers (`size-kind`).
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-61 (a made roof not drawn in the game, F-315) and KB-62 (a copied power
  core gave no cover, F-316), both open from EXP-116 with their causes not read yet.

- One fault the merge made without a conflict: `native_copy.clone_copies` read a copy's record as five values in the
  made shapes' two loops, where main's sized copies had made it six, so every Build with a copy failed (90 bake
  tests); both loops take the rest whatever its length.

**Checked.**

- Every suite on the merged tree (`python -B tools/run_tests.py`); `made_mirror_test.mjs` holds the new refusals.
- On a test server of the merged tree with scratch folders, headless: the browser checks `prefabs`, `made-prefab`,
  `mirror-made`, `mirror-builder`, `size-tool` and `made-openings` with no page or server error;
  `POST /generated/shell.glb` drew a vault and refused a shape with no skin in words.
- The second round's specimens (six made shapes, one of them cut into three meshes) saved as a prefab of schema 9,
  compiled and built by a quick prefab test with no issue; `tools/shapes/check.py` on that build: none that must be
  none, 31 to judge, its pictures drawn.

**Known gaps.**

- No part of the merge was played again: the game checks are the branch's own (EXP-111 to EXP-116), made before main's
  later changes.
- The guide has no section on made shapes, since the editor has no tool for them.
- A made shape's panel names `tools/shapes`, which a release does not hold.
- The branch has had no outside review.
- A script that still writes a prefab of schema 6 is refused by this server as older than it (schema 9): its
  document's `schemaVersion` has to say 9.
