### A time of day whose light keeps the brightness 1 builds (KB-44 out)

On a map whose sun or moon saves no brightness of its own (LSmallScout_River), a time of day that turned or
recoloured the light and left its brightness at 1 stopped the Build in its copy step ("its Brightness reads back None,
not 1.0"). The writer took the unsaved value as the engine's 1 and wrote nothing; the read-back took it as nothing.

- [native_lights.py](../../tools/bake/native_lights.py): `light_value`, a light's value as the game takes it (the
  saved one, else its class default), read by both `sun_values` (what `apply_sun` writes) and `verify_sun`.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-44 taken out; [findings-register.md](../../research/findings-register.md):
  F-271 fixed.
- Checked: `RiverSun` in [test_native_lights.py](../../tools/bake/tests/test_native_lights.py) (River's sun at
  brightness 1 with its colour and direction changed reads back; 1.05 is still told apart), which failed before; a
  quick Build of a cleared River with such a time of day; the native lights tests of the bake suite.
- Known gaps: a project built with the workaround (a brightness of 1.05) keeps it until it is set back to 1.
