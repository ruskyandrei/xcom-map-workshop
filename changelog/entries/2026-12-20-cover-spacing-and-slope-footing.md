### Plan sparser cover and check standing tiles on slopes

The [map-making skill](../../tools/mapmaking/skill/SKILL.md) and its
[checklist](../../tools/mapmaking/skill/references/checklist.md) now point agents to
[spacing and movement checks](../../tools/mapmaking/skill/references/placement.md#laying-out-cover)
and a [slope repair example](../../tools/mapmaking/skill/references/cover-audit.md#cover-on-a-slope).
The guidance distinguishes deliberate groups from loose half cover, measures gaps from occupied tiles
and checks a chain of protected stops at 8.0 displayed Mobility from each landing. It explains how to
fit a small invisible floor where a ramp prevents cover and verify adjacent shields, leans and routes.

The existing commands and patch format support these checks. Agents get the pages in a new workspace
or through `mapmaker skill update` followed by `mapmaker skill update --apply`. Verified both managed
copies against the source and checked that a second preview found no changes. Ran the skill text,
project editing, cover, tactical ramp, workspace update and repository tests. Checked stored cover and
predicted movement on a Workshop build. Actual movement with occupied tiles still needs a battle check.
