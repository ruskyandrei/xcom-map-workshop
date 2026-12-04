### A piece sized or mirrored is built: `sizeBy` from the record to the clone's DrawScale3D

Stage Z1 of the size tool plan, the Build's side: a project's `sizeBy` (section 19 of the
[editor contracts](../../research/editor-contracts.md)) builds, with no tool on the page yet to set it.

- **The compiler** ([compiler.py](../../tools/editor/compiler.py) `size_checked`, `override`, `add`,
  `assembly_overrides`, `assembly_added`) reads the field on an override (with a pose or alone: the piece where the map
  has it, built as a copy and a hide as a moved piece is) and on an added copy, and carries it on the copy; the native
  edit's `copies` lane takes it as a field (the spec's `sizes`; [native_edit.py](../../tools/editor/native_edit.py)
  `native_split`). Three finite numbers none zero, else the error `size`; on a light, effect, sound, flare, spawn
  point, box, mission object, cover block or made piece the error `size-kind`; 1 each way is no size (`unchanged`); a
  deleted piece's is noted (`size-deleted`).
- **Everything that takes a pose takes the size**: the compiler's boxes
  ([compiler_tables.py](../../tools/editor/compiler_tables.py) `world_box`, `full_move`, which replaces the compiler's
  `rigid_move`), the lights a piece owns ([light_edits.py](../../tools/editor/light_edits.py) `moved_light_pose`:
  their place by the full move, their frame kept a rotation), an assembly's one move (and
  [state_edits.py](../../tools/editor/state_edits.py) `copied_assembly`), a ladder's height
  ([floor_edits.py](../../tools/editor/floor_edits.py) `ladder_ends`), the prefab test stage's records
  ([prefab_stage.py](../../tools/editor/prefab_stage.py) `PIECE_FIELDS`, which dropped the field); in the Build the
  texel matrix ([lightmap_texels.py](../../tools/bake/lightmap_texels.py) `world_matrix`), the copy's boxes, seeds,
  extra lights and diagonal cover ([native_copy.py](../../tools/bake/native_copy.py) `piece_box`, `skeletal_points`,
  `assembly_box`, `extra_lights`, `diagonal_candidates`; [native_lights.py](../../tools/bake/native_lights.py)
  `mesh_box`, `copy_registrations`; [prop_state.py](../../tools/bake/prop_state.py) `state_box`), every move carried
  with a copy (`carried`, `moved_box`, `moved_pose`, `height_carry`, `entry_for`), a fracturing copy's columns and
  heights ([frac_columns.py](../../tools/bake/frac_columns.py) `move_columns`, `same_move`, `shift_fragment_heights`,
  `edit_columns`), the building floors' candidates ([buildings.py](../../tools/bake/buildings.py) `piece_box`).
- **The writer**: `clone_assembly` writes the clone's DrawScale3D as the donor's times the multiplier (set in place
  or added where only the archetype has one; `sized_scale`), its DrawScale and its components' transforms kept, and
  `check_sizes` reads it back from the written map; the record's copy section gives `sizeBy` and `drawScale3D`.
  `copy_record` reads the field as three numbers.
- **Blasts** stay in the piece's mesh's frame, its vertices' units: a piece sized or mirrored keeps the fragments its
  blasts knock out (said in the contract; the code already worked so).

Checked with [test_compiler_sizes.py](../../tools/editor/tests/test_compiler_sizes.py) (an original sized alone, with a
pose and mirrored, a pre-scaled donor with an offset component, an untouched sibling, copies sized and mirrored, the
refusals, owned lights, a car sized whole and in part, the lane) and
[test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py) (a quick build of the bar read back: each clone's
DrawScale3D, every component at T · R · diag(DrawScale · DrawScale3D · sizeBy) · its own transform with a made-up
offset component on a keg the bar places at 0.9, a van panel the bar places mirrored, the original sized alone hidden
with its seeds over the sized box, an untouched sibling unchanged, a mirrored stool's shadow casters facing out, a
mirrored fracturing strip's columns carried as boxes); the editor suite and the full bake suite. test_compiler's
schema check asked for version 14 as an unknown one: it asks for 15 now.

Known gaps: a van sized carries its building's volumes to their places but not their sizes; an assembly's
AffectedChildren match their copies by the distance a rigid move keeps (`copy_children`, 32 units of slack), which a
large size of a spread assembly can pass; a fragment's MinZ under a mirror upside down maps its lowest point to its
highest; a ladder's climb reach along its facing is the game's own, not sized. None is played yet: stage Z0's game run
does that.
