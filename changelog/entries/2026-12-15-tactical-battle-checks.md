### Match the LWR Mobility display and check Tactical Preview in battle

A [fresh battle](../../research/experiments/EXP-167-tactical-limits.md) confirmed all nine movement
bands, the open-lane sight limit, a shot made available by raising either endpoint, loss of
ground cover in flight and a bridge shot blocked by an occupied step-out. See
[F-414](../../research/findings-register.md#f-414--movement-and-sight-limits-in-tactical-preview).
These were turn-one previews with ordinary units. Special flyer abilities and movement over
ladders still need separate checks.

[Movement](../../tools/viewer/web/tactical_movement.js) accepts the value shown in LWR, with
Up and Down to step through available values. Its 8.0 default keeps the same reach as before.
The [shared query](../../tools/shapes/tactical_queries.py) recovers the [internal stat](../../tools/shapes/tactical_routes.py)
before calculating either band. The [guide](../../tools/release/guide/guide.html#tactical),
[shipped skill](../../tools/mapmaking/skill/SKILL.md) and [command help](../../tools/mapmaking/tactical_commands.py)
explain how to use mapmaker tactical range or route with --mobility-tiles 8.6. Compare with
--mobility 13 for the same reach.

Checked the [movement field](../../tools/viewer/tests/browser_tactical.py) in the browser,
the [two command inputs](../../tools/mapmaking/tests/test_build_checks.py), and
[sight and reach boundaries](../../tools/bake/tests/test_tactical_tiles.py) from the battle.
Replayed the same Waterworks build in a temporary editor. Entering 8.6 reproduced the
nine movement results. The inspector matched both flight directions, the sight boundary
and the effect of occupying and freeing the step-out. No project changes were made.
