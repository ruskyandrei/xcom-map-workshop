### Establish tactical tile reference cases

[Small stored grids](../../tools/bake/tests/tactical_fixtures.py) cover a mixed corner, window, ramp,
diagonal and a directed crossing with a door, vault, ladder and drop. The
[reference tests](../../tools/bake/tests/test_tactical_tiles.py) check the existing sight walker and link records.
Checked with the tactical bake tests and the repo suite. These are offline fixtures only.
There is no installed command change and unit behaviour still needs battle checks.
