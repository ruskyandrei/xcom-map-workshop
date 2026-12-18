### Tactical Preview can move through tiles freed by an edit

Replacing a car with a shorter one left two open road tiles out of the movement overlay.
The floors were valid but the package still had the old car's movement links.
[Movement](../../tools/viewer/web/tactical_movement.js) now uses the existing rebuilt links
for both reach and routes on [built maps and prefab stages](../../tools/viewer/web/tactical_wiring.js).
Untouched originals keep their baked links. The package and spawn checks are unchanged.

The [command help](../../tools/mapmaking/tactical_commands.py) and
[shipped skill](../../tools/mapmaking/skill/SKILL.md) show how to match the view with
`mapmaker tactical range` and `mapmaker tactical route` using `--basis predicted`.
The commands still default to stored links for checks before the battle rebuild.

Checked the [view's choice of links](../../tools/viewer/tests/tactical_rules_test.mjs) and
[both commands on reopened floors](../../tools/mapmaking/tests/test_build_checks.py).
In a scratch quick build matching all three reported package hashes, a browser check found
both tiles in the blue overlay, a direct two-step route and all six car tiles excluded.
The tactical, skill text and repository checks passed. No new battle was run. The preview
predicts links from the built level and excludes mission changes and streamed levels.
