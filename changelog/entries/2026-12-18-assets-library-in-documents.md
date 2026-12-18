### The user's assets library is kept under Documents for every copy of the editor

The `assets` setting's default is now `Documents\XCOM Map Workshop\assets` for every copy of the editor, installed or
portable, run from a release or from the repository, whether or not its own folder can be written
([settings.py](../../tools/viewer/settings.py) `assets_default`); only a folder the settings name overrides it. It no
longer follows the projects folder, which in a release is the editor's own: a portable copy of a newer editor
unpacked into a new folder found no library in the older copy's folder, and deleting that folder deleted the user's
imports. Now every copy finds the same library, and no copy's folder holds it.

- **A library beside the projects** (the default of earlier builds of the asset library, never released) stays in
  use while the settings name no assets folder, the Documents folder holds nothing and that one holds something.
  Nothing is moved or copied: the user names it in the settings or moves its files into Documents, after which the
  Documents folder is the library.
- **Prefabs, projects, builds and imported maps** keep their defaults. The prefab library's rule is written out
  inline again, as before the asset library (the shared `beside_projects` function, which only the assets needed, is
  gone), byte for byte the code it was.
- **A workspace** of the map maker names its stores in its own settings file. One made before the asset library has
  no `assets` there, and the new default would have been the user's own library. `Workspace.settings`
  ([workspace.py](../../tools/mapmaking/workspace.py)) now takes the workspace's own folder for any store its file
  does not name. So `mapmaker asset` and the doctor's store check keep to `.mapmaker/assets`. The map maker's test
  fixture's user settings name an assets folder of their own
  ([mapmaking_fixtures.py](../../tools/mapmaking/tests/mapmaking_fixtures.py)), so no test reaches the real Documents
  library.
- Documents: [editor-contracts.md](../../research/editor-contracts.md) sections 24 (where the folder is by default
  and why, and the exception) and 23 (an older workspace's assets), the note at the top of
  [installer.iss](../../tools/release/installer.iss) (assets outside `{app}`; Setup still replaces and removes
  nothing of the user's), and [asset_store.py](../../tools/viewer/asset_store.py)'s opening note.
  GETTING-STARTED and the guide say nothing of assets yet and are unchanged.

- Checked with [test_asset_settings.py](../../tools/viewer/tests/test_asset_settings.py). It checks the default in
  Documents with projects named elsewhere, a release whose folder can be written and one whose folder can't, and a
  folder the settings name winning. It also checks that a library beside the projects stays in use and is never moved
  or copied, and gives way once Documents holds assets or the settings name a folder. The doctor and the settings
  command's listing of the default are checked too. [test_asset_upgrades.py](../../tools/viewer/tests/test_asset_upgrades.py)
  uses the kept schema-1 library. A portable copy unpacked over the old one, and one unpacked into a new folder (again
  after the old folder is deleted), both find the same library in Documents. A copy unpacked into a new folder takes
  the library the settings name. A library an earlier build kept beside an old copy's projects is used through an
  upgrade over it and found by a new copy once moved into Documents. In each case every file stays byte for byte,
  nothing is written on open, and the older code's cache entry is made again. Documents is a scratch folder in every
  test. [test_workspace.py](../../tools/mapmaking/tests/test_workspace.py) checks a workspace made before the asset
  library (unchanged, and failing before the workspace fix). The prefab library's setting tests are unchanged. The
  `viewer`, `mapmaking`, `release` and `repo` suites were run in full.
- Known gaps: the workspace's test server is given no assets folder on its command line (`viewer.py serve` takes
  none yet, and the server reads no assets): when the editor's page comes to read the library, the server's command
  must name the workspace's, as it does every other store. Nothing tells a user of an earlier build with a library
  beside its projects that the Documents folder is the default now; the rule keeps that library in use until they
  move it.
- Agent use: `python tools/viewer/viewer.py settings` lists the `assets` folder in use (`viewer.py doctor` checks it
  can be written), and `--assets <folder>` sets another. `mapmaker` workspaces are unaffected: their settings file
  names `.mapmaker/assets`, and one that names none takes that folder too. `mapmaker doctor` reports no store leaving
  the workspace, and `mapmaker asset list` reads the workspace's.
