### Choose Rope in Landing zones

The [landing panel](../../tools/viewer/web/index.html) offers **Intro (all zones)** beside Kind.
Rope replaces the dropship intro and hides the [Skyranger and its flights](../../tools/viewer/web/skyranger_wiring.js).
Map default restores their saved settings. The [compiler](../../tools/editor/skyranger_edits.py) uses
the first landing's frame, including its move and turn. The cinematic stays there even if play starts
at another zone. A mission that already uses its own fast-rope scene keeps it.

Agents can find the [intro change](../../tools/mapmaking/change_lists.py) in `mapmaker patch apply --help`
and the [missions reference](../../tools/mapmaking/skill/references/missions.md). Apply
`{"op":"intro","kind":"rope"}` or `{"op":"intro","kind":"default"}`. For Rope, check
`skyranger.flight` and the `skyranger.rope` frame in the compile report.

Checked [mapmaker round trips](../../tools/mapmaking/tests/test_project_edit_missions.py),
[compiler output](../../tools/editor/tests/test_skyranger_edits.py), shared validation cases,
the installed skill's examples and the repository checks. The [browser check](../../tools/viewer/tests/browser_skyranger.py)
covers three window widths, undo, save, reopen and switching back. The [New map check](../../tools/viewer/tests/browser_new_map.py)
also selects Rope on the starter's first zone. Campaign selection and saves remain unverified.
