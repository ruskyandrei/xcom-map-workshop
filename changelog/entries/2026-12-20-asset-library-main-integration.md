### Keep the workshop's wall, floor and cover fixes with the asset library

Brought main through c03a40d1 into the asset library. The [flags panel](../../tools/viewer/web/flags_panel.js)
keeps the cover and cutaway warnings alongside the model's asset controls. The
[wall builder](../../tools/bake/frac_wall.py) keeps the mapped inside and the brick scales.
[Wall profiles](../../tools/bake/wall_profile.py) now carry those scales even when the donor supplies
only the trim. A [regression test](../../tools/bake/tests/test_wall_trims.py) first failed on that missing slot.

The [findings register](../../research/findings-register.md) already used F-430 through F-432.
Read main's roof sight, charred floor and brick stripe entries as F-990, F-991 and F-992 respectively.
Main's historical KB-108 for brick has been fixed. The library's KB-108 concerns glass.

The existing [map](../../tools/mapmaking/map_doc.py) and [prefab](../../tools/mapmaking/prefab_doc.py)
APIs and [pieces guide](../../tools/mapmaking/skill/references/pieces.md) describe the combined behaviour.
The focused generator, project, scene, weight, compiler, wall, floor and material checks passed
(152 mapmaking, 142 editor, 162 bake and three Node files). This check did not play a map.
