### A wall's zones other than its faces keep their look's mapping

Building the private trial for the next game run (EXP-195, with a wall's inside faces named through a trial-only
switch) found the compiler lowering every named wall zone that was not the trim into the numbers' `slotMapping` as
if it were a face (`face: "i"` for `inside`), which the copier refuses (`a free wall's texture mapping`). Only a
face's surface and band are mapped by their slots now; the trim, and the inside faces, caps and ends a later stage
offers, keep the look's own mapping ([zone_edits.py](../../tools/editor/zone_edits.py) `mapped`). Nothing the editor
offers today changes: the inside, caps and ends are left to the look with a warning.

Checked: [test_compiler_zones.py](../../tools/editor/tests/test_compiler_zones.py)'s `Mapping` case, `run_tests.py
editor -k test_compiler_zones`; the trial's project (a day map, 27 made pieces) compiled and built quick and baked
through the editor's Build, its pieces read back slot by slot as named.

Agent use: none changes; `mapmaker check project` still warns of an inside zone as not offered.
