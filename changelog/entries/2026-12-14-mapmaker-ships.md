### The map maker ships with the editor

A release now carries the map maker, the shape tools it runs and the browser driver its pictures and page steps
need:

- [make_release.py](../../tools/release/make_release.py): the `mapmaking` and `shapes` folders ship; the command's
  families are read from `mapmaker.FAMILIES`, the skill and the workspace's starter texts are copied as Git lists
  them, and examples only from a tracked `examples/EXAMPLES.txt`. A staged file that no list names, a game package,
  or a workspace's, project's, build's, cache's or picture's folder stops the release. The band catalogue
  (`bake/looks/bands.json`: names and measured numbers, as the other look tables) ships. Notices take in the licence
  files inside each bundled package. The staged Python alone must import every map maker and shape module, run
  `mapmaker --help` and start the installed Edge with WebGL2.
- [mapmaker.cmd](../../tools/release/mapmaker.cmd) beside the editor's launcher: the editor's own Python on the map
  maker, the caller's folder, arguments and exit status kept.
- [tools/viewer/requirements.txt](../../tools/viewer/requirements.txt) pins Playwright with what it needs;
  [requirements-dev.txt](../../tools/requirements-dev.txt) now only names that file.
- [structure.json](../../tools/repo/structure.json): the shape tools are shipped code, an example is never imported
  by what ships, and the generator's run is the one more place that changes the import path (its script's folder).
- [smoke_release.py](../../tools/release/smoke_release.py): the unpacked `mapmaker.cmd` is run with no other Python
  about, from a workspace whose path has a space and an accented letter: init, doctor, skill update, the test server,
  prepare, new, generate, compile, a quick build, and the server stopped.
- [README.md](../../README.md), [GETTING-STARTED.md](../../tools/release/GETTING-STARTED.md): setting up a workspace,
  a sample brief, what the agent may and may not do, upgrading and recovery; the bundled software named.
- [editor-contracts.md](../../research/editor-contracts.md) section 23: what the map maker holds the editor to (the
  stop route, the workspace's settings file, the routes and page steps it uses, the result object).

Checked: the `release` suite (33 tests, the launcher run with the real embeddable Python) but for one test that waits
for two command families still being written, and `repo`. A trial release ran every map maker step of the smoke test
from its unpacked folder. Setup.exe grows from 76.5 MB to 102.7 MB, the zip from 116.4 MB to 157.6 MB, most of it the
browser driver.

Known gaps: the installer was not run. No example ships yet.
