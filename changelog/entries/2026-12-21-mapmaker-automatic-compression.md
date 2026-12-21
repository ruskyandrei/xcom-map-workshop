### Apply lossless compression automatically to Quick and full mapmaker builds

[Mapmaker](../../tools/mapmaking/map_runs.py) now applies the same compact lossless compression to new
Quick and full builds. The saved attempt records its settings with its input snapshot. Both build routes
send explicit choices so older commands and diagnostic retries can still reproduce earlier packages.
Existing run identities and package verification stay tied to the settings used at the time.

`mapmaker build --help` and [`mapmaker validate --help`](../../tools/mapmaking/map_validation.py) explain
the automatic step and paint defaults. Quick builds keep 512-pixel paint and full builds default to
256 pixels. The [shipped skill](../../tools/mapmaking/skill/SKILL.md), [ground guide](../../tools/mapmaking/skill/references/ground.md)
and [checklist](../../tools/mapmaking/skill/references/checklist.md) cover the paint flags, checking measured sizes
and validating a chosen attempt.

Targeted [run](../../tools/mapmaking/tests/test_map_runs.py) and
[command](../../tools/mapmaking/tests/test_build_evidence.py) checks used a stand-in editor for Quick and
queued builds, saved manifest identities, historical retries and explicit overrides. Also checked CLI help,
the skill examples, paint forecasts and the repository rules. No live editor or game was used for these checks.
