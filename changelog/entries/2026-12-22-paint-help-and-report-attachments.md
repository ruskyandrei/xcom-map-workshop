### Point agents to map painting and describe original report attachments

[Paint help](../../tools/mapmaking/paint_commands.py) now directs an agent to `mapmaker patch apply`
for a saved workspace map, `mapmaker api paint` for a generator and `paint apply --prefab` for a
saved workspace prefab. The [command test](../../tools/mapmaking/tests/test_paint_commands.py)
opens `mapmaker paint --help` and checks all three paths. The shipped skill already describes them.

The [bug report's README](../../tools/viewer/bug_report.py) explains which paths the editor replaces,
that paths in the report text stay, and that optional model and source files are attached with their
original bytes and metadata. The [report dialog](../../tools/viewer/web/index.html) also explains
what stays unchanged before a ZIP is saved. The
[archive test](../../tools/viewer/tests/test_bug_report_assets.py) checks the README next to a
redacted setup path, the author's text and the unchanged model bytes.

Reviewed the command output and exercised the generated ZIP through the report tests. The focused
mapmaking paint and skill text tests (30) and viewer report tests (10) passed.

The independent Edge review found Build physically covering the report it opened. Corrected the
[window order](../../tools/viewer/web/style.css) and [keyboard handling](../../tools/viewer/web/build_play.js).
The [browser regression](../../tools/viewer/tests/browser_projects.py) clicks the report field,
replaces its text with Ctrl+A and returns to the same build. The reviewer retested both entries
at widths from 800 to 1280, including a 430-pixel-high window. Pointer, Tab, Escape and local
ZIP creation passed, with and without originals. This is a local reporting control and requires
no new game or mapmaker operation.
