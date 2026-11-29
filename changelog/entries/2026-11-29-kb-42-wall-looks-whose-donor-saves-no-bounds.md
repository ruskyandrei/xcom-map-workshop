### A made wall in a look whose donor saves no fragment bounds builds (KB-42 out)

A made wall in the look RH Wall Store Interior A (CSmallScout_Roadhouse's store wall) stopped the Build in its copy
step: "saves no FragmentBoundsMinZ[0]". Its donor's bottom is 0, the default, which the game's cooker leaves unsaved,
and the Build wrote the made wall's bounds only over values the donor saves.

- [frac_walls.py](../../tools/bake/frac_walls.py) `component_data`: each of the made piece's mesh, lowest and highest
  heights and index count that the donor's component saves none of is written as a property of its own at the
  properties' start, as a plain piece's missing mesh already was.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-42 taken out; [findings-register.md](../../research/findings-register.md):
  F-269 fixed.
- Checked: `DonorWithUnsavedBounds` in [test_frac_walls.py](../../tools/bake/tests/test_frac_walls.py) (the store wall
  staged on URB_Bar as a made wall with a doorway), which failed before; the frac walls tests of the bake suite; a
  quick Build of a project with a made wall in that look.
- Known gaps: not seen in the game yet.
