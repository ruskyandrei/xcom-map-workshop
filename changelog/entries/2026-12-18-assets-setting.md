### The assets setting: where the user's own models, materials and looks are kept

A new setting, `assets` ([settings.py](../../tools/viewer/settings.py) `KEYS`), names the folder of the user's own
models, materials and saved looks (the asset library plan, 4.2). Unset, it is an `assets` folder beside the projects,
found by the rule the prefab library already followed, now one function both take (`beside_projects`): in a release
the editor's own folder, which Setup never replaces; under Documents\XCOM Map Workshop otherwise; and a portable copy
unpacked somewhere new, with no projects folder set, takes the library an earlier copy kept in Documents when its own
holds nothing, so an upgrade by unpacking never puts the user's assets out of sight. `viewer.py settings` lists and
sets it, `viewer.py doctor` checks it can be written, and the editor log and bug reports write it as `<assets>`
([editor_log.py](../../tools/viewer/editor_log.py) `roots`).

A workspace keeps an assets store of its own ([workspace.py](../../tools/mapmaking/workspace.py) `STORES`,
`SETTING_OF`; `.mapmaker/assets`), which `init` writes into its settings file, and keeps clear of the user's
(`user_stores`). A workspace made before this has no `assets` in its file and takes `.mapmaker/assets`, beside its
projects, so the doctor's check that every store is the workspace's still holds. The contract's list of what a
workspace's settings file holds says so ([editor-contracts.md](../../research/editor-contracts.md) section 23).

- Checked with [test_asset_settings.py](../../tools/viewer/tests/test_asset_settings.py) (the default, a setting and
  its clearing, the portable copy finding the Documents library, the doctor, the settings command's listing, the
  log's placeholder), the prefab library's setting tests (`SettingTests`, unchanged) and
  [test_workspace.py](../../tools/mapmaking/tests/test_workspace.py) (a new workspace's assets store, an older
  workspace's settings file without it).
- Agent use: a workspace's stores now include `assets`; the `mapmaker asset` commands that read and write it come
  with the asset store. Nothing reaches the user's own assets folder from a workspace.
