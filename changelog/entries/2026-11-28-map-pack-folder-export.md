### The map pack export writes a folder for LWRMapPacks with its XComLWRMapPacks.ini, and no card

Stage B2 of the fixes batch plan: Export map pack (Manage projects) makes the pack Long War Rebalance 3.00.00 beta 18
and later read. Beta 18 reads no pack card any more (KB-28): a pack is a folder in `CookedPCConsole\LWRMapPacks` whose
lines are in its own `XComLWRMapPacks.ini`.

- **The zip** ([manager.py](../../tools/viewer/manager.py) `_pack`, split into `_project_files`, `_ini`,
  `_pack_notes` and `_write_zip`): the pack's folder is `CookedPCConsole/LWRMapPacks/<Folder>/`, holding the maps,
  `XComLWRMapPacks.ini` (the lines the card held, each map's together under a comment naming it,
  [pack_lines.py](../../tools/upk/pack_lines.py) `ini_text`, read back before it is written) and the README. Copying
  the zip's `CookedPCConsole` into the game's still installs it. No `LWRMapPack_<nnnn>.upk` is written.
- **pack.json schema 3**: `ini: {file, lines}` in place of `card`; per map `packLines` (the map's own lines of the ini,
  all four kinds) in place of `cardLines`; `root`; `oldCard`, the name of this pack's card as 0.6.0 to 0.7.2 wrote it,
  by which Install.cmd tells an old copy of the same pack.
- **The pack's number** stays in the saved record ([packs.py](../../tools/viewer/packs.py), the field `card`), no
  longer drawn against the install's cards (`packs.CARD` and `installed_cards` are gone): the shared landing intro's
  file name is made from it and must stay the same between versions of a pack.
- **Notes and warnings at export**, nothing refused:
  - a map whose name holds `_Bomb`, `_Rescue`, `_Extraction` or `_Assault`, every such map (before, only one with a
    picture of its own): the game drops the ending before every picture lookup;
  - a map file whose name another file under the install's `CookedPCConsole` has, outside the pack's own folders (new
    and old place; `packs.same_names`): the game uses one of two files of a name;
  - two lines of the pack with one DisplayName and one ShipType (beta 18 swaps a line in by both): the later is used;
    one DisplayName on two ShipTypes (a COverseer map's Destroyer and Raider lines) is right and not noted;
  - the drop-in exclusion: the ini can't carry it (LWR undoes a pack folder's config once it has read its lines), so
    Install.cmd goes on adding it;
  - the all-zero package GUID and the quick and stale builds, as before.
  The folder holds no config file but the pack's ini (a build holds map packages only; checked).
- **The READMEs** ([manager.py](../../tools/viewer/manager.py) `pack_readme`, `folder_readme`): LWR 3.00.00 beta 18 or
  later, the folder copied into `LWRMapPacks` and deleted to take the pack out, the ini's lines editable, the later
  folder name winning for two packs that replace one map, a mid-mission save on a pack taken out, what
  `Removing : <Folder>` in Launch.log means (the exe is not LWR's patched one), an old copy in
  `CookedPCConsole\<Folder>` that must go; the classic way for every other install.
- [installs.py](../../tools/viewer/installs.py): `rotation_plan`'s `cards` argument renamed `pack`, no change of logic.
- **Install.cmd**, until stage B3 makes its routes anew: the files are taken from the zip's new place, and the cards
  way (on an install that reads cards) copies the folder with its ini.
- The card's writer stays in [pack_card.py](../../tools/upk/pack_card.py) only for the lab's pack tool, until stage B4.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): `_pack` is no longer among the long functions.
- **Checked:** `viewer` ([test_manager.py](../../tools/viewer/tests/test_manager.py): the zip's layout and pack.json,
  the ini read back and typed through `pack_ini` in [viewer_fixtures.py](../../tools/viewer/tests/viewer_fixtures.py),
  names of its own and a lent picture, the shared intro in the lines, a saved pack's number drawn from the saved
  records alone, the map info lines; [test_pack_export.py](../../tools/viewer/tests/test_pack_export.py): a project
  left out leaves no line in the ini, a line the game can't read, the new notes, DisplayName and ShipType).
  The scripts' tests skipped on this computer while a game ran (they refuse then); stage B3 makes them run.
