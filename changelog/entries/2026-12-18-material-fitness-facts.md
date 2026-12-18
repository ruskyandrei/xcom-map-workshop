### A material's fitness says what it was read from

[material_fit.py](../../tools/viewer/material_fit.py) `fitness` also answers `facts`: the vertex factories its shader
map was compiled for, its permutation (none, own, its parent's), blend, sides and lighting, its root's static lighting
and fracturing flags (the second shown, never a reason: the game does not check it, F-594), and how many sections of
the game's maps draw it on plain and fracturing pieces; so a reader (the page, an agent) can say why without reading
the entry. [The contracts](../../research/editor-contracts.md) section 25 name the field.

Checked: [test_material_fit.py](../../tools/viewer/tests/test_material_fit.py); `run_tests.py viewer -k material`.

Agent use: none changes yet (the second half of stage M2 shows it).
