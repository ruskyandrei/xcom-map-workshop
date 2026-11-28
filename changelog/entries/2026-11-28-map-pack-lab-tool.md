### The lab's map pack tool reads and puts packs the LWR 3.00.00 beta 18 way; the card's code retired

Stage B4 of the fixes batch plan, for the game check of stage B5.

- [pack_test.py](../../tools/lab/pack_test.py), the map pack game test's hands:
  - `put` copies a pack's folder, found by its `XComLWRMapPacks.ini` (in a zip, an unzipped pack's
    `CookedPCConsole\LWRMapPacks`, or the folder itself), into a lab copy's `CookedPCConsole\LWRMapPacks`, made if
    missing; `take` deletes what was put, and `LWRMapPacks` when the test made it and nothing else is in it.
  - `put --old-place` copies it where 0.6.0 to 0.7.2 put a pack, `CookedPCConsole\<Folder>`, with this pack's old card,
    to see Install.cmd take an old copy out: an old zip's folder with its real card, or a new pack's folder without
    its ini and with a stand-in named as pack.json's `oldCard` (Install.cmd goes by the name and deletes it before the
    game starts).
  - `first-mission` writes a pack folder whose name sorts last, `LWRMapPacks\zzXComLabFirstMission`, with one `+Maps=`
    line (the first mission's record with a pack map's file, family and streams, [pack_lines.py](../../tools/upk/pack_lines.py)
    `map_text`): the later folder wins a display name, so a new campaign starts on that map.
  - `read` knows the lines of LWR 3.00.00 beta 18 and 19 and of the engine's DLC finder: the folders found
    (`DevDlc: Found DLC dir`), merged and dropped (`Removing : <Folder>`), each folder's counts, a folder with no ini,
    no pack folders, the folders read, the summary, `Mutate LWRMapTest Packs`, lines kept out of rotation, map info
    (`LWRMAPINFO`), and a mission start's streamed levels as beta 19 lists them (with spaces). The card's lines of
    betas 15 to 17 are gone. With `--pack` (a pack.json of schema 3 or 2, or a pack's ini) it judges each map line
    and compares the folder's counts with the pack's; a folder the engine dropped or one with no ini fails every line.
    The lines that only say how many maps of a type the game has are counted, not listed.
- **Retired**: the card's writer and reader (`tools/upk/pack_card.py`) and its test, their last user gone; `props.py`'s
  list of walkers and [ARCHITECTURE.md](../../ARCHITECTURE.md) section 3 no longer name them;
  [editor-contracts.md](../../research/editor-contracts.md)'s map info row says a pack's ini carries the lines. Links to
  the two files in the November change ledger and in EXP-85 are kept as plain names (as the retirement of
  `cursor_pick.py` did), their text otherwise unchanged.
- [tools/viewer/README.md](../../tools/viewer/README.md): the Export map pack section and its warnings rewritten for the
  folder in `LWRMapPacks` with its ini, the pack's number, the two ways of `Install.cmd` and the saved packs (needed
  here because it linked the card's module).
- **Checked:** `lab` ([test_pack_test.py](../../tools/lab/tests/test_pack_test.py), rewritten): put and take on a
  made-up lab copy, `LWRMapPacks` made and taken away or left when it was there, the pack found in its folder, above it
  and in a zip, a newer version, the old place with a stand-in or an old zip's card, the first mission pack (its folder
  last, its one line), and a made-up Launch.log in beta 19's forms: every kind read, the verdicts, the counts and the
  exit code; `upk`, `repo`. Read on the two beta 18 and 19 runs' logs of the LWR v3 lab copy with that copy's pack:
  90 of 90 lines found and used, the folder's counts the pack's (90 map, 43 picture, 206 landing lines).
