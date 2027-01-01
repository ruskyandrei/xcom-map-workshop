# Known bugs

Bugs in the editor or its builds that are known and not fixed yet: what a user sees, how to work round it, and where
the cause is written up. A bug is added here when it is found and left (a game check that fails, a report, a review),
and taken out, with a line in the change ledger, when its fix is merged.

Each entry: an id (`KB-<n>`, never reused), what happens, since when, a workaround if there is one, the cause in a
line, and its finding in the [findings register](research/findings-register.md) where the evidence is.

## Open

### KB-235 · A switchable point light can be labelled static

- **What happens.** On Furies, the four `PointLightToggleable` actors have
  the role `static` in the export and the editor's source fields. They have
  shadow maps and no pieces list them in their lightmaps.
- **Since.** Present in the original public light reader. Checked on export 58
  and with the current reader.
- **Workaround.** Check Class, Baked into, Shadow maps and Named by together.
  Keep these scripted lights in place.
- **Cause.** The reader recognises the switchable spot class but gives the
  switchable point class its fallback role.
- **Finding.** [F-1084](research/findings-register.md#rendering).

### KB-234 · A copied prop can leave its effects on or target the original's effects

- **What happens.** A copied console can leave a floating hologram and a
  wrecked power core can keep glowing. On the same map the copy's break
  actions can target the original's lights, emitters or sounds. Grouping
  the copies with Break together does not connect those effects.
- **Since.** Seen on 1 January 2027. Separate effect copies and copies from
  other maps have been available since November 2026. The first affected
  release is unknown.
- **Workaround.** Keep the original linked set where possible. Moving a
  prop with its original emitters and sound preserved their direct links
  in the tested map. Check mission triggers separately. Omit any separate
  effects that must disappear on a new copy.
- **Cause.** The prop and its effects are copied separately. The prop's
  actions retain their original targets locally or lose them when staged
  from another map. The compiler excludes effects from break groups.
- **Finding.** [F-1083](research/findings-register.md#damage-and-glass).

### KB-232 · A hollow backdrop can make every spawn look blocked

- **What happens.** Adding scenery around a map can produce warnings that
  no pod or Meld locations remain, even with collision set to None.
- **Since.** Observed with Workshop 1.0.1 on 29 December 2026.
- **Workaround.** Compare the compile report on a separate copy without
  the backdrop. Check the points on the built floor and in the intended
  mission. Smaller sections outside the points avoid enclosing them.
- **Cause.** The spawn check treats the entire model box as solid
  regardless of the model's collision settings.
- **Finding.** [F-1074](research/findings-register.md#tiles-cover-and-placement).

### KB-231 · Height fog can look clear in battle at zero falloff

- **What happens.** The editor previews haze but the game can show
  clear ground even at high density. A report of the opposite effect,
  a solid colour hiding the terrain, remains unconfirmed.
- **Since.** The Falloff slider has allowed zero since 27 November 2026.
  Observed in a Workshop 0.9.2 build.
- **Workaround.** Use a positive Falloff under Map settings, Fog and
  colour. To remove the haze, turn fog off. Rebuild and start a fresh
  battle to check the result.
- **Cause.** The preview uses a positive minimum. The build writes zero,
  which can put a zero denominator into the game's height fog shader.
- **Finding.** [F-1072](research/findings-register.md#rendering).

### KB-230 · A floor warning can name the wrong copy

- **What happens.** With several pieces at the same pivot, a `two-floors`
  warning from `mapmaker check build` can name a nearby effect or roof
  panel in place of the piece listed on both floors.
- **Since.** Observed on 29 December 2026 in both quick and lit builds.
- **Workaround.** Use the finding's `actor` field in the JSON report. In a
  full build, look up that actor in the manifest's `builtActors` mapping
  before moving a copy or changing its floor.
- **Cause.** The check assigns a project label by position and yaw. Several
  records can match those values.
- **Finding.** [F-1070](research/findings-register.md#toolchain).

### KB-229 · Overwatch can briefly lose sight of the squad on Red Cut Quarry

- **What happens.** Before a reaction shot the overhead view can dive toward
  the north ramp and leave the shooter at the edge of the picture.
- **Since.** Observed in December 2026 on the landed Small Scout map in LWR 3.
- **Workaround.** The view recovers as the shot starts. No confirmed way
  to prevent the dip.
- **Cause.** The aiming camera may use a temporary floor height of zero
  on high ground. The exact overhead transition is still unconfirmed.
- **Finding.** [F-1060](research/findings-register.md#rendering).

### KB-227 · A green figure can linger over a lower deck in Abduction

- **What happens.** A second figure stayed visible in a room after the floor
  under it cut away. Seen once during inspection with fog disabled.
- **Since.** Observed on 23 December 2026 in a lit LWR 3 battle.
- **Workaround.** Rotate the view or return to the upper level. Check the
  package and the live occupants before moving any placed bodies.
- **Cause.** Unconfirmed. The actor list contains no placed body at that
  position. The nearby pod and its own figure hid correctly.
- **Finding.** [F-1057](research/findings-register.md#rendering).

### KB-226 · An elevated EXALT array can remain visible after its deck cuts away

- **What happens.** The radar can look suspended above the service level when
  the camera hides the floor it occupies. Seen with fog disabled for inspection.
- **Since.** Observed on 23 December 2026 in an LWR 3 Data Recovery battle.
- **Workaround.** Change the view angle or return to the objective level. When
  laying out a map, keep tall arrays out of the view over busy lower routes.
- **Cause.** The mission stream supplies the radar separately from the deck.
  The precise visibility rule for the active mesh is still open.
- **Finding.** [F-1056](research/findings-register.md#rendering) and
  [EXP-243](research/experiments/EXP-243-radar-deck-clearance.md).

### KB-225 · Alien vapour can appear above empty tiles in Data Recovery

- **What happens.** After a pod or body disappears, green vapour or webbing can show
  on an upper deck. Its tile is open for movement.
- **Since.** Observed on 23 December 2026 in a lit multi-storey map on LWR 3.
- **Workaround.** On shared upper decks keep the glowing pods, bodies and unlit
  impact marks. Omit the separate jets and web effects there. Inspect both missions
  with the deck shown and cut away.
- **Cause.** Showing a floor can unhide emitters shut down by the EXALT mission.
  Removing their floor listing instead leaves them suspended in Abduction cutaways.
- **Finding.** [F-1055](research/findings-register.md#rendering) and
  [EXP-242](research/experiments/EXP-242-pod-effects-on-upper-floors.md).

### KB-224 · A fetched New map can need its original starter package

- **What happens.** Preparing the starter in a fresh workspace stops because rebuilding
  the starting layout gave a different package. The original project still builds.
- **Since.** Seen on 23 December 2026 with a version 2 starter made on 20 December.
- **Workaround.** Keep the original local source with the project. Restore its matching
  package and source record from the same installation before preparing the workspace.
- **Cause.** The newly generated bytes differ despite matching game inputs. The exact
  source of the difference is open. Keep the digest check in place.
- **Finding.** [F-1054](research/findings-register.md#toolchain).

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

### KB-136 · A model that burned before it blew burns again after a load, as the game's own cars do

- **What happens.** A model whose blast burns first (the car's, the large one) burns for a turn, then blows and leaves
  its wreck with no fire. After a save is loaded the wreck is on fire again, with the fire's crackle looping, for the
  rest of the battle; its blast's damage is also run again at the load (nobody was hurt). This is the game's own
  behaviour: its cars are built the same way and go through the same load, so a car that burned and blew relights
  too. It is left as the game has it.
- **Since.** Seen on 19 December 2026 in EXP-198. The asset library is now on main.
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

- **What happens.** A rebuild that queues a ladder top alone can still lose the descent.
  Rebuilding Wildfire with the current writer now preserves all 19 predicted descents after
  sight and cover edits. In the combined Wildfire battle, the three affected ladders worked in
  both directions. The four drops in the save also occurred on unmodified Wildfire.
- **Since.** Seen on 19 December 2026 in Workshop 0.11.1. The first affected version is unknown.
- **Workaround.** Check every ladder on the built map. On the tested ship, centring the affected
  ladders on their existing tiles with Snap off put their tops first in the rebuild. Recheck the
  endpoints and the whole ladder list after each build. The rebuilt area can change again.
  Check startup access separately. The test build still lacks some links during the spawn check.
- **Cause.** The game can rebuild tiles beyond the boxes used to select original ladders for
  ordering. Rebuilding the foot before the top can lose the link down.
- **Finding.** [F-426](research/findings-register.md#tiles-cover-and-placement),
  [EXP-180](research/experiments/EXP-180-wildfire-roof-sight.md) and the
  [separate controls](research/experiments/EXP-234-release-rechecks.md#ladders). See also
  [F-1041](research/findings-register.md#toolchain) for the ordering correction and
  [EXP-236](research/experiments/EXP-236-release-battles.md#wildfire) for the live and saved routes.

### KB-76 · A battle on a large grid can stop before the first turn

- **What happens.** On one 86 × 80 × 21 site both Scout missions closed during startup. The landed
  version reported that virtual memory had run out. The crash-site version reported a fatal error.
  A 128 × 128 × 9 site also ran out of virtual memory with both plain and finely divided ground.
- **Since.** Seen on 13 December 2026 in direct Long War Rebalance battles. Earlier builds are untested.
- **Workaround.** Remove unused height levels. The landed version reached player control at 18, 19
  and 20 levels. Both 128 × 128 trials reached battle at eight levels. Keep space above the highest
  walkable roof. The editor now warns at 21 levels or 144,480 cells, including unchanged grids.
  These are advisory thresholds. Always test a large map in a Quick Build.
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
  [EXP-88](research/experiments/EXP-88-review-fixes-in-game.md), check 1). The editor warns about
  groups with no parent prop. The [experimental helper](research/experiments/EXP-236-release-battles.md#a-wall-and-invisible-high-cover)
  failed its battle check. The disposable game crashed after the adjacent blast, before a
  post-break save. Its cause is unconfirmed. The editor never adds that helper.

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

### KB-27: A campaign UFO crash site can crash the game during the opening save on LWR 3.00.00 beta 17

- **What happens.** A campaign's Crashed Raider mission under LWR 3.00.00 beta 17 crashes the game a few seconds
  after the map comes up. With a drop-in pack's `RaiderDeepWoodsFixed` (a variant of `CLrgScout_DeepWoods`, builds of
  0.6.0 and 0.7.0) it crashed every time (4 of 4); with no pack, on the game's own `CLrgScout_DeepWoods`, the same
  save started the mission once and crashed the next time. A battle opened directly (Play in game, no campaign) never
  crashes: it makes no mission-start save.
- **Since.** Seen 25 November 2026 on beta 17. A large initial tile rebuild made the timing more likely.
- **Workaround.** Use LWR 3.00.01, which waits for the opening save. On beta 17, take the pack's folder
  out of `CookedPCConsole` for that mission and put it back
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
  from the package. The fog-off copy above applies only to beta 17.
- **LWR 3.00.01** (22 December) waited for the busy save before adding all 76 fog viewers with 14,149 tiles
  queued. The large rebuild, the pack without those volumes and the stock map all reached turn two. The campaign
  used a Scout Trap on the Crashed Raider Deep Woods record. An ordinary Raider with its own crew remains unchecked.
- **Finding.** [F-171](research/findings-register.md) and [EXP-238](research/experiments/EXP-238-deep-woods-checkpoint.md).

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
- **Finding.** [F-247](research/findings-register.md). The [LWR 3.00.01 recheck](research/experiments/EXP-237-exalt-save-recheck.md)
  reached turn three with saving off. Neither reveal delay triggered an AI reset or a save.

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

### KB-48: A deck or roof listed on two floors can stay visible from below

- **What happens.** A mezzanine deck, container roof or UFO hull can obscure a soldier underneath.
  When both floors list it, the editor shows the piece on the lower floor. A copy can inherit
  both listings from its source. In battle the source roof can disappear while a copy with the
  same listings stays visible.
- **Since.** Buildings made in the Buildings view, and copies that keep their map's listing.
- **Workaround.** Use a made floor at the deck height, copy a piece listed only on the upper
  floor or keep the map's own building where it works. For a saved lower inclusion, a fresh lower
  box in the same building can help if the roof reaches no more than 20 units below the
  boundary. Check other pieces on that floor too.
- **Cause.** The floor a piece hides with is the game editor's rule or what the map saved, and neither can be set
  for a piece.
- **Findings.** [F-276 and F-1080](research/findings-register.md),
  [train comparison](research/experiments/EXP-266-train-roof-cutaway.md).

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
