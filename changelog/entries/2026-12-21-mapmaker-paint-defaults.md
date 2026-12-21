### Match mapmaker builds and validation to the new paint defaults

[Mapmaker build](../../tools/mapmaking/map_runs.py) and [fresh validation builds](../../tools/mapmaking/map_validation.py)
use compact compression and 256-pixel paint pages by default on full maps. Quick builds retain standard
compression and the 512-pixel limit. `mapmaker build --help` lists both independent switches.
`--no-paint-256` retains finer paint detail. `--no-compact` selects standard compression. A full queue
request supplies both choices explicitly. Build identity keeps only enabled options, so a retry of a
historical attempt still uses the original settings.

The [installed skill](../../tools/mapmaking/skill/SKILL.md), [ground guide](../../tools/mapmaking/skill/references/ground.md)
and [checklist](../../tools/mapmaking/skill/references/checklist.md) describe the close-up tradeoff.
Use `mapmaker validate <key> --existing` after a build with custom flags to check that same attempt.
The [command checks](../../tools/mapmaking/tests/test_build_evidence.py) and
[run checks](../../tools/mapmaking/tests/test_map_runs.py) exercised both modes, independent overrides, queue
requests, history, help and manifest mismatches with a stand-in editor. Skill examples, paint estimates
and repository checks were also run. No real build or game session was needed for the command changes.
