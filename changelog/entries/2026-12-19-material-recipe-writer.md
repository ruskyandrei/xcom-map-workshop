### A material instance written from names and values (the recipe), the control made again byte for byte

The Build writes a placed model's materials by copying one proven game instance (the control) and swapping its
textures in. A second way now exists: `material_recipe` writes a `MaterialInstanceConstant` from its master's facts as
the map saves them (its LightingGuid, its count of texture GUIDs, its parameters' expression GUIDs) and the slot's
values, with nothing of any game instance copied. Given the control's own values it makes the control's 760 bytes
exactly, and its export entry has the control's class, flags and export flags. The copy route stays the default; the
bases table (`material_bases`) names which route each base is built by.

- [`material_recipe.py`](../../tools/bake/material_recipe.py): `master_facts`, `instance_data`, `write`,
  `write_texture`, `class_import`, `phys_import`.
- [`test_material_recipe.py`](../../tools/bake/tests/test_material_recipe.py): the layout on a made-up master (the
  arrays, elements, GUIDs and order; an empty array left out; a parameter the master lacks refused; a numbered name),
  and on the install's URB_Bar the control made again byte for byte, every base's master read with the parameters
  its table sets, and the export entry's fields equal to the control's.

Checked: `run_tests.py bake -k material_recipe`.

Agent use: nothing yet; the bases that use it reach `mapmaker asset show` with the slot rows of a later commit.

Known gaps: not yet called by the Build; plain Enemy Within's masters are read the same way but no plain install was
at hand (every class and master named is the base game's).
