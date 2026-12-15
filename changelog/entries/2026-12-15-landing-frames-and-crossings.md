### Preserve required landing frames, release interrupted handles and warn about unreliable barriers

[Compile](../../tools/editor/compiler.py) keeps a landing frame required by the project's zones and
warns about its override. [EXP-161](../../research/experiments/EXP-161-landing-frame.md) reproduced
the wrong landing and verified all six positions after a rebuild. The [view gizmo](../../tools/viewer/web/view_gizmo.js)
cancels interrupted drags. The [browser test](../../tools/viewer/tests/browser_smoke.py) failed on
lost capture before the fix and passed after, along with the shared controls check.

[Flags](../../tools/editor/flag_edits.py) warn once per suspect mesh. [KB-66](../../KNOWN-BUGS.md)
remains open. The original fence has a hull with collision disabled, recorded in
[F-357](../../research/findings-register.md). No collision is added automatically.
See the [guide](../../tools/release/guide/guide.html#flags), [missions](../../tools/mapmaking/skill/references/missions.md)
and [pieces](../../tools/mapmaking/skill/references/pieces.md). The [command test](../../tools/mapmaking/tests/test_map_runs.py)
checks both warnings through mapmaker compile. Also checked the compiler, flag cases, guide, skill texts and repo.
