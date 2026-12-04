### Shape checks on a map project: its made shapes are what is checked, the map round them closes them in

[check.py](../../tools/shapes/check.py) on a built map with its project found nothing on S8's high ground. Its
pictures were of the sky, and P8 read 81 tiles with no floor. A project's own set of pieces came out empty, because
the Build renames its made actors. [geometry.py](../../tools/shapes/geometry.py) now finds a project's made shapes
by the names of the meshes they are made as (`shell_mesh_names`, `project_shells`) and marks the target as standing
in a map (`in_map`). check.py then adds the map's pieces near the region, each no wider than a backdrop, as one piece
named 'the map' (`with_map`). Those pieces close the shape in for the sight and seen-back checks, as a prefab's test
map does. [ground_checks.py](../../tools/shapes/ground_checks.py) finds a ground's pieces the same way.

Checked on S8's build: 13 findings to answer and 407 to judge where there had been none, the pictures of the rise.
Shapes suite run.

Known gaps: the map's ground planes are wider than a backdrop and are left out of 'the map'. A back under the ground
(the ramp's foot, 68 under) is still said to be seen.
