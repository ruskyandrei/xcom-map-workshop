### A baked Build lists in a made piece's lightmap the lights that reach the piece, not its donor (F-280)

In a baked build, lamps over a made roof lit the made snow patches on it and stopped dead at the snow's edges: the
bare made slabs beside the snow had none of their light. A made wall, slab or ground shape took its list of lights
from its donor's mesh where the copy stands, worked out before its own mesh is made, and the relight bakes only the
lights a list names; the roof slabs' donor stood hundreds of units from them, so no slab listed a lamp.

- [tools/bake/native_copy.py](../../tools/bake/native_copy.py): `clone_copies` gives the component that gets the
  made mesh the box that mesh stands in (`frac_walls.wall_box`); `extra_lights` takes it in place of the donor's
  texels at the pose and keeps every light that reaches it.
- [tools/bake/native_lights.py](../../tools/bake/native_lights.py): `copy_registrations` meets the added and changed
  lights with that box too.
- [tools/bake/frac_walls.py](../../tools/bake/frac_walls.py): its notes say where a made piece's lights come from.
- [tools/bake/tests/test_native_lights.py](../../tools/bake/tests/test_native_lights.py): a lamp added over the far
  end of a ground patch 16 tiles long, out of reach of the patch's donor where the copy stands, is in the made
  patch's lightmap list, its memberships and its extra lights (it was in none before).
- [research/findings-register.md](../../research/findings-register.md): F-280, with the texels read from the
  player's build, the trace through the relight's scene and the cause.
- Checked: baked builds of a small copy of the project, made with the code before and after the change, read back
  (every slab and snow patch lists the lamps that reach it; round each lamp the bare slab and the snow take the same
  light at the same distance, where before the slab had none of it); the `bake` and `repo` suites. Not played.
- Known gap: a build made before this change keeps its bake; building it again relights it.
