### Keep the project list available when one file has damaged output names

The [project reader](../../tools/viewer/projects.py) checks the output record and each package
name before the manager or queue uses it. A damaged file gets its own error. A readable copy
still wins over a damaged one at a higher revision, and package names remain claimed. Older projects
can still omit output names. Saves keep their existing checks. Removed KB-215
([F-1025](../../research/findings-register.md#toolchain)).

Agents can use [`mapmaker projects --editor <url> --json`](../../tools/mapmaking/skill/references/published-projects.md)
and inspect `data.unreadable`. The [command test](../../tools/mapmaking/tests/test_project_patch.py)
checked the same error through the command and `/manager.json` on a temporary editor, with all
project files unchanged. The [store](../../tools/viewer/tests/test_projects.py) and
[manager](../../tools/viewer/tests/test_manager.py) tests covered legacy names, duplicate files,
renames, claims and queue estimates. The checks used scratch data and required no game launch.
