### Skip graphics for deleted originals when opening a saved map

[Project opening](../../tools/viewer/web/project_open.js) checks the saved overrides against the
actual base actors and their dependencies. In Neutral, [scene construction](../../tools/viewer/web/scene_pieces.js)
keeps exact mesh bounds and source identities but defers drawing work for safe deletions.
[This map](../../tools/viewer/web/pieces.js) requests their previews on demand. Reset all,
[recovery](../../tools/viewer/web/document_session.js) and [Game lighting](../../tools/viewer/web/game_look.js)
prepare original parts before they need them. A failed request can be retried before the
edit is applied. Up to four generated shape reads can start ahead of normal assembly.
The [opening log](../../research/editor-contracts.md) reports the combined work.

[EXP-171](../../research/experiments/EXP-171-saved-project-opening.md) records paired timings on
unchanged saved documents. One older partial clear opened in a median 4.26 s instead of 5.33 s
in a fresh browser context. Gains vary. Geometry, initial export work and the first use of deferred
graphics still cost time. [F-417](../../research/findings-register.md) records the limits.

Checked the [opening rules](../../tools/viewer/tests/project_open_test.mjs), [browser workflows](../../tools/viewer/tests/browser_projects.py),
targeted viewer and mapmaker suites and repository checks. An installed agent uses the existing
[page session](../../tools/mapmaking/page_runner.py) through commands such as `mapmaker shots top`.
Verified a saved clear through that session with unchanged file bytes and all 841 overrides.
Existing commands, project formats and discovery stay the same. No game launch.
