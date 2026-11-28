# Known bugs

Bugs in the editor or its builds that are known and not fixed yet: what a user sees, how to work round it, and where
the cause is written up. A bug is added here when it is found and left (a game check that fails, a report, a review),
and taken out, with a line in the change ledger, when its fix is merged.

Each entry: an id (`KB-<n>`, never reused), what happens, since when, a workaround if there is one, the cause in a
line, and its finding in the [findings register](research/findings-register.md) where the evidence is.

## Open

### KB-1: A cover block grouped with a made wall keeps its cover when the wall is destroyed

- **What happens.** A made wall and an invisible cover block in one group (Break together), with no prop in the
  group: when the wall is blown up, the block stays. Units beside its tile still get high cover from an empty tile,
  and it still stops them walking there.
- **Since.** The version after 0.6.0. Before it, such a group stopped the Build ("a cover block and no breakable
  piece", review finding 36); now it builds and plays, with this left.
- **Workaround.** Keep the cover block out of the made wall's group, or add a breakable prop to the group standing
  by the wall part next to the block: when that part breaks, the prop goes and takes the block with it (a block that
  breaks with its group goes when a prop of the group is destroyed; the props of a group with a made wall went with
  their wall parts in the same game check). Or delete the block by hand where the wall is meant to go.
- **Cause.** A block that breaks with its group takes no damage of its own and goes only when a prop of its group is
  destroyed; a made wall passes its destruction on by damaging the pieces its parts list, which the block ignores.
  Letting the block take that damage would let ordinary shots break it too.
- **Finding.** [F-143](research/findings-register.md) (found in
  [EXP-88](research/experiments/EXP-88-review-fixes-in-game.md), check 1), which also names a fix to try: a hidden
  helper prop with no collision in the wall's group that takes the block with it.

### KB-2: A baked Build of a map whose only change is a larger grid stops

- **What happens.** A project that only grows the map's grid (Map grid), built with **Bake the lighting** on, stops
  in the lighting with `relight.py: error: --receivers-near needs an edit`. The same project built without baking
  is made.
- **Since.** 0.5.0, which added Map grid (found 16 November 2026).
- **Workaround.** Build it without baking (the default): a grown grid alone changes no light. Or bake it with any
  other change in the project, such as a cover block or a moved piece.
- **Cause.** The Build sends a project that changes nothing in the map but its size to the relight, which has no
  edit to relight and refuses; a grown grid with other changes takes the route that keeps the map's own lightmaps.
- **Finding.** [T-37](research/findings-register.md), which names the likely fix: a resize alone takes that route too.

### KB-3: A moved or deleted piece leaves its separate light and decals behind

- **What happens.** Some maps place a piece's light and decals as actors of their own around it. Moving or deleting
  the piece leaves them where it stood: URB_Bar's fog pod, moved, leaves its glow light and its three decals at the
  old place. Its smoke goes with it since 0.6.0.
- **Since.** Every version.
- **Workaround.** Move or delete the light yourself in the Lights view. The decals can't be picked in the editor and
  stay.
- **Cause.** The export carries with a piece only the effects placed with it; its lights are separate actors to the
  editor. It reads the decals (export 47: each with the piece it lies on, F-210), but the editor neither draws nor moves
  them, and the game keeps a decal as triangles stored on the surfaces it lay on.
- **Finding.** [F-50](research/findings-register.md) (EXP-11 run 2; the smoke's part fixed for export 30).

### KB-4: A pasted invisible floor wider than a tile sits by the ground under its first tile

- **What happens.** An invisible floor of more than one tile, pasted or placed on uneven ground, takes its height
  from the ground under its first tile alone, so it can stand above or under the ground elsewhere.
- **Since.** 0.4.0, which added invisible floors (recorded 16 November 2026).
- **Workaround.** **Fit to ground** in the piece panel fits it to all of its tiles; the panel shows the range.
- **Cause.** Placing measures the ground at the centre of the tile under the floor's pivot.
- **Finding.** None in the register; the change ledger's 16 November entry on placing invisible floors.

### KB-5: A made ground Block a storey high can be climbed onto from its side

- **What happens.** A ground **Block** 96 units high (one storey) does not stop units: a soldier ordered onto its
  top steps up from beside it, without using a ramp.
- **Since.** 0.6.0, which added made ground.
- **Workaround.** None known for certain. A block taller than a storey may stop units; not tried.
- **Cause.** Not found. Stepping up is not it (a 64-high block with stepping up off is not climbed, F-133), so the
  climb comes from another part of the game's path building.
- **Finding.** [F-129](research/findings-register.md) ([EXP-77](research/experiments/EXP-77-ground.md) run F).

### KB-6: A soldier on a map roof that breaks away under them stays at roof height

- **What happens.** On a map's roof set to **Breaks further in battle**, a soldier standing on a part that a blast
  breaks away stays in the air at roof height through the aliens' turn, and drops only when ordered to move.
- **Since.** 0.6.0, which added Breaks further in battle.
- **Workaround.** Order the soldier to move: they drop to the ground then.
- **Cause.** Not found. On a made floor the game drops the soldier at once (EXP-76 run E); a map roof's broken
  fragments don't.
- **Finding.** [T-47](research/findings-register.md) ([EXP-83](research/experiments/EXP-83-kept-roofs.md) run A).

### KB-7: A game started from a renamed copy of its exe is not seen as running

- **What happens.** If XCOM runs from a copy of `XComEW.exe` renamed `XCOMLauncher.exe` (a way some players skip the
  launcher), the editor does not see it running or closing: Game maps and Play in game allow installs and Undo while
  it runs, and a play's kept config can be put back too early.
- **Since.** Every version.
- **Workaround.** Start the game the usual way (Steam or its own launcher), or close it before using Game maps or
  Play in game.
- **Cause.** The editor looks for `XComEW.exe` in the process list.
- **Finding.** [F-84](research/findings-register.md).

### KB-16: A map pack made by 0.6.0 or before names folders of the computer that made it

- **What happens.** In the pack's zip, `packages\<map>\manifest.json` is the build's manifest as it was: it names the
  project file's folder (under the Windows user folder, so with the account name), the game install, the build's work
  folder and the files each stage read. Whoever gets the pack can read them.
- **Since.** Every version that exports map packs, up to 0.6.0. Fixed on main since 20 November 2026 (the pack writes a
  manifest of public fields, every text scrubbed of the editor's folders) and since 22 November with a guard for any
  other folder; in no release yet.
- **Workaround.** Delete `packages\<map>\manifest.json` from the zip before sharing it (nothing reads it: Install.cmd
  and the game use `pack.json` and the map files), or export the pack again with a version after 0.6.0.
- **Cause.** The pack export copied each build's manifest whole.
- **Finding.** None in the register: the editor review's finding 14, and the smaller built maps plan's P1 to P3.

### KB-22: A diagonal cover mark inside a patch level's rebuild volume gets no cover in the game

- **What happens.** A mark on a tile that one of the map's streamed patch levels reworks at the battle's start (for
  CSmallScout_Farm, `patch_farm`'s eight volumes: around tiles (42..48, 24..30), (59..65, 37..43) and six more) is
  written by the Build and then worked out again by the game, which never writes diagonal cover back: no cover there,
  in every mission. The Diagonal cover view puts a warning triangle on such a mark (picked: the area dashed, the
  reason in its panel) and the Build warns of it, but the mark still gives no cover there.
- **Since.** The branch that places diagonal cover by hand (23 November 2026); the map's own marks are not affected
  (their makers kept the patch volumes off them).
- **Workaround.** Move a mark with the warning triangle off the area its panel names (drawn dashed when it is
  picked). A cleared map is free of it: its build streams none of the map's patch levels.
- **Cause.** The Build's reading of the battle's rebuild (`native_copy.rebuild_order`) takes the base level's volumes
  only, and the export counts a patch level's volumes without their places; with them added, the rule matches every
  tile EXP-95's save shows reworked bar one, a meld container's.
- **Finding.** [F-162](research/findings-register.md) (EXP-95's save read tile by tile).

### KB-27: An LWR 3 campaign's UFO crash site can crash at its start; a built map with a large start-up rebuild makes it certain

- **What happens.** A campaign's Crashed Raider mission under LWR 3.00.00 beta 17 crashes the game a few seconds
  after the map comes up. With a drop-in pack's `RaiderDeepWoodsFixed` (a variant of `CLrgScout_DeepWoods`, builds of
  0.6.0 and 0.7.0) it crashed every time (4 of 4); with no pack, on the game's own `CLrgScout_DeepWoods`, the same
  save started the mission once and crashed the next time. A battle opened directly (Play in game, no campaign) never
  crashes: it makes no mission-start save.
- **Since.** Seen 25 November 2026. The race is LWR's; our builds make it far more likely.
- **Workaround.** With a pack map: take the pack's folder out of `CookedPCConsole` for that mission and put it back
  afterwards. On the game's own map it is a matter of timing: load the save and launch again (an Ironman campaign
  always makes the mission-start save; others make it only with Autosave on). A copy of LWR's `LWRebalance.u` whose
  `RebalanceMutator.UFOFogLiftStart` returns before starting its fog timer (the 19-byte `SetTimer` statement replaced
  by a return and no-ops of the same size) adds no fog viewers, so nothing races: a crash site played through to turn
  2 with it in a hidden run on the LWR v3 lab copy, and in the Ironman campaign the pack map's mission, which had
  crashed four times out of four, then started (26 November). The cost is that the UFO no longer shows through the
  fog.
- **Cause.** The campaign's mission-start save writes the world data's per-viewer sight maps on a worker thread, and
  LWR's UFO fog adds its viewers about 0.2 s after the save begins, which moves those maps under it. On the UFO
  missions that worked the save finished 0.03 to 0.10 s before the fog. A built map whose rebuild volumes make the
  battle's start-up rebuild big (11,771 to 14,216 tiles against the game map's 1,386 to 1,528) lost every time, but
  why is not settled: with the fog off, the same map's save took only 0.16 s. Reported to LWR's developers (a guard on `SaveInProgress()` before adding viewers);
  the Build's start rebuilds reach several times past what the changes need (plan written, not built).
- **LWR 3.00.00 beta 18** (26 November) changes `UFOFogLiftStart` (its timer is now 0.1 s) and adds
  `UFOFogSaveBusy` and `m_iUFOFogSaveWaits` to `LWRebalance.u`, by their names a wait for a save in progress; read
  from the package, not seen in a campaign yet. The fog-off copy above is beta 17's and does not apply to beta 18.
- **Finding.** [F-171](research/findings-register.md).

### KB-28: Under LWR 3.00.00 beta 18 a map pack the editor makes is not read

- **What happens.** A map pack exported by the editor (0.6.0 to 0.7.2) and installed by its Install.cmd, or copied
  by hand into `CookedPCConsole`, does nothing under LWR 3.00.00 beta 18: its maps never come up, a pack that
  replaces game maps leaves the game's own maps in use, and a mid-mission save on one of its maps crashes when loaded,
  since no line names the map's file.
- **Since.** LWR 3.00.00 beta 18 (26 November 2026). Betas 15 to 17 read the packs as made.
- **Workaround.** Move the pack's folder into `CookedPCConsole\LWRMapPacks\` and put an `XComLWRMapPacks.ini` in it:
  a first line `[XComMutator.LWRMapPacks]`, then each line of `card.lines` in the pack zip's `pack.json` with a `+` in
  front, saved without a byte order mark. Done so for a 39-map pack on the LWR v3 lab copy: the game read 90 map
  lines, 43 pictures and 206 landing zones with no map file missing, and every line it checked was found.
- **Cause.** Beta 18 no longer reads pack cards (`LWRMapPack_<4 digits>.upk`). A pack is a folder in
  `CookedPCConsole\LWRMapPacks\` whose lines are in its own `XComLWRMapPacks.ini`, and finding the folders needs the
  game exe as LWR's installer patches it. The editor's pack export and Install.cmd write the card and the beta 15
  folder.
- **Finding.** [F-172](research/findings-register.md).

### KB-29: A Build stops when a piece stands in an edited map building that has no listing of the shape it needs

- **What happens.** The Build stops while making the edit in the map: `native_copy.py failed (exit 1)`, and its log
  ends in `ValueError: no floor entry of the right shape to list <number> with`. Seen in two reports on
  Act1_IntroLevel (0.7.2): both of the map's buildings were moved, and a civilian body brought from
  URB_HighwayBridge (a physics prop) stands in the small one, `XComBuildingVolume_1`. Both builds stop the same way
  on main.
- **Since.** 0.5.0, which made the maps' own buildings editable.
- **Workaround.** Move every placed piece out of that building's floor boxes, or leave the building where the map
  has it (the Build edits a map building only when it changed). A piece counts when its box comes within 2 units of a
  floor box, so a piece that only reaches a few units in counts too. The error names the piece by a number only, and
  the Build stops at the first one, so check the whole building in the Buildings view. Both reported projects build
  with the pieces moved: the body 1.5 tiles out of the bus stop's open front, and in the second project a trash heap
  that reached 5 units in through the back wall moved 16 units away from it.
- **Cause.** To list a piece in an edited building by the rule, the Build copies a floor entry of the map's: one
  with a CutdownFloor for a piece cut down, else one without. It takes them from a template building, which passes
  over every building that saves mesh groups, and failing that only from the edited building's own entries. On
  Act1_IntroLevel the one building with entries saves mesh groups and the small one lists nothing. 22 of the
  install's maps have no template and a building that lacks one of the shapes; on eight of them a building lists
  nothing at all.
- **Finding.** [F-234](research/findings-register.md).

### KB-30: A baked Build of a project with about 580 or more copied pieces stops: the relight's command line is too long

- **What happens.** The Build stops while making the edit in the map: `native_copy.py failed (exit 1)`, and its log
  ends in `FileNotFoundError: [WinError 206] The filename or extension is too long`, just after the line that starts
  `relight.py`. Seen in a report on Act1_IntroLevel (0.7.2) whose project moves the map's two buildings whole, so
  that 589 pieces are copied into the map; its earlier revision, with 15 copies fewer, builds. It stops the same way
  on main.
- **Since.** The relight has named each copy on its command line since copies were first made in the map itself.
  Projects reach the limit now that whole map buildings, with every piece in them, can be moved.
- **Workaround.** Build with Bake the lighting off: the reported project builds that way. Its lighting is then not
  baked (the copies keep their originals' light and cast no shadows; moved and deleted pieces leave their shadows).
  Or keep the copied pieces under the limit: every moved or added piece with a mesh counts once, those from other
  maps too; effects, sounds and deleted pieces don't count. The reported project is about 3 pieces over, and each
  piece added after that takes another place. A shorter builds folder in the settings gains a few.
- **Cause.** Windows starts a program with at most 32,767 characters of command line, and the relight gets every
  copy as an argument of its own (`--native-copy <copy>=<source>`, about 53 characters each). The pieces it takes
  away already go in a file when there are more than 100; the copies don't.
- **Finding.** [F-235](research/findings-register.md).

### KB-31: On URB_Bar given another time of day, the sun does not shade the soldiers

- **What happens.** A project on URB_Bar that sets the time of day (the Map settings window's Sun, moon and sky) builds
  with the map lit by the new sun, its baked shadows traced again when it turned (a Build with baking), but in the game
  soldiers are not darker in a building's shadow than in the sun, and in some sessions they take no light from the sun
  at all. On URB_CommercialStreet the same sun shades them as the game's own maps do.
- **Since.** The time of day's Build (the game-likeness plan's T-S2 and T-S4). The same is seen on Bar built without
  any bake with the moon's own direction, so it is how Bar's soldiers take its sun, not the Build's shadows.
- **Workaround.** None known; the map itself is lit right.
- **Cause.** Not settled: the data the Build writes for moving things (the light's map of the level, the lighting
  samples' marks) reads as the game's own maps' do. A follow-up plan reads the game's light environment code.
- **Finding.** [F-203](research/findings-register.md).
