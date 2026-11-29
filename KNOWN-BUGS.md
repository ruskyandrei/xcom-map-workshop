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

### KB-36: A battle on a cleared EXALT HQ, played without Enable saving, can stay in a save that never ends

- **What happens.** A report of a play of an abduction made on a cleared EXALT HQ: with Enable saving unticked, the
  game tried to save and never finished, and ran slowly.
- **Since.** Reported on 24 November 2026 (0.7.2); not reproduced.
- **Workaround.** Tick Enable saving in the play window.
- **Cause.** Not settled. Long War's save and reload of an EXALT battle as it starts goes by the battle's mission type,
  which an abduction is not, and Long War 3 beta 18 took it out; Long War's reset of a hung alien turn saves and loads
  on any map, and a battle with saving off never finishes that save. Which one the report met needs its game log.
- **Finding.** [F-247](research/findings-register.md).

### KB-39: A deleted map piece that Long War backs with a hidden cover block leaves the block behind

- **What happens.** Under Long War, deleting some of a map's pieces leaves invisible cover where they stood. The game
  shows cover shields on empty tiles, and units can't see through the spot. The editor draws nothing there, and
  nothing there can be selected. On URB_Bar these pieces are its two dumpsters (behind the fence, around x -2700 to
  -2200, y -1440 to -1250) and its three moving vans (around (-2170, -1200), (-2540, 910) and (1870, 1390)). Many
  other maps have such pieces too (24 of the 40 checked), Truck Stop, Liquor Store and Commercial Restaurant among
  them.
- **Since.** Every release that deletes a map's pieces: the Build streams the map's Long War patch levels unless the
  map's pieces are cleared.
- **Workaround.** In Clear map, tick only **Long War's patch levels** (since 28 November 2026, project schema 13). The
  built map then streams none of Long War's patch levels, so their hidden blocks go. So do their other changes to the
  map: hidden ladders, lights and the scripts that adjust its pieces. In an editor without that row, put a piece
  where each block stands (each gives high cover), or clear the map's pieces, which drops the patch levels too.
- **Cause.** Long War's patch levels (`patch_bar` on URB_Bar) put hidden `XComLevelActor`s on `CoverPatch` box
  meshes in place of some of the map's own pieces. The Build takes a patch level's hidden piece out of its copy of
  the level only for a deleted or moved ladder (`ladders.helpers`), never for a cover block. The battle's tile
  rebuild over the deleted piece then finds the block and gives its cover.
- **Finding.** [F-265](research/findings-register.md).

### KB-40: New box draws over whole tiles at a level, whatever the Snap setting

- **What happens.** In the Buildings view, **New box** (N) draws a box over whole tiles, at the level nearest the
  point under the cursor and a storey high, with Snap off or at 24 too. Moving a box with its arrows and stretching
  its faces follow the Snap setting (since 29 November 2026); drawing one does not.
- **Since.** The Buildings view (prefab plan 5.3a).
- **Workaround.** Draw it, then stretch its faces with Snap off (or type its Bottom and Top) and move it with its
  arrows.
- **Cause.** `startVolumeDrag` and `tileBox` in
  [buildings_wiring.js](tools/viewer/web/buildings_wiring.js) count whole tiles from the grid's corner and the level
  under the cursor. Following Snap needs a rule for a click with no drag, which has no footprint with Snap off.
- **Finding.** None: an editor behaviour, read from the code.

### KB-41: In a quick Build, made ground and walls take one flat light from the nearest piece, deleted ones too, and no sun

- **What happens.** Built without Bake the lighting, a made ground patch (or a made wall or floor) shows in the game
  in one flat light, with no sunlight and no sun shadows on it, where the editor shows it lit by the sun and the sky.
  The light is that of whatever lit piece stands nearest the middle of its box, even one the project deletes: a large
  patch laid over LAbductor_FarmOutskirts, with the landed UFO deleted, took its light from a railing inside that UFO,
  lit by the UFO's green lights, and the whole patch came out olive green.
- **Since.** 0.6.0 (the even light of a made wall in a Build without baking, custom geometry plan M2).
- **Workaround.** Build with Bake the lighting ticked: each made piece then gets a lightmap and a sun shadow map of
  its own, which the relight fills.
- **Cause.** `frac_walls.even_light` takes one texel of the lightmap of the lit piece nearest the box's centre,
  skipping none of the pieces the project deletes (the Build hides them, so they are still in the map), and
  `piece_shadow` gives the made piece that piece's sun shadow map; a piece with none (anything inside the UFO) leaves
  the sun listed irrelevant, so the sun does not light the made piece at all.
- **Finding.** [F-267](research/findings-register.md).

### KB-42: A wall drawn in the look RH Wall Store Interior A stops the Build

- **What happens.** A made wall given the look **RH Wall Store Interior A** (the roadhouse store's inside wall,
  `RHWallStoreInteriorA_FRACTURED`) draws in the editor and compiles with no warning, and then the Build fails in
  its copy step: "saves no FragmentBoundsMinZ[0]". Nothing is built. Other looks may do the same: only this one was
  met.
- **Since.** 0.7.0 (looks from any piece, custom geometry plan M4c).
- **Workaround.** Choose another look for the wall. Of the same map, RH Wall East, RH Wall West and RH Wal Interior A
  build.
- **Cause.** `frac_walls.component_data` writes the made wall's fragment bounds over the donor component's own
  `FragmentBoundsMinZ`, `FragmentBoundsMaxZ` and `NumResourceIndices` in place, and raises when the donor saves none
  of one; this donor's component leaves `FragmentBoundsMinZ` at its default. The look catalogue offers the look all
  the same, and the compiler does not check it.
- **Finding.** [F-269](research/findings-register.md).

### KB-43: A copy of a piece that "collides with nothing" can still close its tiles to movement

- **What happens.** Copies of LAbductor_FarmOutskirts's `CornField` scenery, placed with no flags, build with the
  compiler's note that the piece "collides with nothing" and that flags on it take no effect. In the game no soldier
  can be ordered onto a tile a copy stands on, and one put there by a cheat can be ordered nowhere: the tiles take no
  path. With Blocks walking, Gives cover, Blocks sight and Mouse picks it all set off on the copies, the same tiles
  are walked, with no cover.
- **Since.** Not known (first met on 0.8.1).
- **Workaround.** Set the four flags off on such copies, although the Flags section and the compiler say they change
  nothing.
- **Cause.** Not found. The export reads the piece as not colliding (`pieceFlags.collides` false, with a body setup),
  so the compiler's `flags-no-collision` note and the page's Flags section take it for a piece no trace meets; what
  the copy does to its tiles without the flags written was not read.
- **Finding.** [F-270](research/findings-register.md).

### KB-44: A time of day whose light keeps the brightness 1 stops the Build

- **What happens.** On a map whose sun or moon saves no brightness of its own (it has the engine's 1), a time of day
  set in Map settings that turns or recolours the light and leaves its brightness at 1 fails the Build in its copy
  step: "its Brightness reads back None, not 1.0". Met on LSmallScout_River at 7.3 and 8.7 hours.
- **Since.** 0.8.0 (the time of day).
- **Workaround.** Set the light's brightness by hand to anything but exactly 1 (1.05, say), in the Sun, moon and sky
  section.
- **Cause.** `native_lights.apply_sun` writes a value only where it differs from the map's, and reads an unsaved
  `Brightness` as the default 1, so it writes nothing; `verify_sun` then reads the member back as None and compares
  it with the record's 1.0 without the default.
- **Finding.** [F-271](research/findings-register.md).

### KB-45: On a cleared map a cover block gives cover and takes no soldier, but soldiers walk through it

- **What happens.** High and low cover blocks laid over scenery that stops no one (the trainyard's tanker, hopper and
  flat car on a cleared LSmallScout_River; a snowy pine on a cleared EWI_ChryssalidHive) give the tiles beside them
  the right cover, and no soldier can be ordered onto a tile under one (`PathActionEmpty: True`). A soldier ordered
  to the far side still walks straight across the block's tiles, through the piece it stands under. It is the same
  whether the block lies a few units inside the tile lines or exactly on them. A boxcar copied from URB_Trainyard,
  its sides fracturing walls, is crossed the same way.
- **Since.** Not known (first met on 0.8.1; the blockers of EXP-58 stopped units on a map that was not cleared).
- **Workaround.** None found. Where a piece must stop movement, use one whose own collision does: the locomotive
  (`Engine_LOD`) did, and so do the game's props.
- **Cause.** Not found. The tiles under the block refuse a destination, so its collision is there; what the Build
  writes for those tiles' passing on a cleared map (one rebuild volume over the grid) was not read.
- **Finding.** [F-272](research/findings-register.md).
