### Returning to a mission restores its selected patch level

The [Patches view](../../tools/viewer/web/patches_wiring.js) remembers the level for each mission record while
the map is open. [Level selection](../../tools/viewer/web/patch_rules.js) honours a piece's explicit choice first.
Returning to a mission restores its last level ahead of a shared level from another mission. A selection on a
different level loses its handles. Switching missions writes no edit. See the [guide](../../tools/release/guide/guide.html#patches).

Agents can use [`mapmaker features <key> patches --json`](../../tools/mapmaking/map_features.py). Each level's
`baseMissions` lists the base records that use it, including any the project omits. See the
[skill](../../tools/mapmaking/skill/references/features.md). The [command test](../../tools/mapmaking/tests/test_project_edits.py)
distinguishes two records with the same label and checks the saved copy stays unchanged.

The [browser check](../../tools/viewer/tests/browser_patches.py) reproduced the lost selection on Nuked City before
the fix. Opening Patches from the overturned car and switching to a crash and back now restores the four Terror
areas. Checked the reverse switch, the shared level, a selected part and an area handle. The
[streams check](../../tools/viewer/tests/browser_smoke.py) now checks the Long War patch chip and Show button
for a patch part, retaining the read-only checks in Normal view. Also checked the
[level rules](../../tools/viewer/tests/patch_rules_test.mjs), skill texts, guide, node, release and repo suites.
No game run.
