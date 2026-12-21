# Known bugs

Bugs in the editor or its builds that are known and not fixed yet: what a user sees, how to work round it, and where
the cause is written up. A bug is added here when it is found and left (a game check that fails, a report, a review),
and taken out, with a line in the change ledger, when its fix is merged.

Each entry: an id (`KB-<n>`, never reused), what happens, since when, a workaround if there is one, the cause in a
line, and its finding in the [findings register](research/findings-register.md) where the evidence is.

## Open

### KB-220 · A damaged package can demand excessive memory before the editor rejects it

- **What happens.** Opening a damaged map can use excessive memory or fail before the editor explains
  the bad chunk.
- **Since.** Present in the first public source in November 2026. Allocation order checked on 21
  December.
- **Workaround.** Use a known good source package. Avoid repeatedly preparing a file suspected of being
  damaged.
- **Cause.** The decoder sizes its output from the package table before checking the corresponding chunk
  headers.
- **Finding.** [F-1030](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-219 · Opening pieces with cached material zones repeats requests

- **What happens.** Reapplying a project or prefab with several cached surface choices can ask the
  server for the same materials again, adding work to the load.
- **Since.** Named zone materials in December 2026. Reproduced offline on 21 December.
- **Workaround.** No action is needed to preserve the document. There is no known way to avoid the extra
  requests in the editor.
- **Cause.** The list index becomes the force-refresh argument for every entry after the first.
- **Finding.** [F-1029](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-218 · Repeatedly showing material and saved look cards retains old previews

- **What happens.** Reopening or filtering Assets can keep previous card canvases in memory for as long
  as the cached preview remains. The effect on memory use in a live browser has not been measured.
- **Since.** Material and saved look cards in December 2026. Observed offline on 21 December.
- **Workaround.** Save work and reload the page to release that page’s cached previews.
- **Cause.** Cards subscribe to a cached canvas even after the final drawing event. The listener keeps
  the card canvas alive.
- **Finding.** [F-1028](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-217 · An earlier asset request can replace a newer result

- **What happens.** If two reads overlap, the Assets list or a model used by the editor can show older
  data after the newer data arrived.
- **Since.** Asset views introduced in December 2026. Reproduced with delayed replies on 21 December.
- **Workaround.** Wait for pending requests to finish and refresh the list. Save open work before
  reloading the page for a stale model.
- **Cause.** The model and list callbacks store results even when another request has taken their place.
- **Finding.** [F-1027](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-216 · Preparing a map while its package changes can leave the old map ready

- **What happens.** The map browser can keep offering the previous contents even after a refresh if the
  source changed during preparation.
- **Since.** Present since November 2026. Reproduced offline on 21 December.
- **Workaround.** Once the package is stable, restart the editor server and prepare the map again. Keep
  existing projects.
- **Cause.** Preparation publishes the mismatched generation without a file stamp. Refresh skips entries
  without a stamp.
- **Finding.** [F-1026](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-215 · One damaged project can prevent Project Manager from listing the others

- **What happens.** A project file with malformed output names can stop the whole Project Manager
  listing.
- **Since.** Present in the first public source in November 2026. Reproduced offline on 21 December.
- **Workaround.** Preserve the damaged file outside the projects folder and refresh the list. Restore a
  good copy if available.
- **Cause.** The project reader accepts values that the manager treats as a record and a package name.
- **Finding.** [F-1025](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-214 · A damaged build queue can prevent the editor from showing it

- **What happens.** The queue can fail to open or the editor server can fail during startup instead of
  offering recovery from a damaged queue file.
- **Since.** Build queue support in November 2026. Reproduced offline on 21 December.
- **Workaround.** With the server stopped, preserve the queue file and its backup. Restore a known good
  copy if available and check the rows before resuming.
- **Cause.** Load checks miss fields that the queue view and snapshot cleanup assume are present and
  well formed.
- **Finding.** [F-1024](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-213 · The build queue can stay on Stopping after a write failure

- **What happens.** If the editor cannot save a finished attempt, it can still show the row as building.
  After storage recovers, Stop can leave the queue on Stopping with Resume unavailable.
- **Since.** Build queue support in November 2026. Reproduced offline on 21 December.
- **Workaround.** Restore write access, restart the editor server and check the recovered rows and any
  package already built before resuming.
- **Cause.** The failed save restores the old row after its worker has finished. Stop still waits for
  that worker.
- **Finding.** [F-1023](research/findings-register.md#toolchain),
  [EXP-228](research/experiments/EXP-228-editor-review.md).

### KB-212 · A tile at a made wall can look closed in the cover audit

- **What happens.** The saved build can show no floor or cover at a wall where a
  battle save has a floor and cover. Whether a soldier can stop there is untested.
- **Since.** Seen on 21 December 2026 in both the original and corrected builds of a New map.
- **Workaround.** Check the proposed stop in battle before changing the wall.
- **Cause.** Workshop counts the wall as filling the small occupancy box. The game
  marks only partial occupancy. The reason for the difference is open.
- **Finding.** [F-1021](research/findings-register.md#tiles-cover-and-placement),
  [EXP-226](research/experiments/EXP-226-interior-cover.md).

### KB-210 · Dark bars outside a raised patch on flat starter ground

- **What happens.** A distant overhead camera can show two short, dark rectangular bands
  on the original planes outside a raised patch. The material on the patch stays continuous.
- **Since.** Seen on a 26 × 34 LWR New map on 20 December 2026.
- **Workaround.** Check the exposed starter ground from a distance in battle. No reliable
  workaround has been established.
- **Cause.** Still under investigation. The painted and plain builds contain identical
  light and shadow textures and original plane transforms.
- **Finding.** [F-1018](research/findings-register.md), [EXP-224](research/experiments/EXP-224-painted-surfaces.md).

### KB-209 · Some starter tiles have no stored route to the squad

- **What happens.** `mapmaker check build` can report `start-cut-off` even for a bare New map.
  The spawn check uses the saved routes before the battle rebuilds them. The rebuilt graph
  reaches all the tested tiles.
- **Since.** Recorded on the 26 × 34 blank in F-872 and reproduced on 45 × 54 in Workshop 0.11.1.
- **Workaround.** Check the listed coordinates and keep critical starting positions clear of them.
  Test deployment in battle. There is no verified fix in the editor.
- **Cause.** Some original floors have empty outgoing link lists. Connecting newly built floors
  leaves those untouched records in place.
- **Finding.** [F-1007 and F-872](research/findings-register.md), [EXP-216](research/experiments/EXP-216-starter-ground-colours.md).

### KB-208 · Dark lines across the ground on a New map

- **What happens.** A straight dark line can run along a join between starter planes. It crosses
  the grass and any change of colour. The floor is continuous.
- **Since.** Seen on 20 December 2026 with Workshop 0.11.1 and LWR 3.00.01. The original blank
  mesh already samples the edge of its lighting.
- **Workaround.** There is no verified editor setting for the line. Changing the texture repeat
  leaves the lightmap coordinates alone. The trial with an inset chart has not shipped.
- **Cause.** The stock top's lightmap coordinates sample neighbouring dark texels. Insetting the
  top's chart before lighting removed the line in a test package.
- **Finding.** [F-1008](research/findings-register.md), [EXP-216](research/experiments/EXP-216-starter-ground-colours.md).

### KB-136 · A model that burned before it blew burns again after a load, as the game's own cars do

- **What happens.** A model whose blast burns first (the car's, the large one) burns for a turn, then blows and leaves
  its wreck with no fire. After a save is loaded the wreck is on fire again, with the fire's crackle looping, for the
  rest of the battle; its blast's damage is also run again at the load (nobody was hurt). This is the game's own
  behaviour: its cars are built the same way and go through the same load, so a car that burned and blew relights
  too. It is left as the game has it.
- **Since.** 19 December 2026 (the asset library's stage B1 trial, EXP-198), on the asset library branch only.
- **Workaround.** Turn off **Burns first** or use `mapmaker asset set <id> --burns-first off` before building.
  This avoids the returning fire. The game can still replay blast damage. The asset panel and
  `model-burn-replay` warning flag the risk without changing the chosen preset.
- **Cause.** The game's load replays every action a destructible prop had started, its damaged state's fire as well
  as its destroyed state's blast, and nothing of the game's stops the fire on a prop in its last state. Read from the
  game's script, and seen in EXP-201: the map's own taxi, burnt and blown beside such a model, relit after the same
  load with its loop and its blasts replayed, exactly as the model did.
- **Finding.** [F-727](research/findings-register.md), [F-735](research/findings-register.md),
  [F-737](research/findings-register.md).

### KB-106 · Two hostile Sectoids can start at the same point on Wildfire

- **What happens.** One direct skirmish on a variant of the crashed supply ship put two members
  of a pod on tile (50,42,3) at identical coordinates. The battle reached turn one.
- **Since.** Seen once on 19 December 2026 with Workshop 0.11.1 and LWR 3.00.01.
- **Workaround.** None verified. When checking startup, compare positions as well as unit counts.
- **Cause.** Unknown. The nearby stored tile data matched stock. A link to the editor or to the
  roof changes has not been established.
- **Finding.** [F-427](research/findings-register.md#tiles-cover-and-placement) and
  [EXP-180](research/experiments/EXP-180-wildfire-roof-sight.md#pod-placement-on-the-mirrored-build).

### KB-105 · Rebuilding a wide roof can cost an untouched ladder its way down

- **What happens.** After a change to roof sight and the addition of long cover blocks, Check build
  predicts a climb up but no climb down on ladders away from the changed roof. A drop may still work.
- **Since.** Seen on 19 December 2026 in Workshop 0.11.1. The first affected version is unknown.
- **Workaround.** Check every ladder on the built map. On the tested ship, centring the affected
  ladders on their existing tiles with Snap off put their tops first in the rebuild. Recheck the
  endpoints and the whole ladder list after each build. The rebuilt area can change again.
  Check startup access separately. The test build still lacks some links during the spawn check.
- **Cause.** The game can rebuild tiles beyond the boxes used to select original ladders for
  ordering. Rebuilding the foot before the top can lose the link down.
- **Finding.** [F-426](research/findings-register.md#tiles-cover-and-placement) and
  [EXP-180](research/experiments/EXP-180-wildfire-roof-sight.md). The missing link is a prediction.

### KB-76 · A battle on a large grid can stop before the first turn

- **What happens.** On one 86 × 80 × 21 site both Scout missions closed during startup. The landed
  version reported that virtual memory had run out. The crash-site version reported a fatal error.
  A 128 × 128 × 9 site also ran out of virtual memory with both plain and finely divided ground.
- **Since.** Seen on 13 December 2026 in direct Long War Rebalance battles. Earlier builds are untested.
- **Workaround.** Remove unused height levels. The landed version reached player control at 18, 19
  and 20 levels. Both 128 × 128 trials reached battle at eight levels. Keep space above the highest
  walkable roof. The warning from 21 levels misses the wider example.
- **Cause.** The failure depends on the grid dimensions in this example. The engine limit is unknown.
- **Finding.** [F-394 and F-1014](research/findings-register.md), [EXP-150](research/experiments/EXP-150-quarry-heights.md),
  [EXP-160](research/experiments/EXP-160-startup-grid.md) and [EXP-220](research/experiments/EXP-220-terrain-costs.md).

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

### KB-48: A deck or roof that two floors of a building both list never hides

- **What happens.** A piece that the floor it roofs lists as well as the floor above (a mezzanine's deck over a
  soldier under it, a container's roof, a UFO's hull in a building made from boxes) stays drawn while the cursor is
  on the lower floor. Some of the game's own buildings are saved so, and a pasted or copied building keeps it; a
  building made in the Buildings view lists a piece on every floor its box reaches down into. The Floors buttons
  show it: on floor 1 the piece is still drawn.
- **Since.** Buildings made in the Buildings view, and copies that keep their map's listing.
- **Workaround.** One of: delete the piece and lay a made floor or roof at its height (a made floor is listed on
  the upper floor alone); copy the piece from another place in its map where it hides rightly; keep the map's own
  building instead of making one over its pieces.
- **Cause.** The floor a piece hides with is the game editor's rule or what the map saved, and neither can be set
  for a piece.
- **Finding.** [F-276](research/findings-register.md).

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
  and Build now warns once per suspect mesh.
- **Since.** Copies of any piece of a map (the first versions). Met on 7 December 2026 with URB_ResearchOutpost_EWI's
  chain-link fence panels along a ledge.
- **Workaround.** Lay a Blocker (a cover block that gives no cover) along the piece, as thin as the piece: units can't stand in it or cross it, and it is seen and shot past.
- **Cause.** The original fence has collision switched off on both the actor and its component.
  Its hull can count toward offline occupancy. The exact in-game difference is unresolved.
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
