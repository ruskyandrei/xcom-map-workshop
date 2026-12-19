### A made wall's fragments are chosen apart from its look: smaller or larger pieces

A free-form wall's numbers take `fragments`, `'smaller'` or `'larger'`: the cells a break cuts it into are its look's
scaled by 1/sqrt(2) or sqrt(2) each way, so a wall breaks into about twice or about half as many pieces as its look's
own ([wall_fragments.py](../../tools/bake/wall_fragments.py), applied in
[frac_wall.py](../../tools/bake/frac_wall.py) `free_shaped` and checked in `check_free`). Left out, its look's cells: a
wall builds exactly as before.

- **The range is the game's.** The 344 looks of the catalogue have cells 42.6 to 153.6 units along the wall and 42.8 to
  189.9 up it, and every one a jitter of 0.3; a preset's cells are held inside that range, so no wall breaks into
  pieces no game wall has, and the jitter and the wall's seed stay (the same wall breaks the same way each Build).
- **What it costs.** Over twelve looks of the game on a wall 384 long, Smaller gave 1.6 to 2.5 times the fragments and
  a mesh 1.5 to 2.4 times as heavy; Larger 0.4 to 0.7 times the fragments and a mesh 0.47 to 0.66 times. A CROWN wall
  two storeys tall: 32 fragments as its look, 60 Smaller, 15 Larger. A made wall's mesh is most of what it adds to a
  Build, so the Build's size moves with it; `mapmaker check size` reads what a built map holds.
- **The compiler** ([made_edits.py](../../tools/editor/made_edits.py) `fragments_field`) notes a preset with its cells
  and about how many fragments it makes against its look's (`fragments-preset`), takes a null out, and leaves a wall
  with another value out of the build (`malformed`, `field: fragments`).
- **The page's mesh** (`GET /generated/fracwall.glb`, [made_free.js](../../tools/viewer/web/made_free.js)
  `freeNumbers`) takes the same field, so the editor draws the pieces the Build makes; the Fragments choice in the Body
  fold and the map maker's `fragments=` come with stage M3b's page and agents items.
- The made pieces' store keys its entries by `wall_fragments.py` too ([made_store.py](../../tools/bake/made_store.py)
  `SOURCES`), so a change to the presets makes the shapes anew.
- Documents: the contracts' section 25a, ARCHITECTURE's free-wall row.

Checked: [test_wall_fragments.py](../../tools/bake/tests/test_wall_fragments.py) (the range against the catalogue,
every look's presets inside it, the cells, the outline and collision kept, the counts, the same seed's same break, a
split wall's pieces, the refusals), [test_compiler_fragments.py](../../tools/editor/tests/test_compiler_fragments.py),
`test_generated` (the mesh route), `wall_faces_test.mjs` (the page's numbers). No recorded input names fragments, so
the recorded Builds are unchanged by this.
