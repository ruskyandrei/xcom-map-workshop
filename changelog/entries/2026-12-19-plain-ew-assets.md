### The asset library on plain Enemy Within, held on a generated install

Read in the code, what the asset library's work reads of an install is the maps list (DefaultMaps.ini, which plain
Enemy Within has), the donor maps it names that Firaxis cooked, the shader and texture caches, the blank stage and
URB_Bar's material control: none of Long War's own files. A new test,
[test_plain_ew_assets.py](../../tools/viewer/tests/test_plain_ew_assets.py), holds it on a generated plain install
of made-up maps (no Long War file, its display names without Long War's " |0") beside the same install as LWR:
it is told as plain EW and its donor maps are found from its maps list as LWR's are
([library_donors.py](../../tools/viewer/library_donors.py)); the material index scans it, names its install and goes
stale when a map changes; a game material's map changed on disk makes a build of it stale; Bake preview keys on its
blank stage. The limit, said in words by the index: the support table's one game run (EXP-146) was played on LWR, so
on plain EW a material it covers is offered as measured with that run and its install named, never as played
([material_rows.py](../../tools/viewer/material_rows.py)).

Checked with the viewer suite's `-k test_plain_ew_assets`. No defect was found and nothing an agent does changes.
Known gap: no plain install is on this computer, so nothing is read from a real one or played on it.
