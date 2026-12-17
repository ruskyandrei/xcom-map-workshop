### Show mission names in the Build dialog

[Build](../../tools/viewer/web/build_play.js) previews the open project's current mission
identity, including unsaved changes. The [summary](../../tools/viewer/web/build_options.js)
shows the family, installation choices and a link to Map settings. When a previous game
name or family changes, it compares the proposed name with the
[last built package](../../tools/viewer/builds.py) and warns about existing saves.
A past build alone cannot establish which version was installed or shared.

Checked [the comparison](../../tools/viewer/tests/build_options_test.mjs) and
[package status](../../tools/viewer/tests/test_builds.py), the queue and the repository suite.
A temporary Quick Build used the same preview as `mapmaker settings show`. In the browser
the link focused the identity section, a new unsaved title appeared beside the previous
one, and Cancel left the project unchanged. Checked at 1024 × 680 and 800 × 500 without
launching a game. The change adds a read-only view to the existing agent workflow.
Agents can already review proposed records with `mapmaker settings identity --help` and
read the last build's names from its manifest.
