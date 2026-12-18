### The finder of a material by its path moves to its own module

`frac_walls._find_material` (a material's export or import in a package by its path, as a made shape's skin and a
placed model's control are found) moved unchanged to [material_source.py](../../tools/bake/material_source.py) as
`find`, with `MATERIAL_CLASSES`, the home of the one rule the Build will use to find a game material named by its path
(the asset library plan, 11.2). [frac_walls.py](../../tools/bake/frac_walls.py) names it under its old names, so no
caller changes.

Checked: `python -B tools/repo/moved_code.py HEAD tools/bake/frac_walls.py tools/bake/material_source.py --names
_find_material=find` (the same); `run_tests.py bake -k test_shell_build -k test_wall_faces`.

Agent use: none changes (a move).
