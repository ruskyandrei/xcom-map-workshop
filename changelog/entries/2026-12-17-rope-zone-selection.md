### Follow the active Long War zone in the rope intro

The [compiler](../../tools/editor/skyranger_edits.py) identifies an authored Long War landing
by its evac volume. The rope scene follows the [soldier starts](../../tools/viewer/spawns.py),
including the shift inside a zone or to its alternate position and facing. Plain EW, inherited lines
and zones without a distinct evac use landing 1. The [landing panel](../../tools/viewer/web/skyranger_wiring.js)
explains which applies to the selected zone.

Agents can use the `intro` change in `mapmaker patch apply --help` and follow the
[missions reference](../../tools/mapmaking/skill/references/missions.md). Check the compile report's
`skyranger.rope` fallback frame, `skyranger.chain` for zones that redirect it and the notes for
shared evac positions. Checked the [compiler cases](../../tools/editor/tests/test_skyranger_edits.py),
the [browser selector](../../tools/viewer/tests/browser_skyranger.py), the mapmaker round trip,
skill examples and repository checks. These checks do not establish campaign behaviour.
