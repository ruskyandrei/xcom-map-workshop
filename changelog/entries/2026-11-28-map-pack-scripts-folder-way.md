### A map pack's Install.cmd puts the pack's folder into LWRMapPacks on LWR 3.00.00 beta 18 and later

Stage B3 of the fixes batch plan, the scripts a map pack's zip carries
([pack_scripts.py](../../tools/viewer/pack_scripts.py)), with decisions 1 to 4's defaults: the scripts kept, thin.

- **The two ways.** The folder way when the game's `XComMutator.u` holds `LWRPackEnumerator` (Long War Rebalance
  3.00.00 beta 18 and later): the pack's folder copied into `CookedPCConsole\LWRMapPacks` (made when missing), the
  drop-in exclusion lines added to `DefaultRandomSpawns.ini` as before (the pack's ini can't carry them), the state
  file with route `packs`. Uninstall deletes the folder whole, and `LWRMapPacks` too when the install made it and
  nothing else is in it, and takes the lines back. Every other install goes the classic way, unchanged (plain Enemy
  Within, Long War, LWR 2.x); an LWR 3 beta before 18, which reads cards and no folders, too, and the script says so.
  The third argument is `packs` or `classic`.
- **This pack as 0.6.0 to 0.7.2 left it** is taken out before either way: by its state file, as before (route
  `cards` still understood: its files by checksum, its folder once empty; the hold while "the card, changed since,
  still names" the maps goes, since no supported LWR reads cards), and a folder `CookedPCConsole\<Folder>` holding
  this pack's own card (pack.json's `oldCard`), copied there by hand: its card, README and map files are deleted, the
  folder once empty, and the script says how many. A folder of that name with another pack's card is left and named.
- **The running-game test goes by the image's folder** (KB-7's test on the players' side; the editor's own is part
  E's): a process whose image lies in the game's `XEW\Binaries\Win32` and is `XComEW.exe`, or a copy of it under
  another name (the same size as the `XComEW.exe` there and the same first 64 KB). A launcher is no copy; a game of
  another folder no longer stops an install; where the processes' images can't be read, any XComEW still does.
- **The closing lines** say how to check (`Mutate LWRMapTest Packs` in the game's console) and what
  `Removing : <Folder>` in Launch.log means (the exe is not the one LWR's installer patches: run it again). A pack.json
  with no ini (a zip of an older editor) is refused with that sentence.
- **Checked:** `viewer`. [test_manager.py](../../tools/viewer/tests/test_manager.py): on a made-up game whose
  `XComMutator.u` holds `LWRPackEnumerator`, the folder in `LWRMapPacks` and no config touched, a newer version over
  it, a file of a map's name elsewhere named, Uninstall back to the files before (with `LWRMapPacks` there before, it
  stays), the classic way then the folder way over it; the classic tests unchanged.
  [test_pack_scripts.py](../../tools/viewer/tests/test_pack_scripts.py): the drop-in lines taken back with the folder
  (an ini the player edited included); a state file of the cards way taken out first; a hand-copied old folder with
  this pack's card taken out, a file of another kind left, another pack's card left and named; a classic install
  whose lines an LWR update took away; an LWR beta that reads cards; a stand-in program copied as `XComEW.exe` and
  as `XCOMLauncher.exe` into a made-up game's `Binaries\Win32`, the renamed copy running: Install refuses; with
  another program as `XComEW.exe`: it installs. The scripts' tests no longer skip while a game of another folder runs
  (they ran so here). Not run on a real game copy: that is the game check of stage B5.
