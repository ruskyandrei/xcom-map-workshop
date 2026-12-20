### Check skipped ramp tiles and identify mixed lighting in Game look

The shipped [cover audit](../../tools/mapmaking/skill/references/cover-audit.md) now
keeps all expected obstacle faces in the count, including occupied ramps and missing
stops. Check barricade ends, the actual blocker, the tile below each new footing and
nearby diagonal moves. The [lighting guide](../../tools/mapmaking/skill/references/light-weather.md)
explains why adjacent copies can show different brightness when the editor combines an
older bake with live lighting. Neither change adds a command or changes the game rules.

The installed skill points agents to `mapmaker tactical tile` with explanations,
`mapmaker cover why` with hits, and the full `mapmaker build` for a lighting comparison.
Checked the skill text and repository suites, then refreshed both managed copies. In an
isolated project, compared the stored shields and predicted paths for 116 rock faces and
11 more approaches. Reproduced a road seam by loading an earlier bake in Game look and
checked the lighting source on each section. These checks do not establish the exact
soldier pose or cover display in a running battle.
