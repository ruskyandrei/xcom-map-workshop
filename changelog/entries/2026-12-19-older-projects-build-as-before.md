### Older projects and prefabs build as before with game materials by name; a named slot never keeps its donor's break

The asset library's stage M2, second half, item 6: what the record's new schema (project 24, prefab 12) changes for
the projects and prefabs saved before it, and the one piece of the first half's trial hook the real path replaces.

- **A named slot never keeps its donor's destroyed material.** [frac_walls.py](../../tools/bake/frac_walls.py)
  `named_slots` writes a fracturing piece's `DestroyedMaterials` entry for every named slot: the row's twin, or no
  entry where the row names none. The first half's trial hook left the donor's entry on a row without one (EXP-193's
  case C8C, built to see the hazard: the whole piece took the donor's look at its first break, F-592); the compiler
  never writes such a row, and now the hook can't make one either.
  [test_material_slots.py](../../tools/bake/tests/test_material_slots.py)'s inside slot names no destroyed material
  and reads back empty.
- **A prefab's stage test carries the zones.** [test_prefab_stage.py](../../tools/editor/tests/test_prefab_stage.py):
  a prefab's made wall naming materials on a face and its trim reaches the test's project as it is (the test's Build
  then brings them as a map's Build does, with the same capture).

Checked, offline, the stage's base commit against this branch (each from a copy of its own tree):

- `tools/editor/tests/build_outputs.py record --only` every one of its 16 inputs, quick and baked: with the documents
  at their own schema numbers (23, and the older 1, 3 and 4 of four inputs), `compare --decoded` finds only the
  manifests' list of tool hashes apart (three new modules); with this branch's documents at schema 24 the same, the
  project documents differing in their number alone. (`record` without `--only` stops on three lanes none of its
  inputs hold: `councilLanding`, `councilRope`, `pieceDurability`, on the base too.)
- A scratch script compiled, with each tree, the base's own fixtures of made shells (a skin, a see-through field
  skin), free walls with openings and joins, free floors, ground, a face showing a look of another map and a wall
  whose faces show its own other side; validated a schema 11 prefab holding them; and compiled and quick-built
  EXP-110's project as schema 23 (faces of other looks, one of them EWI_MeldTutorial's): every spec, native edit and
  report the same, the prefab valid on both, the packages' files the same bytes, the readme's build time apart.

Known gaps: none. Agent use: no command changes here; `mapmaker build` and `mapmaker check build` on an older
project answer as before.
