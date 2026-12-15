### Compare full editor sessions and the installed picture workflow

The [probe](../../tools/viewer/perf_probe.py) with [the Bar session](../../tools/viewer/tests/perf_session.js)
now measures pointer input to draw, Add browsing, mixed pastes, light editing, floor changes,
save and reload, and an optional prefab pan, edit and undo. [EXP-165](../../research/experiments/EXP-165-editor-performance-checks.md)
records the comparisons and remaining gaps. [F-412](../../research/findings-register.md#f-412--bone-textures-on-discarded-skinned-copies)
identifies the extra textures in the earlier mixed test. KB-98 through KB-100 remain for merge.

Viewer, Node, mapmaking, release and repository suites passed with seven optional skips. Staged
`mapmaker inspect`, `shots top`, `shots sides`, `shots prefab` and `prefab check` passed in an isolated
workspace. All 21 changed page modules passed name checking. The full page still has the seven
known findings elsewhere and the document browser run still reproduces KB-101. No game launch.
