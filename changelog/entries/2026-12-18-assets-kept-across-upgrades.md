### The user's assets are kept across editor upgrades

What a user imports is kept by every way the editor is upgraded (the asset library plan, 4.2 "Kept across upgrades"
and 17.4):

- **No release carries an assets folder.** [make_release.py](../../tools/release/make_release.py)'s
  `REFUSED_FOLDERS` names `assets`, so neither the staged release nor the zip can hold one (the release smoke test's
  zip check refuses one too, through the same `refused`): a zip unpacked over an older copy never overwrites
  `<editor>\assets`, and Setup's files, copied from the stage, never reach it.
- **Setup and its uninstaller** delete `{app}\tools` and `{app}\python` only; the note at the top of
  [installer.iss](../../tools/release/installer.iss) now names the assets among what an upgrade or uninstall keeps.
- **The folder** follows the projects (the `assets` setting's default, beside them, or a library already under
  Documents for a portable copy unpacked somewhere new), and an older editor's records are read as they are and never
  written on open (the asset store, earlier today).

- Checked with [test_asset_upgrades.py](../../tools/viewer/tests/test_asset_upgrades.py): the kept schema-1 library (a
  model, a material with two pictures, a saved look) after a portable copy unpacked over the old one, and beside it
  finding a library under Documents, one the shared settings name, and one moved into its folder (an older copy's
  folder it is not told of left as it was); in each, every file byte for byte as before, nothing written on open, and
  the older code's cache entry made again. [test_release.py](../../tools/release/tests/test_release.py): the
  installer's delete sections name only tools and python, its code deletes nothing, its note names what is kept, its
  deletes applied to a scratch `{app}` leave the user's folders byte for byte, and an assets folder planted in a stage
  (under tools/ or at its top) is refused.
- Known gaps: the real Setup is not run by any test or by the smoke test: on the release computer it would register
  that computer's own installation again (the same AppId), replace its Start menu shortcut and write its settings.
  An installed upgrade stays a step of the release's own checks by hand. The user guide and GETTING-STARTED say
  nothing of assets yet: the editor's page has none until a later stage.
- Agent use: none changes; a workspace's assets live in its `.mapmaker/assets`, which no upgrade touches.
