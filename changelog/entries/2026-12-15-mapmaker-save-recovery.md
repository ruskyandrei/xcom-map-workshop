### Verify saved maps and recover interrupted workspace changes

[Project checks](../../tools/mapmaking/project_checks.py) flag unfinished prefab pastes.
[Source weights](../../tools/mapmaking/weight_checks.py) use the current save, [mesh selection](../../tools/mapmaking/piece_sources.py)
follows the prepared export and [needs](../../tools/mapmaking/project_needs.py) includes material donors.
[Builds](../../tools/mapmaking/map_runs.py) report progress and identify a lost submission by its exact
[queue request](../../tools/viewer/buildqueue.py). [Play controls](../../tools/mapmaking/play_checks_map.py)
keep separate results.

The [installed checklist](../../tools/mapmaking/skill/references/checklist.md) explains
[recover-candidate](../../tools/mapmaking/map_generator.py), [restore-replaced](../../tools/mapmaking/page_steps.py)
and safe retries after [settings](../../tools/mapmaking/map_settings.py) or [workspace](../../tools/mapmaking/workspace.py)
failures. Checked with the mapmaking, build queue and repository tests, including interrupted writes,
changed projects, two lost replies and retained play evidence. A missing settings run alone retained the
saved hash. Losing both receipts still requires review. No live project was restored.
