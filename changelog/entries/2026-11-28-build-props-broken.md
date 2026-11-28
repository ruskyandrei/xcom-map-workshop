### The Build makes a prop already broken

The broken props plan's stage D3 (S21): a prop the project builds damaged or destroyed is written in the map as the
game's own pre-broken pieces are, its look baked into the level (the plan's route, 2.2).

- **The writer**, new: [prop_state.py](../../tools/bake/prop_state.py). `apply` writes, on the piece or its clone: the
  state's swap mesh on the component (with [frac_walls.py](../../tools/bake/frac_walls.py)'s `use_mesh`, now the
  one writer of a component's mesh), its material overrides cleared where the swap's mode is the game's default
  (OVERRIDE_Remove), its first LOD's lighting the state's mesh-swap record's as the game's swap copies it (findings
  register F-261), or a material look's materials; collision off on the actor where the swap turns it off
  (`CollisionType`, `bCollideActors`, `bBlockActors`: F-262); its damaged events emptied when built damaged, both lists
  when built destroyed. `states_in_place` does it for the map's own pieces and works their tiles out again under a
  rebuild volume over the box of both meshes (`state_box`, `flag_tiles`); `check` reads it back with a fresh reader.
- **The copy tool** ([native_copy.py](../../tools/bake/native_copy.py)): the native edit's `pieceStates` lane in
  `edits_in_place`, a copy's `state` on its clone in `clone_copies` (its tiles over both meshes), the read-back in
  `write_and_verify`, and the manifest's `pieceStates` section (each piece's look, meshes, light, collision, lists
  emptied, and the tiles). A copy built broken takes its swap record's light on a quick Build and is lit from nothing
  on a baked one (`--fresh-copy`: its cloned textures are its own).
- **The relight** ([relight.py](../../tools/bake/relight.py)): `--swapped-in-place ACTOR=MESH`, a piece that stands
  where it stood with another mesh: the scene before has it with its old mesh, it keeps its own bake (its swap
  record), and the receivers round it are relit; [shadows.py](../../tools/bake/shadows.py) `caster_triangles` and
  [lightmap_texels.py](../../tools/bake/lightmap_texels.py) `component_mesh` take a mesh in the component's place.
- **The Build** ([build.py](../../tools/editor/build.py)): a prop built broken where it stands is an edit of the light
  (a full Build bakes), and the compile stage and the manifest count them (`pieceStates`, `stateCopies`).
- [ARCHITECTURE.md](../../ARCHITECTURE.md) names the writer; the findings register says what the Build does (F-261,
  F-262).
- **Checked:** `bake`: [test_prop_state.py](../../tools/bake/tests/test_prop_state.py) on URB_Bar (a window built
  damaged, the delivery van's cab and wall and a trash can destroyed where they stand, a trash can's copy destroyed:
  the meshes, the swap records' light in the first LOD, the lists emptied, collision off on the actor, the materials,
  a rebuild volume over both meshes, the relight's old-mesh casters and its argument, the same bytes built twice, and
  the refusals), [test_native_copy.py](../../tools/bake/tests/test_native_copy.py) (the relight's arguments for both),
  the whole bake suite; `editor`: [test_build.py](../../tools/editor/tests/test_build.py) (a prop built broken where
  it stands bakes in a full Build).
- **Known gaps:** a baked Build relights a copy built broken from nothing rather than from its original's bake;
  whether the battle's tiles under a piece built broken match one broken in play is the plan's game run (D5).
