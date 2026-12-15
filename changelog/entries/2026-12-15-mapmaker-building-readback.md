### Keep restored buildings through a clear and check more build inputs

The [compiler](../../tools/editor/building_edits.py) now identifies surviving buildings for
[the clear](../../tools/bake/native_copy.py). Removed KB-49 from the [register](../../KNOWN-BUGS.md).
[Floor warnings](../../tools/editor/floor_edits.py) identify a van and its deletion.
[Project checks](../../tools/mapmaking/project_checks.py) flag original panel gaps for review and
[donor checks](../../tools/mapmaking/project_needs.py) explain unconverted imports. Agents can find
the checks in the [installed checklist](../../tools/mapmaking/skill/references/checklist.md).

Added two [comparison inputs](../../tools/editor/tests/build_outputs.py) covering ten missing native edits
and mapped generated sky domes in the [build manifest](../../tools/editor/build.py). Checked the record
tool, compiler, map-making commands and repository suite. [EXP-163](../../research/experiments/EXP-163-map-checks.md)
records the quick builds and the outstanding cover discrepancy KB-97. The original prefab was unavailable.
No in-game check was made.
