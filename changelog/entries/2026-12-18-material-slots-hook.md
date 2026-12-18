### The Build can put game materials named by their paths on a made piece's slots (a hook for stage M2's trial)

The smallest hook through which the first half of the asset library plan's stage M2 builds its trial (EXP-193): a
native edit copy of a made piece may carry `materialSlots`, rows of a slot, a material by its path with its chosen
source, and optionally the slot's destroyed material. No compiler, schema or page writes the key yet; a private trial
script adds it to the Build's native edit.

- [material_source.py](../../tools/bake/material_source.py) `named_sources` gathers the rows' sources, each path once,
  and `stage_named` brings them (`bring`); a row's source names its map and the map's SHA-256 as chosen, and a changed
  file is refused. A bring's row now also says which of its paths the map already held (`already`).
- [transplant.py](../../tools/bake/transplant.py) `stage_edit` stages the named materials beside the face looks' and
  skins' (its report's `namedMaterials`).
- [native_copy.py](../../tools/bake/native_copy.py) carries the key to the made pieces, and
  [frac_walls.py](../../tools/bake/frac_walls.py) `named_slots` writes `Materials[slot]` and, where a row names it,
  `DestroyedMaterials[slot]` (empty for none), growing the lists with empty entries; a row without a destroyed
  material leaves the donor's entry (F-592's hazard, built on purpose in the trial), and a plain piece refuses one.
- [The contracts](../../research/editor-contracts.md) section 25 describe the key.

A copy without the key builds byte for byte as before: the Builds of six of the record tool's inputs (bar-made,
bar-flags, bar-groups, police, bar-foreign, bar-pieces), quick and baked, recorded with the tools of the commit before
(a copy of its tree) and of this one (`tools/editor/tests/build_outputs.py record --only ...`), hold the same
packages, manifests, native edits and patch specs: `compare` finds only the work folder's build log apart, which
names the tools' folder, and `compare --decoded` finds them the same.

Checked: [test_material_slots.py](../../tools/bake/tests/test_material_slots.py) (on URB_Bar: two made walls in the
outside wall's look, one without rows keeping its donor's lists, one whose faces take a brick of URB_CommercialAlley
with its twin as their destroyed material and whose inside faces take the map's own material with none; the sources
named once; a destroyed material on a plain piece refused); `run_tests.py bake -k test_material_slots -k
test_material_source -k test_wall_faces -k test_shell_build -k test_transplant`.

Known gaps: the Build's `transplant` step does not yet run the staging tool for named materials alone (its condition
names foreign pieces, effects, sounds, faces and skins): the trial forces it; the second half adds the condition.

Agent use: none yet. The key is the Build's, for the trial; the second half gives it a project record, a change-list
operation and the page's controls, with their `mapmaker` commands.
