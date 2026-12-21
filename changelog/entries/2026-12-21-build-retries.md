### Keep the chosen package options in build retries

[Run proofs](../../tools/mapmaking/map_runs.py) and [checks](../../tools/mapmaking/project_checks.py)
give the agent a retry command that keeps the original build mode, compression and paint choices.
The [Build route](../../tools/viewer/viewer.py) checks supplied options with the
[same validator](../../tools/viewer/builds.py) as the queue before taking a snapshot.
The existing `mapmaker build` help and skill cover these flags. No new command is required.

Checked 88 mapmaking and 58 viewer tests plus repository checks. These include stale attempts,
replaced packages, invalid option types, checked and unchecked inputs and queue restart. On an
isolated workspace the agent forecast, compact Quick build, run-specific size and build checks
completed. The map check reported five warnings and three items for judgment, with no error or
skipped area. Nothing was installed or launched in game.
