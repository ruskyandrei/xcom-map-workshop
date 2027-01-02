# Missions, landings, spawns and background sound

Read this when you choose the missions a map serves, place landing zones and the Skyranger, dress fog pods and
bodies, place EXALT objectives, turn a landed UFO into a crash site, or choose the map's background sound. These are
the parts of a map that only work when the game's scripts and Long War's spawn rules find what they expect, so most
of them are checked in the compile report first and confirmed in the game.

## Base script cues

For a retained layout, inspect the base level before moving a scripted prop. Leave its triggers in place
when clearing other parts. Keep the original package's hash with your source data.

```
mapmaker cues <key> --json
mapmaker api move_cue
```

The list in `data.cues` gives each live TriggerVolume, XComSquadVisiblePoint and PointInSpace, its
original pose, world brush bounds when present and the Kismet nodes that refer directly to it.
An attachment or a turned brush can prevent translation. Read `blocked` for each row you plan to move.
Use the complete original row for `cue` in the generator. The destination is absolute, in game units.

```python api
d.move_cue(cue, x, y, z)
```

Use the same displacement for the visible prop, its paired destructibles, sounds, lights, emitters
and any linked cues. Establish the actual connection from the map and its script before moving a
nearby actor. A trigger number alone cannot establish the relationship. Preserve the turn, the
shape and the existing actions. The editor carries cue moves on save. Edit them in the generator.

After generation, inspect `data.destinations` in the first command. Check the translated box
against real floor heights and nearby triggers. After building, run the second command.

```
mapmaker cues <key> --json
mapmaker cues <key> --built --json
```

Read `data.verified` for every requested move. Check the count and the retained source, actor numbers,
rotations, bounds and direct references. A cleared mission, streamed actor or new objective needs
different handling. Verify the mission's patch and entrance records separately. In battle, check
the old location, approach the new one from each side, leave and return, test damage before and after
discovery, reload and verify that control returns after the cue.

## The mission list

- **New map** starts with Abduction (`{record: 0}`). Keep at least one mission. Add or switch to
  any of the kinds below. Check EXALT placement for Data recovery and Covert extraction.
  See [a generator example](base-map.md#resize-and-change-missions).
- For **Crash** or **LandedUFO**, place a UFO prefab or mark a building as a UFO inside the grid,
  choose the matching ship and check its [crash damage](#crashed-ufos) yourself. LWR has no stock
  landed Overseer encounter. For **Special/Bomb** use LWR and check the bomb and power node positions.
  New map supplies the required ship words and the bomb marker. Check the records with
  `mapmaker settings show <key> --json` and install as Additional. On an ordinary game source keep
  Variant for these missions. Scripted story missions still need their original maps.
- **Reserve the UFO flag for the ship.** Set `kind` to `ufo` only on the actual ship's building
  volumes. Keep other buildings set to `building`, even when copied from a UFO map.
  Long War can replace a valid commander point inside the ship with one in a later flagged
  building. Check the [built volumes](checklist.md) on each variant. Older builds could copy
  the template's flag even when the project was correct. If the map has a commander pod
  marker, keep it on a reachable interior tile in case the random search fails.
- **Keep the roof on the UFO's last floor.** LWR 3.00.02 uses the first active UFO building
  and the bottom of its last floor to find the roof for the turn-one fog reveal.
  Find the ship with `mapmaker inspect <key> --kind building`. Compare its floor boxes
  from `mapmaker inspect <key> --target <target>` with the donor's in
  `mapmaker scene buildings <map> --boxes`. An empty storey above the hull
  can put the reveal entirely in midair. Check which pieces use that storey before
  removing it. Rebuild and check the cutaway and [turn-one view](in-the-game.md#what-only-the-game-can-tell).

- **`missions` lists what the variant serves:** `{record: i}` for the base map's own record `i`, or `{kind: ...}`
  for a kind the editor adds: `Abduction`, `TerrorSite`, `Special/Bomb`, `CaptureAndHold`, `CovertOpsExtraction`,
  `Crash` and `LandedUFO` (the two UFO kinds with a `ship`, such as `eShip_UFOSmallScout`). Left out, the variant
  serves every record of the base map.
- **Paired Council missions** are optional on specific stock variants. Run
  `mapmaker features <key> council --json` after preparing the layout. Each entry gives the
  original map, script level, selection and kind. Only add kinds listed for this layout.
  For example, on Research Outpost Redux add
  `{"op":"missions","add":[{"kind":"Special/Rescue"},{"kind":"Special/Assault"}]}`
  to a change list for Marazuki and Asset Recovery. Keep Variant, leave the layout in place
  and choose Replace for the pack. Check `selected` with the same command and inspect the
  original mission names with `mapmaker settings show <key> --json`. Check the starts,
  VIP, evacuation and any changed floors before asking the user to play. Moving a rescue
  squad's start leaves its scripted exit in place. Check the route to it. Council Asset
  Recovery and EXALT Data recovery are distinct missions.
- **An abduction needs fog pods and fogged people** (below). A terror site's civilians are placed by the game at free
  spots; keep them out of places with no-spawn volumes.
- **Plan for plain Enemy Within as well as Long War Rebalance** where the map is meant for both, and say which parts
  are Long War's alone (extra landing zones, map info).
- Long War is told the map's alien density and whether Hold the Line may happen in Map settings (Long War Rebalance
  section).

## Alien Base Assault

Start with `mapmaker new AlienBase01 "Base study" --key study --keep-layout` or use
`AlienBase02`. Keep the original Alien base record and Variant identity. For a third
choice in LWR use Additional with a distinct name. Check the record in
`mapmaker settings show study --json`. A direct play skips campaign selection.

- Preserve the rope landing and camera clearance. The entrance branches on the package
  name. Check that the build streams its own renamed entrance and that control passes
  to the squad. Leave room behind the six starts for extra soldiers.
- Keep the Hyperwave collectible with its separate model, sight point, sound and flare.
  Check the old and new sites of each moved room for dialogue, hologram triggers and
  patch geometry. Clearing all triggers also silences the closing line.
- In LWR 3.00.02 allow for two command groups. Base 01 has one explicit commander
  marker and Base 02 has none. Keep two usable positions near the beacon and check
  them in a battle with command groups present. Ordinary Play omits the campaign
  commander. Confirm the objective clears after the last enemy dies.
- If `mapmaker compile study` loses pod or Meld points under large decorative scenery,
  compare with that piece omitted in a separate copy. The warning uses the whole
  bounding box, even on a model without collision. Check actual landing and pod
  positions before moving markers.

## EXALT missions

- **Data recovery (`CaptureAndHold`) and covert extraction (`CovertOpsExtraction`) on any map** stream a donor level
  with its objectives, operative, reinforcement points and landing.
- **The Build refuses an EXALT mission below its minimum** (`mission-exalt-needs`, the one refusal among warnings):
  its landing ticked on a zone (the zone's mission tick, on a zone of kind normal or inside); a data recovery's two
  hold areas and the operative's start placed; at least three radar arrays for a covert extraction; a point in every
  wave set.
- **Place the parts** with the [feature operations](features.md) or in the EXALT view. Use
  `mapmaker features <key> exalt --json` to find objectives and wave sets. For a mission kept from
  the original map, check its record number under the level's `baseMissions`. An empty list means
  no base mission uses that level, even when its donor objects are available. Prepare the map again
  after an editor upgrade and rebuild older variants before exporting a pack. Unplaced donor parts leave
  the variant's copy (`mission-exalt-unplaced`). Hold areas go by whole tiles.
- **Check both landing sites after adding EXALT.** Run `mapmaker compile <key> --json`.
  The `mission-donor-landing` note in the run's `compile-report.json` lists the tags
  that the added mission removes. On Friends in Low Places, expect
  `deleteme_MapWorkshopLanding` for the original EVAC frame. Rebuild and
  re-export older packs to pick up the fix. In battle, check for the blue
  perimeter under Zhang's waypoint and for just the mission's own landing in
  EXALT. The waypoint and the rescue trigger can work even when the perimeter
  is missing. On maps that keep a grounded Skyranger, check the ship and its
  effects in the original mission too.
- **Check the floor and the route separately.** The EXALT view highlights the estimated standing
  tiles of a hold area, including flat copies, slabs and invisible floors. Decorations without
  collision give no support. Use `mapmaker compile <key> --json` and resolve `mission-capture`.
  A unit can touch a side from 14 units beyond it. Its floor must be below the top and less than
  128 units under the bottom. After building, inspect the intended tile with
  `mapmaker tactical tile <key> 40 10 8 --explain --json` using its actual coordinates, then
  [trace a route](cover-audit.md) to that stop.
- **What EXALT removes:** the map's terror dressing and fog pods are tagged for removal by every EXALT level's
  script. The project's EXALT cleanup (game rules, or Keep dressing, and per-actor choices) decides what stays.
- **Inspect the impact sites in both missions.** EXALT's rules take the abduction's pods and vapour, but loose floor
  marks stay: glowing ember rubble (`Fire_Rubble_Big`) left bright red embers on empty pavement. Where two missions
  share a floor, use a blast mark and non-glowing concrete chips.
- **Check upper floors again after changing levels.** In Data Recovery, showing a
  deck can bring back the green jets and webs after the pod and body disappear.
  If this happens, keep the pod, body, light and scorch mark on the shared map
  and omit the separate vapour and webbing on that floor. Check the view from
  below in Abduction as well. An effect excluded from the cutaway can hang in midair.
- **Put the data recovery's escape route on the direct approach.** A hacker below a bridge repeatedly chose a climb
  of three levels at one wall although the whole map was connected. Put the stair or ladder out of a hold area on the
  direct approach, and the drop in line with its foot; the game check confirms it (see [in the game](in-the-game.md)).

For a rotating EXALT array, check the deck above as well as the nearby stops.
A visible, reachable base can leave the antenna sticking through a higher walkway
and interrupt diagonal movement on it. Prefer open sky with space to turn.
Check the same position from both storeys in Data Recovery and walk through
the nearest entrance with the array present. Look up from below as well.
The radar can remain visible when the deck cuts away. Keep it clear of the
view over a busy route on the level below and check that route separately.

## Fog pods, bodies and Meld

- **A fog pod site** is the pod on a tile's middle, sunk 6 to 20, something broken under it, flat rubble round it,
  four vapour emitters at its sides and one on top, and a green light over it. A fogged person is a body and its
  webbing emitter. Put sites where a story fits: through a roof, on a car, in a lobby, in a yard; bodies near them
  and indoors.
- **A fog pod stands square:** on a tile's middle, upright, its rotation 0, 0, 0 (a quarter turn at most). Pods
  turned 3 to 30 degrees and tipped up to 7 gave no cover on some sides. Most of the game's own stand so. Get the
  crashed look from the sink, the crater and the rubble, not from the pod's pose; vapour offsets assume no turn.
- **Each site is a group of its own:** the pod with its vapour, light, rubble and people. One group for every site
  on a map was turned 34 degrees round one pod when a single pod was meant (see
  [cover audit](cover-audit.md#groups)).
- **Match an impact to its roof.** Look at the slab look's fragment pattern before cutting a hole. Where fragments are
  rectangular, keep the surface whole and put the pod, vapour, light, scorch mark and small chips on the roof (no dirt,
  road craters or wood on an asphalt roof), marks with no blocking and `hidesWithFloor`. For a pod through the roof,
  check ragged edges on both faces, a clear path from the sky, plausible debris and no fittings spanning the hole. A
  slab is 8 deep and the pod's foot reaches 4.33 under its pivot: sinking it 2 leaves its lowest point inside the
  slab. Check that the whole assembly hides with the roof in the game.
- **A moved pod stands over floor the compiler knows.** A pod place counts as usable over a base floor tile that
  stays or over a flat added piece; a thick ground block is no floor to it, and the point counts as inside a piece
  unless it is 24 over the block's top (`spawn-pod-places`). Put a moved pod over a flat patch, 27 over the ground.
- **Pods and Meld:** move the map's own records into the new layout, spread through the map, away from the landings,
  on free tiles. Long War replaces them with places of its own where it finds room.
  `mapmaker compile <key>` ignores models and generated shapes with collision None when
  checking obstructions at pod, Meld, mission and soldier points. Check the floor separately.
  A colliding hollow shape can still enclose a point in its bounding box.
- **Moving or deleting a base piece can leave its separate light and decals behind** (a base fog pod's glow light and
  three decals stay where it stood). Move or delete the light yourself in the Lights view; the decals stay.
- **An item that looks inside a counter might be upstairs.** A Meld canister seen over a freezer in a cutaway stood
  on the roof. Read its level before moving anything, and allow for Long War moving it.

## Landing zones

- **Centre a landing on a game tile, 64 units above the ground.** Use `mapmaker api landing_location`
  for the coordinates used by Add and Paste with Tile snap. The six dots mark soldier starts and the
  rectangle shows the evacuation area. A zone's `direction` (`north`, `east`, `south` or
  `west`) is the game's name for a quarter turn of the whole landing about that place, not a compass of the map: the
  six soldiers, the evac zone and the Skyranger behind them turn with it. In the map's axes, as `mapmaker shots top`
  draws them (+x to the right, +y down the page), the squad stands and faces:
  - `north`: on the +y side of the place, facing +y (down the page): the zone for the low-y edge (the top);
  - `east`: on the -x side, facing -x (to the left): the zone for the high-x edge (the right);
  - `south`: on the -y side, facing -y (up the page): the zone for the high-y edge (the bottom);
  - `west`: on the +x side, facing +x (to the right): the zone for the low-x edge (the left).

  So the squad stands with its back to the edge the zone backs onto, looking into the map. A zone whose soldiers or
  frame would stand past the grid is `landing-outside` (a `south` zone at the low-y edge).
- **Put a zone a tile and a half inside the edge it backs onto** (its place about 145 inside: the game's maps have
  theirs 140 to 336 in, most at 144). The squad stands 190 to 480 in front of it.
- **Where the six soldiers stand:** three columns, at the zone's place and 192 to either side; the outer columns 192
  and 384 in front of the place, the middle one 288 and 480 ("in front" is the way the squad faces: +y for `north`,
  -y for `south`).

  <!-- api -->
  ```python
  d = ctx.doc
  ground = d.z(0) + 3                   # the top of the ground laid there
  # On a grid 30 tiles deep, face up the map from game tile (24, 28) near the bottom edge.
  d.set('landingZones', [{'id': 'start-1', 'location': d.landing_location(24, 28, ground),
                          'direction': 'south', 'kind': 'normal', 'ew': True}])
  ```
- **Check a saved zone** with `mapmaker features <key> --json`. Compare `data.zones` with
  `data.grid.tiles`, the game grid corner. Each horizontal coordinate of a centred zone is
  48 units plus a whole number of 96-unit tiles from that corner. If `tiles` is missing,
  subtract one from each coordinate of `data.grid.origin` to get the corner. The `zone` change
  uses the exact `at` coordinates. Moving an existing zone by whole tiles keeps its original offset.
- **Check the six tiles yourself** against every placed piece and every base piece the clear keeps, before saving.
  The compiler's `landing-blocked` counts both now, and says what the game does with a soldier sent onto a piece
  (puts him on top, or leaves him in the air), but a soldier on a car roof is still a bad start. In a car park keep
  three bays free.
- **A base map's own zone** (marked Plain EW) can be given a new place and direction: move it when a new building
  stands where its squad stood.
- **Zones beyond the base map's own landings are Long War's alone** (`landing-lwr-only`). A zone that takes a base
  landing is marked Plain EW, and that landing's grounded Skyranger must not be deleted in the project
  (`landing-zone`). With zones set the Build keeps a required frame even when an older project deletes it.
  Move the zone itself. Rebuild before trying Land here. In Normal the evac area is behind the rear pair.
  Inside moves the squad back three tiles and can leave the front soldier outside.
  Plain Enemy Within lands at the map's own landings. Long War draws from all the project's zones.
- **Finding more zones on a dressed map:** try candidate places tile by tile along an edge and keep those where the
  compile reports no `landing-blocked`.
- **Let all six leave the landing.** For each start, hold the other five tiles and count the covered stops nearby;
  count how many separate paths lead from the squad to the main approach, each tile used once. Repeat with only one
  kind of way down where there are several. `mapmaker check play <key> --intent <file>` checks routes named in an
  intent file. A route from "landing" runs once per zone, and "landing:2" means only zone 2.
  Read coverage.landing.byZone and the zone names on route failures. Use a named zone only when
  the mission actually restricts the landing. Report which starts and approaches you checked.
- **Check the starting routes the game uses before it rebuilds them.** Long War's spawn picker tests walking routes
  on the map's stored links, before the battle remakes them; after eight misses in a row its test switches off. A
  kept car park can keep old routes round cars the project moved or removed: two of six starts once had only four
  connected positions. Compare paths both ways on the stored and rebuilt links for every start
  (`mapmaker check build <key>`), read the floor owners of isolated tiles, and include a candidate above the landing
  level. Replacing a lone asphalt panel with a copy at the same place made the Build recalculate its links. A floor
  moved to another level can keep an old route in one direction in the stored data.

## The Skyranger

The map's one Skyranger is a record of the project, `skyranger: {location, yaw, flight, shown, rope}`, every key optional.

Use `{"op":"intro","kind":"rope"}` for all zones on maps with dropship or fast-rope intros.
An added mission can inherit either intro from its template. A mission level with its own landing keeps it.
The project keeps `skyranger.rope: true` alongside its usual settings.
Rope follows the squad on a project zone with a distinct Long War evac.
For an alternate zone the evac identifies the zone and the scene plays at its soldier starts.
The scene falls back to landing 1 on plain EW, inherited landing lines and missing or ambiguous evac positions.
Check `skyranger.flight` is `rope` in the compile report. Inspect the fallback frame in `skyranger.rope` and
the zones that redirect it in `skyranger.chain`. Read `zone-flight-plain-ew` and `zone-flight-shared` notes.
If `rope-mission-landing` appears, missions sharing the original fast-rope intro keep its scripted landing.
Use `{"op":"intro","kind":"default"}` to restore the saved dropship settings below.

- **Without `location` and `yaw` it stands beside zone 1:** landing 1's grounded Skyranger carried with its zone,
  else the intro's place. Carried means the base map's own layout kept: the ship stands about zone 1's place as the
  base map's ship stands about its landing 1, turned by the turn between the two directions. On the game's maps that
  is behind the zone, past the edge the squad has its back to, and the flight comes in over that side.
- **`flight`** is one of the intro's eight flights (`'01'` to `'08'`). **`shown: true`** keeps it on the map after the
  landing; left out, it leaves when the squad is out.
- **Every Build of a map with a grounded Skyranger** takes the map's grounded ones out and relights; with `shown`,
  landing 1's stays and moves to the place.
- **Under Long War the landing flight goes to the zone the squad lands at:** zone 1's to the Skyranger's place,
  another zone's to its own flight place behind it, with the zone's own `flight`.
- **Read the compile report's `skyranger`** (the place, how it was found, what is taken out, the chain of zones) and
  its notes: `skyranger-flight`, `zone-flight-blocked`, `zone-flight-plain-ew`, `zone-flight-shared`. A kept one warns
  when its box meets pieces or stands over reachable tiles (`skyranger-blocked`, `skyranger-tiles`). Keep its place
  and its flight's path clear: for a zone at tile (i, 3) looking north the ship takes tiles i - 8.3 to i + 2.5 by
  -18.5 to -1. Read the notes again after anything is added on that side of the grid.
- **On plain Enemy Within a kept Skyranger can be silent** at a map's second or third landing. Leave "Stays on the
  map" off unless it matters, or note it.
- **What a generator does about the compile's landing findings** (their texts name the editor's Landing zones view;
  a generator answers them in its own code):
  - `landing-outside` (a warning: some soldier or the frame would stand where there are no tiles): move the zone
    inward to about 145 inside its edge, or turn its `direction` so the squad faces into the map (the list above).
    Never leave it.
  - `skyranger-blocked` (the ship's box meets pieces; a warning when it stays on the map with `shown`, a note while
    hidden) and `zone-flight-blocked` (a note: another zone's flight lands in pieces, seen during the landing only):
    move the zone (the ship and its flight move with it), turn it so the ship stands over open ground, move the
    pieces that stand behind it, or give the ship a place of its own with `d.set('skyranger', {...})`. As a note,
    seen only while the ship lands, it may also be accepted: say so in the report with the pieces it names.

## Variants on a shared layout

From a saved layout with a matching hull, use
`mapmaker variant scout landed --mission landed --ship eShip_UFOSmallScout` and
`mapmaker variant scout crash --mission crash --ship eShip_UFOSmallScout`. Each gets one mission.
The mission choice does not damage a hull. Author the crash changes below on the crash copy only.
For later edits to the original use `mapmaker patch carry-edits crash --base crash@parent --edited scout`
and check the diff for conflicts. Keep the variant's intended mission and review each build independently.

## Crashed UFOs

- **A crashed UFO is the landed one with pieces in their destroyed state.** Compare a game crash map with the landed
  map of the same ship: `CSmallScout_Badlands` against `LSmallScout_River` share the hull kit about the ship's middle
  (a quarter turn apart), with two wing structures, two corner walls and a wing door as their `_Destro` meshes, an
  inner wing structure a side, two of four energy fields, two of four columns and the vent cap gone, hull debris
  thrown round it, scorch planes, flat rubble, fires, steam, sparks, embers and a ring of orange lights.
  - On a landed map make it **overrides on the map's own pieces** (`state: 'destroyed'`, or deleted), its building
    and floor lists untouched, and copy the rest from the crash map at the same places about the ship (turned with
    the hull, whole tiles and levels).
  - **Check the sill of each breach.** A destroyed door can show a flat threshold but keep Floor off from its
    intact state. If there is no ground directly under it, soldiers may have to go around. On a fresh build use
    `mapmaker tactical tile <key> 35 5 1 --explain --json` at the crossing, substituting your tile. If it reports
    `no-floor` and the wreck has a walkable top, turn on Floor for that piece in the crash copy and rebuild.
    Try `mapmaker tactical route <key> --from 35 4 1 --via 35 5 1 --to 35 6 1 --basis predicted --json`
    in both directions across each lane. Require two ordinary steps through the gap. A route around the hull
    or a jump onto the roof can reach the far side while the opening remains unusable.
  - **Test the landed version after damage too.** A door that swaps to the same wreck in battle can keep
    its original Floor setting. If the wreck needs Floor, enable it on the landed door while leaving the
    door intact. Compare the intact build's floor, cover and routes with the original. The closed panel must
    still block passage. In a fresh battle, break just the panel, confirm the wreck appears and walk through
    the opening. The intact build's route check alone cannot tell you what happens after the swap.
    Check what supports each tile before changing flags. Ground directly under a broken panel can already
    support the sill with Floor off. If a soldier can reach the sill but cannot step inside, inspect the
    next row for a navigation table or another prop.
  - Leave the crash map's ground skirts out (`SSGroundSkirtA` to `D`): each is a quarter of an earth mound some 1400
    across, and their boxes covered every pod and Meld place round the ship.
  - Scorch planes and flat rubble take walking and cover off: a scorch plane's box otherwise closed 64 tiles
    (`floor-headroom`).
  - Thrown debris gives cover and can break: place it only on free ground (not in rocks, bushes, the hull or water),
    moved by whole tiles. Fires go on open ground too; leave out one that would stand in water, with its light. A
    smoke emitter inside the hull's box burned in the ship's middle: look from above with the roof off.
  - The mission list becomes `[{kind: 'Crash', ship: 'eShip_UFOSmallScout'}]`.
  - A crash drops the diagonal cover marks whose wall it breaks or takes out.
- **A large scout:** `CLrgScout_DeepWoods`' hull stands at the same turn as `LLrgScout_CreepyForest`'s. Pieces share
  places (four energy fields on the middle, a wing's two mirrored halves): match those by place, turn and mirror,
  inner walls by place alone, and leave the columns. A wing's two halves and nine walls and door frames go to their
  destroyed looks; two energy fields, a vent cap and four door walls go. Mission `{kind: 'Crash', ship:
  'eShip_UFOLargeScout'}`.
- **Burning woods past the grid behind the ship** (put them in from the start): `CSmallScout_Farm` has clusters of
  burning pines outside its grid (`pine_PeripheryFire_A`, some 1400 across and 1350 high, feet 58 under the pivot;
  `_B` three times as wide), two huge fires (`P_Fire_Huge_Cheap`) at twice their size 500 over the trees' feet, glow
  (`P_Glow_Maxed_Biased_Irregular`), a smoke wall behind and embers, with orange lights well past the grid. Swap the
  map's green clusters behind the ship for burning ones (delete, and copy in at the same place 55 higher), add a
  couple, and give the lights a radius that reaches the grid's edge and the ship's back, not the whole clearing
  (brightness 6, radius 2600, about 1000 past the grid).
- **A crash site in a Long War campaign can crash the game at its start.** Under Long War Rebalance 3 the campaign's
  mission-start save races Long War's UFO fog, and a built map with a large start-up rebuild loses that race far more
  often. A battle opened with Play in game never makes that save. Say so when a crash map is meant for a campaign.
- **A crash trench is built whole or not at all.** `skidEdgeStrA` and `skidEdgeL` are the walls of a sunk trench in
  the game's farm crash map, laid end to end round lowered ground; two alone on flat ground show their open ends.
  Without lowered ground, mark a skid with flat skid marks, scorch, rubble and fires.
- **Effects the map's script names** (crows that fly up) give `mission-linked` warnings when deleted; the script then
  does nothing, and perched birds whose trees are gone hang in the air (see [base map](base-map.md)).

## Background sound

- **Check the base map for background sound first.** New maps start silent. Choose a sound for each
  mission variant in Map settings (Background sound) or leave it on None.
  Compare the beds' actual loops with the place's surroundings, time, weather and activity; listen past the first
  seconds, to every wave: light wind includes night insects, rocky gorge includes a stream, the train yard has metal
  squeals. The base map's bed can stay if it fits; make the choice deliberately and say it in the report.
  `mapmaker settings sounds` lists the beds and `mapmaker settings sound <key> <words>` sets one as the window does;
  on a map `mapmaker new` made it is written into the map's base too, so later generations keep it, and on a project
  the user already has it changes the working copy alone.
- **The record:** `backgroundSound: {cue, volume}` (volume 0 to 4); the base's own cue at its own volume is the
  absent record. Leave room for nearby machines, voices and effects, and keep the bed separate from placed sounds.
- **Check the compile report and the build manifest** for the bed actually used (and `leftOut`). A New map
  adds a level-load action only when you select a sound. `mapmaker settings sound <key> --none` removes it.
  A game map with no background sound still cannot take a new bed. Choose another base if the bed matters,
  or place local sounds for specific areas. Placed sounds do not create a level-wide bed.
- **Measure placed sounds from the play camera.** The battle camera stands about 1256 units from the cursor, so a
  machine with an outer radius of 850 is heard only when zoomed in. Widen the reach of a machine that should carry
  across a yard and lower its gain (an outer radius of 2100 at gain 0.58 gave a local level well under the wind's).
  After first contact the combat music takes over from the bed, even back at the landing.
- **Fires and birds sound by their effects:** a fire's crackle comes with its particle system, not a sound you place
  (see [light and weather](light-weather.md#effects-that-make-sound)).
- **What is heard must belong.** A seagull flight past the edge screeching over a snow town, or a base map's voice
  line about something no longer there, comes from the base (see [base map](base-map.md)).
