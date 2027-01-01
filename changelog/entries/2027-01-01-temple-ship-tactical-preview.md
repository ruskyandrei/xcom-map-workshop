### Tactical Preview opens Temple Ship and its Quick Builds

Temple Ship has 15 grid levels. The final two-level chunk holds 32 floor flags in spare slots at
level 15, above the last real level. The [preview reader](../../tools/shapes/tactical_grid.py)
now requires a matching floor record only inside the grid. Missing records on real tiles still
stop the preview. Existing builds work without a rebuild.

The [command regression](../../tools/mapmaking/tests/test_build_checks.py) reproduced the failure
through `mapmaker tactical summary` and checks both sides of the boundary. The existing
[map-making skill](../../tools/mapmaking/skill/SKILL.md) covers summary and tile queries.
A Temple Ship Quick Build with only the loadout description changed failed the preview before
the fix. The same package then returned 4,080 stops, marked the spare slot outside the grid and
opened a tile overlay. Independent review of the original map reproduced the error, then verified
opening by menu and shortcut, selecting a floor, checking a shot and reopening the preview.
No UI changes were needed. Targeted bake, mapmaking and viewer tests passed. No battle check
was needed for the read-only change.
