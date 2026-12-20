### Estimate a saved map's asset sizes before building

[`mapmaker check size <key> --forecast`](../../tools/mapmaking/weight_checks.py) reads the current save and the
workspace library through the [Build options forecast](../../tools/viewer/asset_weight.py). It reports disk and
memory estimates per asset and in total, missing inputs and how many placements can reuse a previous lighting
measurement. It needs no built package. Without the option, the command still measures a completed build.

This removes KB-157 from [Known bugs](../../KNOWN-BUGS.md). Agents can find the option in command help, the
[shipped skill](../../tools/mapmaking/skill/SKILL.md) and its [checklist](../../tools/mapmaking/skill/references/checklist.md).
The [command tests](../../tools/mapmaking/tests/test_weight_checks.py) cover an empty map, a shared material,
two placements, a deleted material, and exclusion of a historical build selection. The estimate covers the user's
assets alone. The size of the whole map is available after building.
