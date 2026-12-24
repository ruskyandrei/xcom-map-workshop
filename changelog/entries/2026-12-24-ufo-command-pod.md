### Keep UFO command pods off ordinary buildings

The [building writer](../../tools/bake/buildings.py) now sets the UFO flag
from the authored kind for both new and edited volumes. An ordinary building
could inherit the flag from a ship used as the template. Rebuild affected
maps and replace their packages in any existing packs.

Run [`mapmaker check build <key> --json`](../../tools/mapmaking/build_checks.py)
on each variant. The report names the flagged volumes in `data.buildings`
and the enabled fallback markers in `data.commanderPods` on maps with a UFO.
It warns about multiple flags and fallback points outside all ship boxes.
Check the actual hull and tile as described in the
[checklist](../../tools/mapmaking/skill/references/checklist.md) and
[mission guide](../../tools/mapmaking/skill/references/missions.md).

The [package regression](../../tools/bake/tests/test_buildings.py) reproduced
the leak and now passes. The [command tests](../../tools/mapmaking/tests/test_build_checks.py)
cover both warnings. Checked the CLI help and output independently, ran the
skill text and workspace tests and verified both copies after a skill update.
No editor controls changed.

[EXP-246](../../research/experiments/EXP-246-ufo-commander.md) and
[F-1059](../../research/findings-register.md#buildings-and-the-cutaway-prefabs-and-buildings-plan)
record the LWR 3.00.01 checks with the [lab commander setup](../../tools/skills/game-test/SKILL.md).
The original landed scout's Outsiders started in a shed. The rebuilt landed
and crashed scouts had both Outsiders inside and used the ship for their
roof rules. A second crash variant was checked offline. A rebuild preserves
the map author's fallback marker. Forcing a failed search reproduced an
exterior start on the crashed scout until the marker was moved inside
in a test copy. The normal failure rate is unknown.
