### Warn when Gives cover is on but collision is off

The [Flags section](../../tools/viewer/web/flags_panel.js) shows a yellow No cover warning even when folded.
It counts the affected actors in a selection and uses the collision they will have after the Build handles low
scenery. The [panel help](../../tools/viewer/web/index.html) suggests a colliding copy or a cover block.
The warning concerns the piece itself. A separate block can still supply cover.

Agents can compare actors with `mapmaker scene pieces <map> <mesh> --each` and read
`coverWarning` on each source placement in [scene study](../../tools/mapmaking/scene_study.py).
The scene plan skips these false cover marks. [Lightest](../../tools/mapmaking/weight_checks.py) now requires
matching collision. The shipped [skill](../../tools/mapmaking/skill/SKILL.md) explains
[source choice](../../tools/mapmaking/skill/references/pieces.md), [pairing blocks and checking each side](../../tools/mapmaking/skill/references/cover-audit.md).

Checked the [scenery flag changes and undo](../../tools/viewer/tests/browser_editing.py) in a browser, plus
the two Research Outpost tank placements separately and together. Ran the [scene command](../../tools/mapmaking/tests/test_scene_study.py),
[lighter source](../../tools/mapmaking/tests/test_weight_checks.py), skill text, workspace and repository checks.
This warning cannot detect poor placement or a collision shape too small to give cover. Verify the built tiles
with `mapmaker cover why`. No battle was run.
