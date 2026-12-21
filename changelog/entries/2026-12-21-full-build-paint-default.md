### Limit painted ground pages to 256 pixels by default on new full maps

[Direct builds](../../tools/editor/build.py), [project requests](../../tools/viewer/viewer.py)
and new [queued builds](../../tools/viewer/buildqueue.py) default to smaller painted-ground pages.
This can reduce close-up detail. Quick builds, private previews and prefab tests keep full detail.
The [runner](../../tools/viewer/builds.py) preserves existing queue rows and explicit choices.
Compression and paint resolution remain independent.

Agents can use `mapmaker build <key> --no-paint-256` to keep up to 512 pixels per page or
`--quick --paint-256` to preview the smaller pages. The [API](../../research/editor-contracts.md)
accepts `packageOptions.paint256`. Check the manifest's enabled options for each attempt.

Checked the [command, writer arguments and manifests](../../tools/editor/tests/test_build.py),
[project API and private jobs](../../tools/viewer/tests/test_builds.py), and
[queue conflict, resume and recovery](../../tools/viewer/tests/test_buildqueue.py) with the
[test writer](../../tools/viewer/tests/viewer_fixtures.py). Ran the repository checks.
These offline tests do not measure how the detail change looks in a particular map.
