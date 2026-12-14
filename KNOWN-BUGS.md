# Known bugs

Bugs in the editor or its builds that are known and not fixed yet: what a user sees, how to work round it, and where
the cause is written up. A bug is added here when it is found and left (a game check that fails, a report, a review),
and taken out, with a line in the change ledger, when its fix is merged.

Each entry: an id (`KB-<n>`, never reused), what happens, since when, a workaround if there is one, the cause in a
line, and its finding in the [findings register](research/findings-register.md) where the evidence is.

## Open

### KB-87 · No lean at the ends of the Snow Outpost garage window wall

- **What happens.** A soldier gets full cover but cannot see down the side of the garage by leaning
  around the corner. Both the landed and crash maps lack the step-out at both ends of the window wall.
- **Since.** Present in LWRExtended v3 and v4 and in the subsequent local builds.
- **Workaround.** Check sight from the adjacent lane itself if it is safe to move there.
- **Cause.** The joined walls extend into the forward clearance check for the lean.
- **Finding.** [F-396](research/findings-register.md#f-396--the-snow-outpost-garage-blocks-the-lean-at-both-ends).

### KB-78 · Finishing a partial publish can undo edits made in the editor

- **What happens.** If the first save succeeds and the picture fails, the suggested fetch and
  `put --picture --apply` can revert changes saved before the fetch. A moved crate went back to its
  old coordinates and a mission disappeared. The command reported success.
- **Since.** Map maker project transfer, after 0.9.3.
- **Workaround.** Keep the editor's latest save. Set the picture there. Avoid sending the original
  working copy back. For further changes fetch the project by id into a fresh workspace.
- **Cause.** [Fetch](tools/mapmaking/project_patch.py) marks the original copy as based on the newest
  editor revision without checking what changed since the partial save. Put sends the whole copy.
- **Finding.** [Transfer review](changelog/entries/2026-12-14-mapmaker-review.md), failed picture upload.

### KB-79 · Retrying a prefab preview can replace a newer prefab

- **What happens.** After an import saves the prefab but fails to upload its preview, the suggested
  repeat with `--replace --apply` can undo an intervening save. A replacement previewed before the
  save and applied after it has the same risk.
- **Since.** Map maker prefab import, after 0.9.3.
- **Workaround.** Keep the saved prefab and refresh its preview in the editor. Avoid retrying a
  whole import to repair a preview.
- **Cause.** [Import](tools/mapmaking/project_patch.py) takes the editor revision at apply time.
  The revision seen at preview or saved by the partial import does not constrain the replacement.
- **Finding.** [Transfer review](changelog/entries/2026-12-14-mapmaker-review.md), failed prefab preview.

### KB-80 · Generating again can silently discard a fetched edit

- **What happens.** On a map generated and published from this workspace, fetching the user's
  edits and running the old generator can undo those edits in the working copy. Put then offers
  to send the reversal. The editor's copy remains intact until a write is applied.
- **Since.** Map maker project transfer, after 0.9.3.
- **Workaround.** Patch the fetched copy. Never generate over it. If already regenerated, compare
  with the baseline and fetch into a fresh workspace before continuing.
- **Cause.** [Generate](tools/mapmaking/map_generator.py) starts from the cleared base and tests
  scratch revision numbers against independently assigned editor revisions. Equal numbers can hide
  a change. Different numbers trigger a backup and replacement of the working copy.
- **Finding.** [Transfer review](changelog/entries/2026-12-14-mapmaker-review.md), moved light.

### KB-81 · Build checks can refer to an earlier save or build

- **What happens.** A default check after a settings save can report success for the earlier build
  with no warning. A baked build of the same save can inherit the quick build's check results in
  `runs`. A package with different source and project hashes can also be accepted.
- **Since.** Map maker build and checks, after 0.9.3.
- **Workaround.** After each save compile and rebuild, then repeat the checks. Match the revision,
  attempt and hashes in the manifest to the intended inputs. Keep the quick reports separately.
- **Cause.** [Checks](tools/mapmaking/project_checks.py) look for a newer run instead of reading the
  current save. [Build recording](tools/mapmaking/map_runs.py) reuses the run and its checks, and
  records hashes without matching both against the inputs.
- **Finding.** [Build review](changelog/entries/2026-12-14-mapmaker-review.md), three checks of build identity.

### KB-82 · Following the skill's fetch instruction can select a different project

- **What happens.** Fetching by workspace key can fail or fetch another project whose editor name
  happens to equal the key. The fetched copy may then have a suffixed key.
- **Since.** Map-making skill, after 0.9.3.
- **Workaround.** Fetch by the project's id from `maps/<key>/map.json` or the exact, unique editor
  name. Check the returned id and key before editing.
- **Cause.** The [skill](tools/mapmaking/skill/SKILL.md) and some recovery hints give a key where
  [fetch](tools/mapmaking/project_patch.py) accepts only an editor name or id.
- **Finding.** [Transfer review](changelog/entries/2026-12-14-mapmaker-review.md), name and key collision.

### KB-83 · Settings can report failure after saving a fetched project

- **What happens.** Changing the background sound of a project fetched into a new workspace can
  return exit code 4 after saving the change locally. Time of day uses the same final step.
- **Since.** Map maker settings, after 0.9.3.
- **Workaround.** Inspect `settings show` and the diff against the baseline before retrying or
  sending anything. Keep the fetched project and its id.
- **Cause.** [Settings](tools/mapmaking/map_settings.py) saves first and then tries to update the
  cleared base. Only maps created by `new` have that file.
- **Finding.** [Transfer review](changelog/entries/2026-12-14-mapmaker-review.md), saved sound change.

### KB-84 · A lost publish response can leave a saved project that fetch refuses

- **What happens.** Publish can report that nothing was saved even though the editor holds the
  new project. Fetch into the same workspace then refuses the untracked copy.
- **Since.** Map maker project transfer, after 0.9.3.
- **Workaround.** Check the editor by project id and fetch into a fresh workspace. Compare with
  the original before completing the transfer.
- **Cause.** [Publish](tools/mapmaking/project_patch.py) clears its pending record when the retry's
  result is unknown, even if that retry reached the editor.
- **Finding.** [Transfer review](changelog/entries/2026-12-14-mapmaker-review.md), two lost responses.

### KB-85 · A preferred source can remain unused after preparing its map

- **What happens.** A piece resolved before the preferred map was prepared keeps coming from
  another map afterwards. The command can then say the preferred map has no such piece.
- **Since.** Map maker preferred placements, after 0.9.3.
- **Workaround.** Prepare the preferred map before first resolving the piece, or use its exact
  map and actor in the generator.
- **Cause.** [Source reuse](tools/mapmaking/piece_sources.py) checks the fallback package's hash
  without checking whether the preferred placement has become available.
- **Finding.** [Generator review](changelog/entries/2026-12-14-mapmaker-review.md), cached and fresh resolution.

### KB-86 · The generator can call different groups the same layout

- **What happens.** Changing which pieces break together can still produce `sameAsLast`.
- **Since.** Map maker generation, after 0.9.3.
- **Workaround.** Diff the saved runs and check group membership and break settings explicitly.
- **Cause.** The [layout digest](tools/mapmaking/map_generator.py) includes group sizes alone.
- **Finding.** [Generator review](changelog/entries/2026-12-14-mapmaker-review.md), equal-sized groups.

### KB-76 · A battle on a tall grid can stop before the first turn

- **What happens.** On one 86 × 80 × 21 site both Scout missions closed during startup. The landed
  version reported that virtual memory had run out. The crash-site version reported a fatal error.
- **Since.** Seen on 13 December 2026 in direct Long War Rebalance battles. Earlier builds are untested.
- **Workaround.** Remove unused height levels. At 18 levels the landed version reached player control
  with the same terrain and movement graph. Keep space above the highest walkable roof.
- **Cause.** The failure depends on the grid dimensions in this example. The engine limit is unknown.
- **Finding.** [F-394](research/findings-register.md), [EXP-150](research/experiments/EXP-150-quarry-heights.md).

### KB-75 · A made plate can have no initial floor under a landing

- **What happens.** A top-only plate can look continuous and pass the landing check while the built
  map lacks the floor used by the initial route searches. Patches near other pieces can still work.
- **Since.** Seen on 13 December 2026 on a cleared map with a resized grid. Earlier builds are untested.
- **Workaround.** Move the surface and connecting slopes half a unit off the exact 64-unit height boundary.
  Check the saved movement links at the landing.
- **Cause.** At a level boundary the drawn box of a flat face selects an empty height interval for the
  initial tile pass, even when the plate has a solid below it.
- **Finding.** [F-393](research/findings-register.md), [EXP-150](research/experiments/EXP-150-quarry-heights.md).

### KB-74 · Moving a floor to another level can leave an old route in the initial spawn check

- **What happens.** Before the battle rebuilds movement, a route to a raised floor can be missing in
  one direction. Seen in the stored movement data. No failed spawn has been traced to it.
- **Since.** Seen on 13 December 2026 on two cleared maps with the initial movement links added after
  0.9.3. Earlier builds have not been checked for this case.
- **Workaround.** None verified. Check the startup log for rejected routes if a spawn is affected.
- **Cause.** An unchanged floor keeps its existing links even when a neighbour's floor changes level.
  The new floor gets a link back to it, but the old step still points to the former level.
- **Finding.** [F-392](research/findings-register.md), seen in
  [EXP-148](research/experiments/EXP-148-river-scout-cover.md#build-check).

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
  picked). A cleared map is free of it: its build streams none of the map's patch levels. Since the Patches view edits
  them (the patch levels plan, Parts D and E; Shift+P, while the header's mission streams the level), the other way
  round works too: move that rework area off the mark, shrink it past the mark or delete it in the Patches view (its
  panel says which of the level's parts it holds and which of its script's changes choose by it), or switch its level
  off with its tick; the mark's warning goes with the area, and the mark keeps the cover the Build wrote (EXP-136, G5).
  Mind what else the area reworks: a hidden cover block it alone held no longer counts (the view and the Build warn).
- **Cause.** The Build's reading of the battle's rebuild (`native_copy.rebuild_order`) takes the base level's volumes
  only, not the streamed levels' (the export has had their places since export 41, which the warning and the view's
  areas read); with them added, the rule matches every tile EXP-95's save shows reworked bar one, a meld container's.
- **Finding.** [F-162](research/findings-register.md) (EXP-95's save read tile by tile); the way round,
  [F-371](research/findings-register.md) (EXP-136: an area moved off a mark, or sized down past it, leaves the mark its
  cover).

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

### KB-46: Copies of some pieces each carry a whole lightmap sheet, and the built map grows by megabytes a copy

- **What happens.** A baked Build of a map with many copies of one piece can come out hundreds of megabytes large,
  with the Build's warning that the map holds that much of lightmaps. Met with a pine of LSmallScout_River: 168
  copies made 500 MB of a 583 MB map. The game loads all of it with the map and keeps it for the battle.
- **Since.** The smaller built maps plan (22 November 2026: a copy's lightmap the size of what it reads); before it
  every copy carried whole sheets.
- **Workaround.** Copy another instance of the same piece (another tree of the same kind in the map), and read the
  Build's "lightmaps inside the map" line again: most instances copy at a few kilobytes.
- **Cause.** A copy's lighting texture is one box over every rectangle its detail levels read of the source's
  lightmap sheet; where the map's bake put those rectangles in far corners of one sheet, the box is the whole sheet.
- **Finding.** [F-273](research/findings-register.md).

### KB-47: A Build fails at its last step if a file of the map's last build is open

- **What happens.** A Build runs to its end and then stops with "Access is denied" and no new package, when
  something holds the folder of the same map's last build at that moment. Met twice in a row on one map, the folder
  held for some minutes by something that was not found (no file in it was open). The last build stays as it was;
  the time of the Build is lost.
- **Since.** The builds' journals (the last package moved aside before the new one is put in place).
- **Workaround.** Build once more a few minutes later. If it keeps happening, close what may have the last
  build's folder open (a file manager's copy, a zip, a sync of the Documents folder).
- **Cause.** The move of the last package's folder aside is not guarded and not tried again; Windows refuses it
  while anything holds the folder or a file inside.
- **Finding.** [F-275](research/findings-register.md).

### KB-48: A deck or roof that two floors of a building both list never hides

- **What happens.** A piece that the floor it roofs lists as well as the floor above (a mezzanine's deck over a
  soldier under it, a container's roof, a UFO's hull in a building made from boxes) stays drawn while the cursor is
  on the lower floor. Some of the game's own buildings are saved so, and a pasted or copied building keeps it; a
  building made in the Buildings view lists a piece on every floor its box reaches down into. The Floors buttons
  show it: on floor 1 the piece is still drawn.
- **Since.** Buildings made in the Buildings view, and copies that keep their map's listing.
- **Workaround.** One of: delete the piece and lay a made floor or roof at its height (a made floor is listed on
  the upper floor alone); copy the piece from another place in its map where it hides rightly; keep the map's own
  building instead of making one over its pieces (on a cleared map, see KB-49).
- **Cause.** The floor a piece hides with is the game editor's rule or what the map saved, and neither can be set
  for a piece.
- **Finding.** [F-276](research/findings-register.md).

### KB-49: A cleared map loses a building of the map that the project keeps as it is

- **What happens.** On a map whose pieces are cleared, a building of the map with no record in the project, or one
  whose boxes are unchanged, is not in the built map: its pieces stand, and nothing of it hides or cuts away.
- **Since.** Clear map.
- **Workaround.** Change one of the building's boxes by a unit or more in the Buildings view (a floor's top a
  little higher): the Build then keeps it and its floors' lists.
- **Cause.** The Build's clear takes out every building volume the project does not edit in place, and a building
  left as the map has it is no edit.
- **Finding.** [F-277](research/findings-register.md).

### KB-50: A made outside wall that is cut away leaves a grey strip along the floor's edge

- **What happens.** In a made building, on an upper storey, a made outside wall that the game cuts away to show the
  cursor leaves a grey strip about half a tile wide on the floor along where it stood, crossed by thin dark
  streaks that shimmer as the camera moves. Walls with floor on both sides show nothing.
- **Since.** Seen on 30 November 2026 on builds with the floor volumes of F-281; whether builds before it had it is
  not known.
- **Workaround.** None known.
- **Cause.** Not known. It goes when the made walls are hidden and stays with every prop hidden; the wall's foot
  stands 8 under the floor's surface, half of it past the floor's edge.
- **Finding.** [F-281](research/findings-register.md).

### KB-51: The editor draws the ice cream shop's floor tiles black

- **What happens.** A piece or a made wall in one of the ice cream shop's inside wall looks draws its floor-tile
  face material flat black in the editor and in the look picker's pictures. The built map draws it as the game does.
- **Since.** Seen on 30 November 2026; the looks have drawn so since they were listed.
- **Workaround.** None in the editor; the Build is not affected.
- **Cause.** Not known: the texture the export wrote is grey; the editor's drawing of that blend material is the
  likely place.
- **Finding.** [F-283](research/findings-register.md).

### KB-52: The compile notes say pieces in a building you added stand in no building floor

- **What happens.** A project with a building of its own (drawn in the editor, or pasted with a prefab) and copied
  pieces inside it gets a compile note for each of those pieces whose original hides with a floor in its own map:
  "is in a building floor's cutaway; its copy stands in no building floor, so no cutaway hides it". The built map
  is right: the pieces are on the building's floors and hide with them.
- **Since.** Seen on 1 December 2026; so since buildings could be added.
- **Workaround.** None needed for the build. To know which floor lists a piece, read the built map
  (`python -B tools/bake/buildings.py <built map.upk>`).
- **Cause.** The compiler's note looks the copy up in the map's own buildings only; the Build lists it by the
  boxes of every building, the added ones too.
- **Finding.** [F-290](research/findings-register.md).

### KB-55: A bush copied under another copy is warned of as a floor without standing room

- **What happens.** The compile report warns that a copied bush, fern or rubble pile "has" another copy "less than
  150 units over" its tiles, so they "won't be walked on". This happens when a copy hangs over it within 150, for
  example a bush on a crest whose box reaches over a bush at the foot. The game's bushes and rubble give no floor and
  block no one, so nothing in the game changes.
- **Since.** The floor-headroom warning (F-71, November 2026).
- **Workaround.** Read it as a note for such pieces, or keep the higher piece's box off the lower one's tile middles.
- **Cause.** The compiler, and the page's added floors, take every copy 40 or less high as a floor unless a flag
  edit turns its floor off. They never read the donor's own flags, which give these pieces no floor.
- **Finding.** [F-314](research/findings-register.md).

### KB-56: Break by a made wall's doorway or window can take a piece out of its reach and leave one in it

- **What happens.** Break on a made wall near one of its gaps (a doorway, a window) can knock out a piece of wall on
  the gap's other side or over it, out of the blast's reach, and leave standing a piece the blast does reach. The
  Build makes the wall as the editor draws it, so the battle starts with the same pieces gone.
- **Since.** Made walls built broken (custom geometry editing plan, B5, November 2026).
- **Workaround.** Look at the drawing after each Break and set off another blast where a piece stayed, or undo and
  blast a little further from the gap.
- **Cause.** A piece goes when its saved centre lies within the blast's reach (`made_blasts.hidden`), and the pieces
  a gap cuts one cell into all keep that cell's seed as their centre, which lies in one of them at most. A wall with
  posts at its joints has each such piece centred on itself (`frac_wall.cells`); the same for every wall would change
  the mesh of every made wall with a gap, so it waits for a change that rebuilds them anyway.
- **Finding.** None: read from the code (a review of the holding floors branch, its finding 5, asked whether gaps on
  main do as its strips did).

### KB-59: A hold area on a floor the project adds shows no floor tiles in the EXALT view

- **What happens.** Pick a data recovery's hold area that stands on floor the project adds (a made floor, a copy of a
  floor piece, an invisible floor on a cleared map): its panel and its face handles' drag count only the map's own
  floor tiles, and the view highlights none of the added ones. The panel can say no unit can stand in it while the
  Build counts the added floor and plays it.
- **Since.** The hold area's floor tiles in the EXALT view (EXALT missions plan, 5 December 2026).
- **Workaround.** Trust the compile's checks over the panel's count: the compiler counts the added floors, and warns
  (mission-capture) only where a hold area has no floor tile left.
- **Cause.** `holdTilesOf` (exalt_wiring.js) reads the export's `tactical.floorTiles` alone, while the compiler
  (`mission_edits` capture check) adds the project's floors (`floor_edits.added_floors`, `floor_now`).
- **Finding.** None: read from the code (the EXALT branch's Codex review, its finding 14).

### KB-60: On plain EW, a kept Skyranger can be silent in a battle at a map's second or third landing

- **What happens.** On a map with several landings of its own (the Farm, the Barrens), with the Skyranger kept on the
  map ("Stays on the map"), a plain Enemy Within battle at landing 2 or 3 shows landing 1's Skyranger, but its engine
  sound can stay off: that group's end of the intro still switches off the sound of landing 1's Skyranger, as the
  map's script did when each landing had its own.
- **Since.** The Skyranger kept on the map (the Skyranger place plan, stage 1, 6 December 2026).
- **Workaround.** Leave "Stays on the map" unticked (the default), or play under Long War, which plays landing 1's
  group every time.
- **Cause.** native_spawns.share_skyranger puts the kept Skyranger and its dust in each group's object list, but
  leaves the other groups' sound toggles as the map has them.
- **Finding.** F-355 (read in the Skyranger branch's Codex review, its finding 13; not played).

### KB-61: A made shape's roof can stay undrawn in the game

- **What happens.** A made shape (a piece of kind `shell`, which a script writes) set as the roof of a made building,
  listed on the upper floor alone, was not drawn in the battle at all: the rooms under it stood open to the sky from
  every place the cursor was put, while its collision was there (the cursor stopped on its top). The editor drew it,
  and hid and showed it with the floors as meant. Seen on one build, a ship made wholly of made shapes on the blank
  stage; a made roof on another build (a corner block) drew and hid as meant.
- **Since.** Made shapes (December 2026).
- **Workaround.** None known. Look at a made roof in the game before relying on it.
- **Cause.** Not known: whether the roof is built hidden or not drawn, and whether its floor list, the building's
  boxes or the mesh is at fault, has not been read from the built map.
- **Finding.** [F-315](research/findings-register.md).

### KB-62: A copied power core gave no cover beside it

- **What happens.** The game's power core (an XComCollectible filling four tiles) copied into a building gave cover 0
  on two of its sides in the battle.
- **Since.** Not known; seen in December 2026.
- **Workaround.** Put a cover block where the core should give cover.
- **Cause.** Not known: whether the game's own power core gives cover where its maps place it, or the copy lacks a
  flag it needs, has not been read.
- **Finding.** [F-316](research/findings-register.md).

### KB-63: A made ground shape on a backdrop piece is in no building's floor list

- **What happens.** A ground shape made from numbers on a donor that collides with nothing (a backdrop plane, a
  decoration) and standing inside a building is not put on that building's floor lists by the Build, so the game's
  cutaway never hides it with its floor. A made shape (kind `shell`) is listed by its own collision; the older ground
  kind still goes by its donor's.
- **Since.** Ground shapes (November 2026). Read from the code; not played.
- **Workaround.** Make the ground shape on a donor that collides.
- **Cause.** `native_copy.list_made_walls` hands `buildings.rule` the donor, whose collision the rule tests; a ground
  shape's own copy always collides. A made copy set to hide with its floor (`hidesWithFloor`) is also measured by
  its donor's mesh at the copy's pose rather than its own box (`native_copy.list_forced`).
- **Finding.** None: read in the made shapes branch's outside review (its finding 11's neighbours).

### KB-64: A made piece on a sized donor whose mesh is set off from its actor is drawn beside where it is built

- **What happens.** A wall, floor, ground shape or made shape made on a donor actor that is itself sized, and whose
  mesh component is set off from the actor, stands in the editor at the offset times the actor's size, and in the
  built map at the plain offset: the two differ by the offset times the size less one. The compiler's box for it keeps
  the component's own size, which the Build sets to one. Nearly every donor has a mesh that is not set off, and then
  nothing differs.
- **Since.** Made pieces at scale 1 whatever their donor's (November 2026). Read from the code; not played.
- **Workaround.** Make the piece on a donor that is not sized, or whose mesh is not set off from its actor.
- **Cause.** The page's `unscaled()` keeps the actor-scaled component offset and `compiler_tables.world_box` the
  component's `Scale3D`; the Build's `frac_walls.piece_matrix` with `unscale` keeps neither. A prefab's measured
  bounds follow the Build.
- **Finding.** None: read while fixing the made shapes branch's outside review (its finding 13).

### KB-65: In a map building the project leaves alone, the editor hides a made wall, floor or ground shape by its donor's floors

- **What happens.** In the editor's cutaway, a made wall, floor or ground shape standing in one of the map's own
  buildings that the project does not change hides and shows with the floors its donor piece was listed on, not with
  the floors its own box stands in. The Build lists it by its own box, so the game's cutaway can hide it on other
  floors than the editor showed. A made shape (kind `shell`) is drawn by its own box.
- **Since.** Made pieces in the map's buildings (November 2026). Read from the code; not played.
- **Workaround.** Trust the built map. In a building whose boxes the project changes (the Buildings view) the editor
  lists the piece by its own box.
- **Cause.** `floor_listings.js` `mapListings` gives an added copy its donor's saved listings, while
  `native_copy.list_made_walls` applies the rule to the piece's own box.
- **Finding.** None: read while fixing the made shapes branch's outside review (its finding 14).

### KB-66: A copied backdrop piece with Blocks walking on can be walked through

- **What happens.** A piece copied from outside its own map's play area (a boundary fence panel, a far wall) can be
  stood in and walked across in the game though Blocks walking is on in its panel: the editor shows the flag as on
  and the Build warns of nothing.
- **Since.** Copies of any piece of a map (the first versions). Met on 7 December 2026 with URB_ResearchOutpost_EWI's
  chain-link fence panels along a ledge.
- **Workaround.** Lay a Blocker (a cover block that gives no cover) along the piece, as thin as the piece: units can't stand in it or cross it, and it is seen and shot past.
- **Cause.** The piece's mesh has a collision body with nothing in it, so the game's walking test never meets it; the
  Build's own tile model counts it as filling its tiles.
- **Finding.** F-357.

### KB-68: A map imported while All maps is reading the maps lends nothing until they are read again

- **What happens.** A map imported while the Add panel's All maps is reading the maps (its first reading, or Read
  them again) is not listed there when the reading ends: its pieces don't show, and the panel's foot says the maps
  have changed since they were read.
- **Since.** The version after 0.9.0, where imported maps lend their pieces.
- **Workaround.** Click **Read them again** in All maps' foot once the reading has ended.
- **Cause.** An import lists the new map's pieces by a scan of it alone, started only when no scan runs
  (`library.LibraryRunner.merge`); the scan running took the maps it reads when it began.
- **Finding.** None: the import map lending plan's L1, where an import that meets a running scan leaves the index to
  say it is out of date, the plan's fallback.
