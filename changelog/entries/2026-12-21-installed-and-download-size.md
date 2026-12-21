### Separate installed map sizes from ZIP payload and working files

[Build results](../../tools/mapmaking/map_runs.py) and [check size](../../tools/mapmaking/weight_checks.py)
count only the verified installation list. The size report gives the main file and each
dependency, compression savings and an estimate by content type, with lower and upper bounds
for shared blocks. It reuses the package read by the [lighting survey](../../tools/bake/lighting_size.py).
[Map pack export](../../tools/viewer/manager.py) records actual ZIP member sizes for the
installed packages. [Export details](../../tools/viewer/web/manager.js) gives both totals
separately from the archive size.

Agents can use `mapmaker check size <key> --json` and the shipped
[checklist](../../tools/mapmaking/skill/references/checklist.md). Checked the
[agent sizes](../../tools/mapmaking/tests/test_weight_checks.py),
[attempt proof](../../tools/mapmaking/tests/test_map_runs.py) and
[ZIP accounting](../../tools/viewer/tests/test_manager.py), lighting survey, Node and repository
checks. The estimates summed to the measured main file sizes in standard and compact builds of
two real fixtures. Mixed blocks still prevent exact per-category attribution.
