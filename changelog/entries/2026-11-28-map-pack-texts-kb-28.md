### Map packs for LWR 3.00.00 beta 18: the texts, and KB-28 taken out

Stage B6 of the fixes batch plan: what the page, the Build and the documents say of map packs, now a folder for
`CookedPCConsole\LWRMapPacks` with its lines in `XComLWRMapPacks.ini` (the zip's README and the folder's README were
written anew with the export in stage B2, and the viewer's README in stage B4).

- **The page.** The project manager's titles ([index.html](../../tools/viewer/web/index.html): the Pack list, By and
  Export map pack) and its two messages ([manager.js](../../tools/viewer/web/manager.js): a saved pack's line shows its
  folder and the version the export will be, no card number; the export's answer names the folder with its ini for
  LWR 3.00.00 beta 18 or later); a comment in [missions.js](../../tools/viewer/web/missions.js).
- **The Build and the compiler.** A build's README says a map pack carries the map info lines in its
  `XComLWRMapPacks.ini`, and by hand they go there with a `+` ([build.py](../../tools/editor/build.py)); the compiler
  note `lwr-map-info-set` says the same ([mission_edits.py](../../tools/editor/mission_edits.py)).
- **The guide** ([guide.html](../../tools/release/guide/guide.html)): the Map packs section (the folder copied into
  `LWRMapPacks` and deleted to take it out, the ini's lines editable, the later folder name winning, a mid-mission save
  on a pack taken out, how to check it in the game and what `Removing : <folder>` means, Install.cmd's clean-up of the
  old form, a pack of 0.6.0 to 0.7.2 exported again), the Pack fields with no card number, the export's warnings, and
  the "share a map pack" task's sentence. Its pictures are not retaken here: the project manager's picture may show
  a saved pack's card number in its pack line (item 9). [GETTING-STARTED.md](../../tools/release/GETTING-STARTED.md):
  the list of what is edited and made names the folder and its ini. Its 0.6.0 and the guide's 0.6.0 New-in lines are
  left as they were (history); the next release's New-in row is the release's.
- **KB-28 is taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md)**, fixed by stages B1 to B4 (an exported pack is the
  folder and ini beta 18 reads, and Install.cmd puts it in `LWRMapPacks`). Its entry was wrong on one point: on beta
  18 and later an Install.cmd of 0.6.0 to 0.7.2 does not find the card class, so it takes the classic way (lines in
  `DefaultMaps.ini`), which works until LWR's installer next replaces that file; "does nothing" held for a folder
  copied by hand and for a pack installed the cards way before the game was updated. A pack made by 0.6.0 to 0.7.2 is
  exported again; no converter is made.
- **[The findings register](../../research/findings-register.md):** F-172 fixed, with a section of its facts: the
  card class gone from betas 18 and 19 (so an old Install.cmd went the classic way), the merge by DisplayName and
  ShipType, replaced and out-voted lines kept out of rotation for old saves, a README counted as a content file, the
  old place's files found too, the exe patch. F-142's sentence names the intro's file by the pack's number.
- **Checked:** `repo` (links, no folder of this computer), `viewer`, `editor`, `node`. The game check of the whole
  part, B5, waits for its run.
