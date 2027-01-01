# Placement: support, facing, clearance and belonging

Read this when the generator places props, furniture, vehicles and loose cover: where each one stands on the tile
grid, what holds it up, which way it faces, what room it leaves for soldiers, and whether it belongs in the place at
all. Every placed thing is judged twice, by the game's rules (tiles, cover, walking) and by a player's eye (does it
make sense here). A map that passes every check can still read wrong because a chair faces a wall.

## On the tiles

The game gives cover, floor and movement per tile (96 by 96 units, levels of 64). A piece placed off its tiles loses
cover on some sides and can close tiles it only touches.

- **Everything on whole tiles.** A single piece stands on a tile's middle if it is an odd number of tiles across,
  on a tile line if even. A group lifted from a game map moves by whole tiles from where its map has it. A roof unit
  set half a tile off gave no cover to the tile beside it.
- **A two-tile piece is placed by its long axis' half tile.** Placing a box's middle on tile (i, j) suits a one-tile
  piece; a piece two tiles long needs `.5` on its long axis and a whole number on the other, or it lies half off
  its tiles (two tarped crates and a utility box gave "location outside the tile" beside them).

  <!-- api -->
  ```python
  d = ctx.doc
  d.at_tile('WoodCrateStackB_3x1', 20, 14, z=0, deg=90)   # three tiles long: odd, so whole tiles both ways
  d.at_tile('SandBagePile_192', 30.5, 8, z=0, deg=0)       # two tiles long along x: a half tile on x
  ```

- **Work out a long piece's long side from its measured box, not its name.** `RocksVertPaint96x192` is long along y
  at no turn (box x -23 to 117, y -115 to 112); a generator laid its two-tile block across it. Look at every two-tile
  piece from above with cover blocks shown.
- **Every cover piece stands square on its tiles, judged by its collision.** Turn it a whole number of quarter turns,
  upright, centred on a whole number of tiles: one for a bale, crate, barrel or chair; two for a tractor's width or a
  bench's length; three for a couch; four for a pickup. A piece half a tile off (a pickup centred on a tile's middle)
  gives its end tiles nothing. Scattered debris and casual angles of 5 to 30 degrees cost cover on some sides: get
  the casual look from what lies flat around a piece, not from its pose. The game's rule and the collision offsets
  are in [cover audit](cover-audit.md#the-games-cover-rule).
- **A cover piece lifted at an angle is squared.** Some game rooms stand a desk or shelf a few degrees off (book
  shelves 4 degrees, a cash machine 6). When lifting furniture, turn anything taller than 24 and wider than 70 that
  is more than 2 degrees off a quarter turn onto the grid, about its box's middle. Chairs keep their casual turn.
- **A low thing against a wall keeps its face within 88 of the next tile's middle,** or that tile reads nothing from
  it: 4 units clear of the wall's face, not flush, did it for a bench 48 deep. Two tables end to end are one piece
  of three tiles: judge them together.
- **Check:** `mapmaker check project <key>` lists pieces off their tiles, turned or tipped (by collision), and
  overlapping boxes; `mapmaker patch to-grid <key> <piece>` moves and turns each the least way onto its tiles on a saved
  project (one whose place is taken is reported and left for you). Then confirm on a build with the cover audit.

## What holds it up

- **Align to > Floor (End)** lowers the selection. **Align to > Ceiling** raises it. Both stop at the first
  contact with a visible mesh and keep the tilt and horizontal position even with Snap on. The editor measures
  drawn triangles, so game collision and cover can differ. A fixture can lift off a flat floor or leave a flat
  ceiling. If a surface blocks the move at the start or there is no surface ahead, the pieces stay put.
  - A roof the game keeps whole supports a drop even where the original map marked fragments for removal.
    A cut in the mesh or a hole made with Break stays open. Check the landing height with a dry run
    before placing a prop near a damaged edge. Rubble can catch it above the roof.
  - Take an `added:<id>` or `base:<actor>` target from `mapmaker inspect <key>`. Preview with
    `mapmaker drop <key> <piece> --dry-run --json`. To hang a fixture from the surface above it, use
    `mapmaker drop <key> <piece> --ceiling --dry-run --json`. Read `data.selection`, `data.target` (floor or
    ceiling) and `data.distance` (game units). Linked pieces, locked groups and all named targets travel together.
    Align unrelated props one at a time.
  - Omit only `--dry-run` to save the move in the workspace copy. Check `data.saved` with `--json`,
    inspect the new Z and look at `mapmaker shots sides <key>`. Check any game pose warning before building.
    For a generated layout, carry the height back into the generator or the next generation can undo it.
  - For a workspace prefab, `mapmaker drop --prefab "<name>"` lists its actors. Use
    `mapmaker drop --prefab "<name>" <actor> --dry-run` for the floor or add `--ceiling` to go up.
    Omit `--dry-run` to save. Check `mapmaker shots prefab "<name>"` in the builder.
    The ground grid alone supplies no surface.
- **Rocks and some props stand with their pivot on the ground**, not their box's bottom; placed by the box they
  become pillars. Place a piece as its map rests it (copy its height over its map's floor).
- **What stood on something that is not copied hangs in the air.** A bar kitchen's box held liquor shelves standing
  on the bar's counter; the counter was not in the box, so six shops had shelves hanging 64 units over the floor that
  also closed the kitchen off. Tables on a bar's raised floor, glasses and tills did the same. When lifting a room,
  keep a piece whose foot is more than 30 over the room's floor only if a kept piece lies under it, and report what
  was left out.
- **Check physical attachment.** Look along a wall as well as straight at it. Awnings need headers or supports;
  lanterns hang below their rail; clocks, signs and shelves sit on the wall's face; crockery sits on its basin or
  drainer. A bounding box that takes in a doorway, the air inside a sink or the arc of a cable gives a false pass:
  check contact on the drawn triangles, or in a close side view (`mapmaker shots eye <key>`).
- **A hanging cable sags.** The lantern cable `LampCable_A` is 4,345 units long; its middle sags about 95 under its
  pivot and its ends sit about 46 over it, and its lanterns hang by the hook about 17 over their own pivot. Sample
  the cable's profile and scale the sag and the support heights with it.
- **Pictures on walls:** the frame's back 12.5 from the wall's line, its middle about 118 over the floor. Which way
  each faces at no turn, read from where its own map hangs it: `PictureFrame_A` and `_D` +x, `RestaurantPainting_*`
  +y, `HQExalt_Portrait_*` -y. Skip a wall where something tall stands against it.
- Ceiling fittings belong to the storey above; see [buildings](buildings.md#a-storeys-parts).

## Facing

- **A turn of 0 is not the same direction for every mesh.** Find each piece's front once and place by "faces
  toward": lay a row of the pieces at no turn in a generator, each with a tag, and look at them from above with
  `mapmaker shots top <key>` (+x right, +y down) and, indoors, `mapmaker shots floors <key>` (each storey from above
  and at an angle); or look at the piece where its own map places it, `mapmaker shots map <map> --at <i,j>`, and read
  how what stands round it is turned against it with `mapmaker scene near <map> <actor>`. (`mapmaker shots fronts
  <key>` pictures each building's four fronts square on: a building's faces, not a piece's front.)
  - Most pieces checked face +y at no turn (turn 0 faces +y, 90 faces -x, 180 faces -y, 270 faces +x).
  - The office chair faces -y; the vending machine +x; the `SedanB` saloon -x; the removal van's cab +x.
  - EXALT's long wooden desk (`HQExalt_WoodenDesk_A`, one tile by three, its pivot at a corner) has its front toward
    +x and its chair inside its own tile on the -x side.
- **Long axes.** At no turn the sedans, the wreck and the rusted car lie along x; the SUV and the pickup along y.
- **Seats face their table or the room; sofas face the TV with their backs to walls; shelves and appliances stand
  with their backs to walls; desks have the chair on the sitting side.**
- **A shelf row has a front.** Shelves showing blank backs to a room were found only in close pictures. Find which
  side is the front by looking, then turn the group so the front meets the room; the same group against the
  opposite wall needs the opposite turn.
- **Which side of its outline a group is tight against decides its turn.** A shelf row sits against one edge of its
  outline; laid with the loose edge to the wall it leaves a strip nobody reaches. Measure each group's slack to the
  four edges and turn it so the tight edge meets the wall.
- **Check:** a top-down picture of every seat, sofa, desk, appliance and car (`mapmaker shots top <key>`), and one
  picture a room from over its door (`mapmaker shots floors <key>` with the floor cut at the storey).

## Vehicles

- **Cars stand along their street, in parking bays, off the pavement and clear of lamps.**
- **Vehicles are the base map's theme.** Keep a base car only if it could park at the new place; otherwise saloons
  and an SUV (`SedanBFull`, `SUVFull`) turned by quarter turns from the way their own map has them, moved onto the
  grid as one (body, glass and parts).
- **Lit headlights only on a car that could be running,** with a light in front of it.
- **List every car the clear keeps** and ask of each whether it would be there.

## Clearance

- **Against, not in.** A piece set by its box's middle next to a wall ends half inside it. Place by the box's side.
- **No two things in one place.** Lamps, cars, benches, bodies, pods, trees and eaves: keep a tile map of what is
  taken while generating and check the boxes afterwards (`mapmaker check project <key>`).
- **Nothing in front of a door, on either side.** A refrigerator stood square in front of a kitchen's second door,
  a stove half inside the refrigerator, a television reached across a door. Keep a clear tile beside every door and a
  path through every room. After any door moves, look at each room from above again.
- **Reserve the approaches to every low window** as well as each door: two tiles on both sides, including signs and
  props with collision off. Confirm the walk or vault links both ways in `mapmaker check build <key>`.
- **Reserve the tile in front of every seat.** A bin beside a bench in plan can stand directly in front of it. Check
  both faces of back-to-back benches, the ends of wraparound seats and the full front of sofas.
- **Aisles at least two tiles wide where space allows.** Look for one-tile strips between a stall and a freezer,
  between buildings, between a car and a shop; widen them or join the goods into one continuous run. Allow for the
  drawn mesh's width: an open tile on the plan can still be a squeeze.
- **Keep non-colliding objects out of the walking space.** A bike standing across a path leaves a soldier inside it.
  Lean it against a solid wall, away from doors.
- **Keep pipes off doors, gangways and windows,** including drain pipes and anything movement ignores. Move the
  parapet's notch with a pipe and check both climb links. Check every pipe's foot again after the last pass of
  crates.
- **Props stand a tile off walls where soldiers would take cover.** A console flush against a room's wall takes the
  wall's standing places. Leave a tile unless the prop is meant to be that wall's cover.
- **A piece too small to be cover that still takes its tile** (a rubbish bag, 63 by 54) leaves a floor tile nobody
  reaches. Leave it out or stand it in a tile something already takes.

## Rooms that make sense

- **Nothing stands in the middle of a floor without a reason.** A bench, a cabinet, a plant or a dryer goes against a
  wall or in a corner; only a table with its chairs, a rug or an island stands free. A corridor keeps a lane: what
  stands in it stands along one wall, between the doors.
- **Rooms have a use.** An office floor has desks in rows or cubicles, a meeting room, a kitchen corner, toilets and
  a reception by the door; a lobby has a reception desk with its chair, seats, a runner from the doors, pictures,
  plants and a lamp, and is not a storeroom.
- **Leave a room its floor:** two free tiles inside every door; racks, shelves and cabinets along the walls with an
  aisle between and a low piece in the aisle for cover; a lane all the way round.
- **Furnish the middle as well as the edges.** After thinning a room, look at its middle three by four tiles; if
  bare, give it a use (a forms table, a printer, a display, a preparation island). A room with a pool table or a
  seating group may need only a rug.
- **Lay out a working room before adding small props.** Trace the routes between entrance, worktops, till, service
  door and storage; keep room to turn and carry. Check the first two tiles on each side of an access and the full
  width of a loading opening. Hang boards on solid wall, away from openings.
- **Keep deliberate pairs in public spaces.** Matching planters at the corners of galleries and bridges make a floor
  plan easier to read. Keep pairs together on every floor; vary the shops instead. Leave a way round each end of a
  display, especially between a checkout and the windows.
- **Furnish work areas with useful things on their counter or shelf,** grouped to break with what they stand on.
  Don't fill clear circulation space to make rooms look busy.

## Things come with what belongs to them

- A lamp post with its light; a fire with its light; a pod with its vapour and glow; a body with its webbing; a desk
  with its chair; a street with kerbs, lamps and something at its ends.
- **Detail that plays no part is still expected.** An empty planter reads as unfinished. Plant what the game plants:
  `URB_TrainStation` stands a `Bush_B_Flower` in every `Planter_A` (53 over the tub's foot) and two `Bush_C_Flowers`
  in every `TrainStationBenchA`; the offices stand a `Plant_A_B` or a small cypress in a `PlanterNeoclassical`. Copy
  the plant with its host from one pair of the map, at its own offset, and group the two to break together (a grenade
  on a tub leaves no bush floating). A loose plant mesh with no pot (`Plant_A_B` alone) reads as leaves on the floor.
- Cheap and telling: pictures on walls between rooms, drinks machines with their backs to a hall's end wall, bins,
  paper boxes and benches at doors.
- **Theme.** Every prop kept from the base or copied in belongs to this place: no lorries at an office, no green
  trees in snow, no police posters in a boardroom, no park lanterns at a remote outpost (see
  [light and weather](light-weather.md#lamps-that-fit-the-place)).

## Laying out cover

Loose cover decides how a map plays. Lay it as a player would expect to find it, then check it on a build.

- **Keep loose half cover sparse.** Where practical, leave two clear tiles between it and other cover, low or
  full. Measure from the nearest occupied tiles of both pieces, including diagonals. A long piece's pivot
  can hide a tight gap at its end. Thin clusters first, keeping the stops that let soldiers cross open ground.
  Move or remove each breakable prop with its [paired block](cover-audit.md#cover-blocks).
- **Check one move at a time on a fresh build.** For a soldier showing 8.0 Mobility in LWR, use
  `mapmaker tactical range <key> --landing 1 1 --mobility-tiles 8.0 --basis predicted --json`.
  Repeat for each start, including `--landing 2 1` for the first soldier in a second landing zone.
  In `data.result.tiles` count only stops in band 1. Band 2 needs a dash. Check a candidate with
  `mapmaker tactical tile <key> 3 8 0 --json`. Look for half or full cover facing the likely threat in
  `data.result.faces`. Repeat the range check from that stop with `--from 3 8 0` in place of the landing.
- **Check the path both ways.** Try
  `mapmaker tactical route <key> --from 3 8 0 --to 8 11 0 --mobility-tiles 8.0 --basis predicted --json`
  with the actual standing tiles, then swap them. Aim for a path cost of 6 to 7 to allow a detour.
  One move costs at most 8. A diagonal step costs about 1.41 and `withinBudget` alone allows a dash.
  If thinning breaks a route, move a piece to bridge the gap and check again.
- **Keep deliberate groups together.** Pieces serving one purpose can touch or stand a tile apart.
  Leave a tile-wide way through or around the group. Examples include
  - a gate: two road barriers as a chicane (`MilitaryBarrierB`, three tiles), sandbags either side, stores by the
    booth;
  - a lorry being unloaded: pallets and crates in a row beside it, a forklift (`ForkLift`, `EWI_HQAssault`), a
    tarped load;
  - a garage front: fuel drums at its corner, a cart parked outside;
  - a tank farm: drums in a row at the tanks' end, pipes (`DamPipesBoxA`), a long crate stack
    (`WoodCrateStackB_3x1`);
  - generators beside the building they feed, with their switch box and fuel;
  - a stockpile under a floodlight: two rows with an aisle;
  - watch posts behind a ledge's fence: two tiles of sandbags (`SandBagePile_192`, `URB_MilitaryAmmo`) and an
    ammunition case (`MilitaryCaseATall`).
- **Natural cover (logs, rocks, drifts, stumps) stays scattered in woods,** but not evenly. The game's fallen trunks
  are lengths joined end to end: in `LLrgScout_CreepyForest` 66 of 69 `TreeCover96` pieces have another length one
  tile away. Join the left, middle and right pieces at their pivots, 96 apart along local +y; make one fallen trunk one
  locked group with Break together off; vary lengths, angles and nearby branches. A stump turned 44 degrees lost cover
  on two sides.
- **Trees and other tall cover stand apart: no trunk within 4 tiles of another** (3 as a rare, meant exception).
  Groves laid with gaps of 2 cut sight lines in ways nobody could read and gave high cover everywhere. A wood reads as
  a wood from its undergrowth, logs, stumps and the tree line past the grid; trunks inside the grid are cover first.
  A grove is a few trees 4 to 6 tiles apart with brush between.
- **Cover is staggered, not lined up.** Two or more cover pieces on one row or column within about six tiles make a
  wall with no way round and a firing lane beside it. Step each piece a tile or two off its neighbours' line.
  A generator's lattice (`range(i0, i1, 2)`) lines things up by itself. Fences, hedges and trains form lines
  on purpose.
- **No cover on the play area's edge.** Keep the outer two tiles of the grid free of cover: a unit there can't be
  flanked from behind, and half the piece's cover faces tiles nobody stands on. Mark the edge past the edge line
  instead (see [ground](ground.md#mark-where-the-play-area-ends)).
- **Tall sight-blocking cover is few.** Under Long War with a squadsight soldier in the squad, the game repeats sight
  checks for every pair of enemies after each move, and a tall piece alone in open ground cuts long sight lines and
  adds step-out tests. Forty-four tall hay bales scattered as cover in open fields more than doubled that cost and
  froze the game for seconds at each move order; short bales cost nothing measurable, and simpler collision did not
  help. In open ground use low cover; stand tall sight-blockers few, apart, or against walls and buildings.
- **Count high cover over the whole map** and keep it the lesser part of all cover.
- **Look for open squares, not only the overall share.** The same share of covered tiles can come from an even
  scatter or from open ground alternating with shelter. Count the completely walkable five-by-five areas with little
  or no cover, and look from above as well.
- **Every area has places to stop.** Each yard, lane, hall, gallery, roof and room needs cover with no run of open
  tiles longer than a move between them, and no long open run from a landing to the first cover. What filled bare
  runs on one map: skips, crates and pallets along a lane's kerb, small units against walls, tubs and benches on the
  steps of doors, a bench island in each upper hall, crates round a landing clear of its soldiers' tiles.
- **A reachable roof gets cover** (an AC unit that collides, a few crates), like the ground.
- **Measure the directions of cover.** Count reachable tiles with cover on opposite sides or on three sides and keep
  three-sided pockets very few. An L is useful; a U of crates is awkward. Moving stock together can pinch a tile
  between opposite faces: look again after each pass.
- **Check:** `mapmaker cover map <key>` draws each level's tiles as none, low or full cover on a built map; read the
  open runs and pockets from it, and compare the count of high-cover tiles with the open and low ones (high should be
  well under both). Before the first build, have the generator list every tree and tall piece by tile and print
  three things: how many have another within 4 tiles (none, but for meant exceptions), every pair on one row or column
  within six tiles (none among trees, few among the rest), and what stands in the grid's outer two tiles (nothing
  that gives cover). Fix them then, not after the first play.
