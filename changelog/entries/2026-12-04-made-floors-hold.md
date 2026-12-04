### Made floors and roofs hold in battle unless Breaks in battle is ticked (KB-54, F-294)

A rocket fired up at a made floor broke it, and units then stood where it had been (KB-54). Read in the executable
([frac-hold.md](../../research/native/frac-hold.md)): the keep-whole setting the made floors copy from their donors
(`bPreventChunkRemoval`) never stops damage; it only makes the game skip working out the tiles over the broken parts.
The game takes a fragment's health only through its piece's damage columns, and a piece with none loses nothing, while
the not-destroyable flag, the root settings and an invincible toughness are never read in battle.

- **The Build** ([frac_walls.py](../../tools/bake/frac_walls.py) `slab_holds`, `add_walls`, `broken_made`): a made
  floor or roof holds by default. It saves no `FragmentColumns` (so nothing lists it and it lists nothing), every
  fragment of its mesh is saved not destroyable, as the game marks its column cores
  ([frac_slab.py](../../tools/bake/frac_slab.py) `build(..., hold=True)`, a record's `destroyable` in
  [made_mesh.py](../../tools/bake/made_mesh.py) `assemble`; the mesh takes another name, `mesh_name(..., hold=True)`),
  and its component's `bPreventChunkRemoval` is saved on whatever its donor has. One built broken has its hole cut
  into its mesh, as a kept-whole piece's. A made floor or roof with `breaksInBattle` keeps its columns and has the
  setting saved off whatever its donor has, so a hole made in battle is a real hole and the tiles over it open.
- **The record** ([made_edits.py](../../tools/editor/made_edits.py) `battle_breaks`): `generated.breaksInBattle: true`
  lets a made floor or roof break; left out, it holds, so older projects' made floors and roofs hold at their next
  Build. A made slab's `breaksFurther` (with its blasts) reads as `breaksInBattle`; the field on any other kind is
  dropped with a note; a value other than true leaves the record out. Prefabs carry it: their schema is 8
  ([prefabs.py](../../tools/viewer/prefabs.py), [prefabs.js](../../tools/viewer/web/prefabs.js)); 1 to 7 are read.
- **The report** ([compiler.py](../../tools/editor/compiler.py) `slab_battle_words`, `made_broken_words`): a made
  floor's or roof's note says whether it holds or breaks in battle.
- **The Floor section** ([index.html](../../tools/viewer/web/index.html),
  [made_breaking.js](../../tools/viewer/web/made_breaking.js), [made_panel.js](../../tools/viewer/web/made_panel.js)):
  one tick, **Breaks in battle**, off by default and shown on every made floor and roof, broken or not, in place of
  Breaks further in battle (walls and the map's own pieces keep that); ticked, a line says what a unit on a broken
  part does. Repair and a look change leave it ([made_looks_wiring.js](../../tools/viewer/web/made_looks_wiring.js)).
- **The guide** ([guide.html](../../tools/release/guide/guide.html)): the floors section says floors and roofs hold
  and what the tick does; the Break section says so too.
- **The findings**: [frac-hold.md](../../research/native/frac-hold.md) (new: the natives' health, columns, keep-whole
  setting and resolution, a census of the game's 4,126 fracturing actors, the scripts of plain EW, LWR 2.x and LWR v3
  side by side); F-68 corrected (a projectile's hit counts its `WorldDamage`, any other causer's 1000; a piece with no
  toughness has a health of 1 a fragment); KB-54's cause.
- **Checked:** the bake suite's `MadeSlabs` (a holding floor saves no columns, no destroyable fragment, the setting on
  and another mesh name, and is listed by nothing; a breakable roof keeps its columns and has its donor's setting
  turned off) and the rest of `test_frac_walls`, `test_frac_slab*`, `test_made_blasts`, `test_made_mesh`; the editor
  suite's `BlastTests` (the field, its notes, a cut floor's pieces, D5); the viewer suite's `test_prefabs` (schema 8,
  the field refused when not true); the page's `made-break` check (the tick, its note, undo, Repair, a look change) and `made-prefab` (a floor that
  breaks in battle copied, pasted and kept in a prefab's records); the Build log says a holding slab has no columns
  ([native_copy.py](../../tools/bake/native_copy.py)).
- **EXP-120's room** ([exp120_project.py](../../tools/editor/examples/exp120_project.py)): a room of made walls under a
  made floor of the report's look, for the game check.
- **Not yet:** the game check of a floor that holds and one that breaks (EXP-120). KB-54 stays in the register until
  this is merged into main.
