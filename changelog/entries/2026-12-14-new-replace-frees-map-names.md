### `mapmaker new --replace` frees the replaced project's map names

`mapmaker new <map> "<name>" --key <key> --replace` left the project it replaced in the workspace's store, where it
kept its map names, so the new project of the same name was given others (`<Name>2`, `<Name>_2`), and a later
`publish` stopped on the clash between them.

- [page_steps.py](../../tools/mapmaking/page_steps.py) `SetAside`: before the page's Clear map makes the new project,
  the old one (the workspace's own draft: `replaceable` still refuses a map fetched from or published to the user's
  editor) is moved, never deleted, out of the workspace's store into a new run of the map: the run keeps the
  project's saved bytes as its `project.json` and, under `replaced/`, its file, its folder of state and every build
  folder made of it (the builds' manifests name it). Its map names are then free, and the new project takes them.
  When the new base is not made (a Clear the page refused, the map not prepared, anything raised), everything moved
  is put back where it was. Where a page keeps unsaved changes of the old project, it is left in the store as before,
  and the answer warns that its names stay taken (`old-project-kept`). The answer names the run
  (`data.replaced.setAside`, an `old-project-set-aside` note with the new names), and the run is about the replaced
  project, so it is no evidence of the new one (as the map's earlier runs).
- The `--replace` help and the skill's base-map page
  ([base-map.md](../../tools/mapmaking/skill/references/base-map.md)) say so.

Checked: [test_page_steps.py](../../tools/mapmaking/tests/test_page_steps.py)
`test_new_replace_frees_the_old_projects_map_names`, with a stand-in Clear that asks the server's own names
(`outputnames.Service`) as the page does: a project and a build of it; a replace whose Clear fails leaves both where
they were; a replace that works gives the new project the old one's names (before the change it was given others,
which the case of a kept draft still shows), and the old project's bytes and build are in the run; a project with a
draft stays in the store with a warning. `test_new_replace_starts_a_base_over` now finds the old project in the run,
not the store.

Agent use: `mapmaker new --help` (`--replace`) and the skill's base-map page say it; the answer names the run that
keeps the old project.

Known gaps: a stop of the process between the move and the new project's save (a power cut) leaves the old project in
the run, named in its record's `setAside`, to be put back by hand.
