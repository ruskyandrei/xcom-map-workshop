### Organise projects in real folders

[Project manager](../../tools/viewer/web/manager.js) and [Open and Save](../../tools/viewer/web/project_files.js)
share [collapsible folder rows](../../tools/viewer/web/project_folders.js). Tick a folder's matches, move a
selection and undo the move, or pick the destination for a new project. Search finds projects inside closed
folders. See [the guide](../../tools/release/guide/guide.html#project-folders).

The [project store](../../tools/viewer/projects.py) follows project IDs across Explorer moves.
[Discovery](../../tools/viewer/project_paths.py) skips internal folders and links. [Folder operations](../../tools/viewer/project_folders.py)
check file locations, revisions, names and neighbouring pictures before moving anything. [Pack export](../../tools/viewer/manager.py)
keeps equally named files and their pictures distinct. The editor creates folders at the top level. It lists
deeper folders made in Explorer by their relative paths. Prefabs stay flat.

Agents can discover paths with `mapmaker projects --editor`. See `mapmaker project-folder --help` and
the [shipped instructions](../../tools/mapmaking/skill/references/published-projects.md#project-folders) for previews.
With permission, repeat the previewed operation with `--apply` and list the IDs and paths again.
[Command tests](../../tools/mapmaking/tests/test_fetch_selection.py) exercise preview, create, move, rename
and removal against a test editor. [Store tests](../../tools/viewer/tests/test_project_folders.py) cover conflicts,
rollback, external moves, links, recovery and archive contents. The [browser check](../../tools/viewer/tests/browser_project_folders.py)
uses a temporary library and checks the manager at three widths, duplicate names, Save as and ordinary Save.
Checked with the viewer, node, mapmaking, repo and release suites. No game run or installation change.
