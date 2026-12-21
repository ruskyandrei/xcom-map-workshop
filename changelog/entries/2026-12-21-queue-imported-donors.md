### Include maps imported during a piece scan

Removed KB-68 ([F-1034](../../research/findings-register.md#toolchain)). The [library
runner](../../tools/viewer/library.py) records pending names, checks their current files on
completion or restart and merges eligible newcomers together. The [scan](../../tools/viewer/library_scan.py)
only loads retained donors for replacements. A first scan is still an explicit action.

[Worker tests](../../tools/viewer/tests/test_library_imported.py) checked three rapid imports
against a full scan, removal, replacement, failure and restart. [Agent checks](../../tools/mapmaking/tests/test_game_scene.py)
exercise `mapmaker prepare <map>` with and without `--no-library` as described in the
[shipped skill](../../tools/mapmaking/skill/references/published-projects.md).
Checked with stand-ins for workers and the editor connection. Live UI timing remains untested.
