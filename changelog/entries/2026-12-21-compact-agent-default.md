### Keep agent build choices aligned with the editor

[Map builds](../../tools/mapmaking/map_runs.py) choose compact lossless compression
for a new full build and standard compression for Quick. The agent can override either
choice with `--compact` or `--no-compact`. Full paint detail is unchanged unless the
author asks for `--paint-256`. Saved attempts keep only enabled options while a
request for a standard full build sends an explicit opt-out. Retrying an older full
build preserves its standard compression.

The [validation command](../../tools/mapmaking/map_validation.py) supplies both packaging
arguments when it makes a fresh build. Agents can use `mapmaker build --help`, the
[installed skill](../../tools/mapmaking/skill/SKILL.md) and `mapmaker check size <key> --json`
to check package options and installed bytes. Checked the [command and evidence
tests](../../tools/mapmaking/tests/test_build_evidence.py), [attempt tests](../../tools/mapmaking/tests/test_map_runs.py),
skill examples and repository rules. The cover test double also checks the workspace
argument now supplied by the reader.
