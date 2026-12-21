### Use denser lossless compression for full map builds

[Direct builds](../../tools/editor/build.py), [project requests](../../tools/viewer/viewer.py)
and new [queue entries](../../tools/viewer/buildqueue.py) use compact compression for full maps.
Quick, private preview and prefab builds keep standard compression. The
[runner](../../tools/viewer/builds.py) preserves explicit choices and old jobs on resume or restart.
Paint detail stays at full resolution unless requested separately.

The [API contract](../../research/editor-contracts.md) covers the per-attempt flags.
Agents can use `mapmaker build <key>` and inspect the verified package options, or request
`--no-compact` for standard compression. The direct builder also supports `--no-compress`.

Checked the [command and manifest](../../tools/editor/tests/test_build.py),
[project route](../../tools/viewer/tests/test_builds.py) and
[queue recovery](../../tools/viewer/tests/test_buildqueue.py) with the
[test writer](../../tools/viewer/tests/viewer_fixtures.py) and ran the repository checks.
