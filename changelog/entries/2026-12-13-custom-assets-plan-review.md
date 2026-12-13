### Reviewed the Workshop custom assets plan

Revised the private plan for importing textured models and applying materials to made pieces. The review
traced [build snapshots](../../tools/viewer/builds.py), [generated meshes](../../tools/bake/made_shell.py),
[donor templates](../../tools/bake/frac_walls.py) and the way [the server](../../tools/viewer/build_light.py)
and [the page](../../tools/viewer/web/build_light.js) match baked light to a piece. The plan now checks a
model through save, reopen and rebuild before expanding material support. It covers shared dependencies,
lighting for split models and recovery when an asset is missing.

Checked the prototype's 14 import tests, 76 focused viewer and bake tests on main, the page's build light
rules and the repository suite. The plan stays private. No editor behaviour changed or new game run took place.
