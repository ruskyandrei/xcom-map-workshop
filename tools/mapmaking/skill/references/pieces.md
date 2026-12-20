# Pieces: studying the game's maps, choosing, sizing and mirroring

Read this when you decide what to build a place from: which of the game's maps already have such a place, which
pieces and which instance of each to copy, what a piece really does in battle, and when to size or mirror one.
Most mistakes in a generated map come from guessing how the game dresses a thing or what a piece does; the game's
own maps answer both, if you read them first.

## Study the game's own maps first

- **Before placing a kind of thing, find three of the game's maps that have it** and read how they do it: which
  pieces go together, at what spacing and height, turned how, with which lights and effects beside them. Fog pods,
  bodies, parked cars, street lamps, office rooms, stairs, roofs, fences and edges were all got right this way and
  wrong by guessing.
  - `mapmaker library <pattern> [kind]` searches every placeable piece and the maps that use it.
  - `mapmaker scene find <map> <pattern>` lists where a map places pieces of a kind: place, turn, box, class, flags
    and which building floors list them. `mapmaker scene near <map> <piece>` lists what stands around one piece
    (the lights, effects and props that come with it).
  - `mapmaker scene pieces <map>` gives a map's pieces as data; `mapmaker scene buildings <map>` its buildings of
    several floors; `mapmaker scene kit <map> <building>` a building's pieces by mesh with heights and turns.
  - Look before you copy: the shots commands take a game map as well as a project (`mapmaker shots map <map> --at <place>`
    with the places to show), so you can see how the game itself dresses the thing.
- **Prefer a whole building of a game map over one made of walls.** A game building has stairs that fit its
  storeys, doors on the grid, furniture that makes sense and floors that cut away. Capture it as a prefab and paste
  it (see [prefabs](prefabs.md)). Made walls and floors are for what the game has no building for (see
  [buildings](buildings.md)).
- **The game's own maps are sometimes wrong.** A deck listed on two floors, a container with an open side, a roof
  that never hides: all are in shipped maps. Matching the source proves nothing. Judge by the built result.
- **Read a piece's shape, don't guess it from its box.** A box hides overhangs, hollows and which side is open.
  `mapmaker shapes kit ...` cuts a piece by a plane (its profile) or at a height (its plan), lists its open edges
  (where the game expects another piece) and gives a building family's numbers (see [shapes](shapes.md)).
- **Pieces are named for what they look like, not what they are.** `SSWingStructRev` is one of the small scout's
  hull blisters (a bulging open shell three tiles thick), not a pod. `SupplyCrateEnergy` is a curved energy field
  seven tiles long that leans a tile and a half out, walked and seen through, with no cover. Look at a candidate
  alone before designing with it: a trial prefab with the candidates in a row, pictured with
  `mapmaker shots prefab <prefab>`.

## Resolving pieces for a generator

- `mapmaker sources resolve <key>` resolves every piece the generator names into a donor (its map, actor and
  components) and measures each one's box. The generator then places pieces by name.
- **A piece copied straight from a map's actor needs no library entry.** Name it by map and actor; it is placed by
  its own box at its own turn. Its middle goes on the tile's middle like any other.
- **Which way a piece reaches from its pivot is its instance's, not its mesh's.** One instance of a fence can be
  mirrored (scale -1 on an axis) and reach toward -x where another reaches toward +x. A fence laid by the box of the
  wrong instance ran 768 units past each corner and through the gap meant for a road.
  - **Check:** after placing, read the placed piece's box back and assert it lies where you meant (the generator's
    measured boxes are per instance). `mapmaker check project <key>` lists pieces off their tiles and overlaps.
- **Check parts copied together against the donor.** With individual measured sources placed by
  `d.like` at a common offset, `mapmaker check project <key>` can report `overlap-source` or
  `support-source` for parts that fit as they did on the donor map. Inspect the fit and ground
  contact in pictures. A vehicle roof can sit on narrow side panels. Moving or resizing just one
  piece can break that fit.
- **A piece's colour is its instance's.** Vertex-painted meshes (names with `VertPaint`) take their colour from the
  map they are copied from: a base map's rocks had moss painted on them, green on a snow map. The library's thumbnails
  show the mesh unpainted, so they don't tell. Read the donor's paint and material in its scene and copy an instance
  that fits (`COverseer_TheBarrens` has plain river rocks, `RocksRiver_VertPaint`). Changing a saved piece's donor to
  another instance of the same mesh keeps its place, turn and cover block.

## Always the lightest instance

Which instance of a mesh is copied decides what each copy weighs, because a copy carries the lighting texture of
the instance it was copied from.

- One pine instance carried a whole 1024 lightmap sheet per copy: 168 trees made 500 MB of a 583 MB map. Another
  instance of the same pine copies at a few kilobytes.
- One planter (`TrainStationPlanter`) carries 532,480 lighting texels a copy even at its lightest; forty of them
  were 21 M of a map's 52 M. `Planter_A` (`URB_TrainStation`) carries 24,576.
- A glass railing panel carried 139,264 texels a copy where its neighbour carried 8,192.
- A snowy pine (`pineTree_Snow`) carries 98,304 texels a copy. A cluster of pines carries 3,072.

So:

- **Run `mapmaker sources lightest <key>` before the first build and again after adding kinds of piece.** Read its
  top lines, not only its total: one kind can outweigh the rest of the map. It weighs each piece only against the
  maps prepared in the workspace, and says how many of the install's maps are not: preparing the maps that place a
  heavy piece too (`mapmaker scene find <words>` names them) may find a lighter placing.
- **Read the Build's "lightmaps inside the map" line** and `mapmaker check size <key>` after a baked build. A map
  of hundreds of megabytes loads slowly and is kept in memory for the whole battle.
- Fewer source maps weigh less too: take a site's pieces from as few maps as fit.

## What a piece does in battle

A piece's look says nothing certain about its collision, cover or whether it breaks. Read it.

- **Check each actor before copying it for cover.** The same mesh can have collision on in one place and off in
  another. For an existing copy, `mapmaker inspect <key> --target <target> --json` gives its source in
  `record.from`. Prepare that map and compare `mapmaker scene pieces <map> <mesh> --each`. In the JSON, read
  `roles` and `collides` on each entry in `data.groups[].placings`. A source with Gives cover on and collision off
  shows *No cover* (`coverWarning` is `no-collision`). The editor flags this with a yellow warning beside Flags.
  Choose a matching actor with cover on and collision on, naming it as `<map>:<actor>`. Check scale, materials
  and durability too. If you keep the non-colliding piece as cover, give it a [cover block](cover-audit.md#cover-blocks).
  On the built map, check every exposed side with `mapmaker cover why <key> <i> <j> <level>`. Look for the
  expected grade and the actor or block supplying it in the direction of the piece.
- **Some scenery collides with nothing and gives no cover:** snowy pines, snow drifts, corn, the train yard's
  locomotive, some picnic tables and car wrecks (`RustedCarB` gives nothing, `RustedCarA` gives low cover all round).
  Such a piece needs a cover block of its footprint (see [cover audit](cover-audit.md#cover-blocks)), or it is
  scenery.
- **A cached scene without piece flags means "not known", not "collides with nothing".** Prepare the map again
  rather than treat unknown pieces as scenery.
- **Nothing indestructible as cover unless it would be so.** Check [durability](features.md#durability-in-battle)
  on an `XComDestructibleActor`. An `XComLevelActor` never breaks.
  A map often has both of one mesh (`URB_OfficePaper_EWI`'s `Dumpster_A`: one that breaks and collides, two that
  do neither): copy the one that breaks. Stairs, pods and a lorry's bed may stand for ever; a crate, a bin, a planter
  or a vent may not. `mapmaker scene pieces <map>` gives each piece's class and flags.
- **A piece from outside its own map's play area may not stop anyone.** Backdrop pieces (a boundary fence panel,
  a far wall) often have no collision the game's movement and cover sweeps can meet, even with Blocks walking on in
  the panel; a plain `StaticMeshActor` is never counted for walking, cover or sight whatever its flags. Before a
  fence, railing or barrier goes inside the play area, check that its source stands inside its own map's grid and
  is a level actor or prop that collides. Check `mapmaker compile <key>` for `flags-walking-risk` once per
  suspect mesh. A tile marked occupied offline can still be crossed in battle. Test the crossing in game.
  To make a see-through barrier stop units, lay a Blocker along it (see
  [cover audit](cover-audit.md#blockers-and-invisible-floors)).
- **A piece with cover switched off in its own map** gives none as a copy: `URB_StreetOverpass` has a Jersey wall
  saved with Gives cover off. Set the copy's flags as the ordinary ones have them, or copy an ordinary one.
- **A piece that collides still closes its tiles while Blocks walking is on**, even if it gives no cover. A thing
  meant to be walked through (crops) needs walking, cover, sight and mouse flags all off.
- **Some pieces glow in the fog of war.** Snow drifts and clumps (`SnowDrift_A`, `SnowClump_Roadside`,
  `SnowClump_A`) wear a translucent snow material the fog does not dim: in explored fog they keep full colour on
  ground gone grey, and a piece partly in sight is lit along its whole length. A few under neutral light pass; two
  hundred under a blue moon read as a glow. Use them few and small, away from open ground the squad leaves behind,
  or lay opaque made snow instead. Only the game shows it (see [in the game](in-the-game.md)).

## Grid pieces keep whole tiles and levels

Doors, ladders, cars, vans and fracturing pieces (walls, floors and furniture that break in parts) carry data the
game keeps per tile. A copy keeps it only on its original's grid.

- **A copy of a grid piece stands whole tiles and whole levels (64) from its original**, or the compiler warns
  `off-grid` and the game misplaces its tiles. A door keeps its frame link; a car's body and glass keep their link
  and partner and move onto the grid as one.
- **Take fracturing furniture from a map whose floor height fits.** A shop counter from a map whose floor is at 0
  (`StoreCounter_A_576_FRACTURED`, `URB_CommercialStreet`) is off the grid on floors at 16, 208 and 400; the same
  counter from a map whose floor is at 16 (`URB_OfficePaper_EWI`) is not.
- **Made walls are fracturing pieces too:** whole tiles and levels from where their donor stands. Lengthen a made
  wall by its own numbers, never by moving its place.
- **Some fracturing walls stand off their tile line in their own map,** and copies must keep the same offset: the
  abductor's hull wall stands one unit outside its line, its thin wall twelve to one side and one along. When turned,
  the offsets turn with the wall.

## Sized and mirrored pieces

In the editor, type a positive Scale factor for a single piece. Snap applies to its resulting change
in length. A change list's `resize` uses absolute factors in `sizeBy`. Keep the signs to preserve mirrors.

A record can size and mirror a game piece with `sizeBy: [x, y, z]`: a multiplier over the piece's own scale on its
own axes (X forward, Y right, Z up), three finite non-zero numbers. A negative factor mirrors that axis; the pose
stays a plain rotation. The editor's Size tool and Mirror command write the same field.

<!-- api -->
```python
d = ctx.doc
half = d.piece('BarnARoofA', x, y, z, deg=90, extra={'sizeBy': [-1, 1, 1]})   # the other slope's half, mirrored
```

- **What takes it:** scenery, level pieces, props, destructibles, fracturing walls and floors, cars, doors, ladders
  and bodies. **Refused** (`size-kind`, the record left out): lights, effects, sounds, flares, spawn points, mission
  objects, cover blocks, invisible floors and ladders, and anything made from numbers (made walls, floors, ground
  and shapes: change their numbers instead). A deleted piece's size is noted, not built.
- **Use it** for the mirror image of a piece or a half instead of hunting for a mirrored donor: the other half of a
  symmetric building, a roof half for the other slope, a counter with its sink on the other side. Also to stretch a
  fence or table over a gap, or make a crate squat.
- **Don't mirror lettering:** signs and posters read backwards. Copy and turn them.
- **Mirror a door, a ladder or a body by place and facing** (turn it), as the Mirror command does; the game never
  mirrors them.
- **A mirrored donor sized -1 on that axis is built unmirrored**: `sizeBy` multiplies the instance's own scale.
- **Work out a sized piece's box yourself** (each corner through the size and the turn) before placing it against
  anything; measured boxes are at the piece's own size.

Sized and mirrored pieces play as the game's own: they draw, block walking and shots, give cover by their new height,
break at their size; doors, ladders, bodies and fracturing walls mirrored whole open, climb, cut away and break.
Two traps, both reported by the Build:

- **The cover gap** (`cover-gap`): a face that ends more than 32 and less than 56 units into a tile fills that tile,
  and the tile beyond is too far from it for cover. End faces within 32 of a tile line, or 56 or more in. Two pieces
  sized 1.5 each way gave no cover on any side.
- **Collision lost:** sized unevenly (factors that differ, sign aside), a piece whose simple collision is a box,
  sphere or capsule collides with nothing in battle: walked into, no cover, shot through. The Build's log warns of
  each. Size such a piece evenly, or use one with convex collision (a dumpster collided at every size).
- **Grid pieces** keep their per-tile data only when the mirror is across a tile line or a tile's middle; any other
  size is `off-grid`.
- **Check the middle of a low prop after sizing it.** A one-tile sandbag pile scaled to 89% to fit its width fell
  below the game's occupancy test: its tile still gave low cover on four sides but a unit could end a move inside
  the bags. At stock height it blocks its own tile and leaves the tiles beside it clear. Compare the occupied tiles in
  `mapmaker check build <key>` before and after sizing; for boulders, check how far a toe reaches into the next tile.

## Pieces that are cheap and telling

- **Tall sight-blocking pieces cost play time.** See [placement](placement.md#laying-out-cover): keep them few and
  apart.
- **Check the space above a tree.** Both editor looks show the full crown of intact pines, snowy pines, gnarly
  trees and cherry trees. The game can show just the trunk and a few branches near the camera. The source box
  and floor listings still use the close-up mesh. Check overhead clearance in a picture, for example
  `mapmaker shots map LAbductor_FarmOutskirts --at 95,4,7 --distance 3200 --look game` after preparing that map.
  Pick a tree by its trunk. Placement and Drop to surface pass through the leaves.
  Clusters (`pine_Periphery`) make a forest past the grid.
- **Effects and sounds come from other maps too.** The Add panel's effects list every map's, and a particle system
  can carry its own sound (fires crackle, birds call): see
  [light and weather](light-weather.md#effects-that-make-sound).
