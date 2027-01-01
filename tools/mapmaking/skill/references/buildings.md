# Buildings: cutaway, storeys, open wells and ladders

The editor's New box tool uses Snap across and up unless the user explicitly chooses a floor.
A change list's `building` and `floors` boxes take game coordinates, including fractional corners.
Check the saved boxes with `mapmaker inspect <key> --kind building`.

Read this when a map has buildings soldiers go into: made walls and floors, a pasted game building with storeys,
stairs, roofs, an open hall or well, ladders and drain pipes. A building plays right only when the game's cutaway
hides the right pieces with each floor, every tile a soldier should reach is linked, and doors, stairs and ladders
join the storeys they claim to. For pasting a game building whole, read [prefabs](prefabs.md) too.

## Heights and the grid

- **A tile is 96 units, a level 64, a storey of the game's buildings 192** (three levels).
- **Office floors stand at 16, 208, 400 and 592.** Pavements and office floors stand 16 over the asphalt, and the
  Industrial Office's doors stand at 16, so floors there keep every door whole levels from its map.
- **The game's tile lines are one unit under the editor's.** The editor places by the grid's `origin`; the game
  counts tiles from its `tiles` corner, a unit lower on every axis. A thing meant to be symmetric about a tile line,
  or to clear a tile's middle by a hair, is placed from the game's corner: two mirrored halves placed from the
  editor's origin were two units out of step.
- **A cleared map has even cursor storeys 192 apart** from the grid's bottom. A building with `cursorFloors: true`
  brings its own, so the mouse wheel stops on its floors.
- **Test a shared cutaway across changes of height.** With a soldier on the highest deck,
  move the pointer over a shorter wing without touching the wheel. The requested level can
  stay the same while the local cutaway drops below the soldier. If the deck vanishes,
  extend the occupied cursor floors across the shared footprint. Check the floor lists
  again for tall pieces and verify both the upper view and the lower room in battle.
  Empty camera stops above a landing do not require another walkable slab.
- **Storey heights fit the stairs used.** Flights come in fixed rises: the police station's filled wooden flight and
  the industrial metal ones rise 192, some other wooden flights 272.

For a canopy that soldiers can land on, enable collision and Floor. On a fresh build check an edge and
the middle with `mapmaker tactical tile <key> <i> <j> <level> --explain --json`. Look for a floor at the
roof height, a valid destination and links across the roof. A mouse hit on the roof can occur
even with no floor there. A detached canopy can support grappling without stairs. Test landing
separately. On a partly occupied tile (both `0x8000` and `0x10000` in `flags`), a soldier can
grapple onto the edge but be unable to turn flight off over the same deck. Check the height
of the top relative to the nearest 64-unit level boundary before changing the supports.
In one case raising only the top by six units placed the floor just inside the next level
and allowed landing. Rebuild and check both levels for a single stop at the new height.

### Walkable roofs the mouse skips

Check **Floor** and **Mouse picks it** separately. A slab can inherit a roof piece's mouse exclusion.
Soldiers then have paths across the roof, but clicking a destination can select the room below.

1. Use `mapmaker inspect <key> --target <target> --json` to read the slab's source and any explicit
   flags. For its donor, use `mapmaker scene pieces <map> <mesh> --each --json`. Match the actor in
   `data.groups[].placings` and check for both `floor` and `mouse` in its `roles`.
2. On an accessible roof missing the mouse role, enable **Mouse picks it** on the slab. For an
   existing project the [flags change](editing-a-project.md) can set just `{"mouse": true}`.
   Check other roofs using that source. Leave purely decorative surfaces alone.
3. Rebuild. Check the upper landing and the room underneath with
   `mapmaker tactical tile <key> <i> <j> <level> --explain --json` at both levels. In battle,
   point over the building before scrolling up. Verify the selected height and order a soldier
   up the ladder. Scroll back down and check that the same horizontal position still selects the room.

## How the cutaway works

- **The lowest floor listing controls the floor cutaway.** A roof listed downstairs stays visible
  in the editor's lower view. In battle a source roof can still disappear while its copy stays
  drawn, even with identical listings and heights. Compare the source and copy with a soldier
  inside each and the cursor on the interior floor. Then raise the cursor and check that each
  roof returns. Include rooftop equipment and lights in both checks.
- **The Build lists a piece on every floor whose box it touches with its bottom more than 20 units under that box's
  top.** A copy whose source building matches keeps what its map saved.
- **A copied wall can have collision and still inherit an empty floor list.** If a rear wall stays visible when
  its storey cuts away, check for `not-listed` in `mapmaker check build <key> --only floors`. Check that the
  wall belongs in the floor box. Use *Hides with its building's floor* in Flags or add
  `{"op":"flags","target":"added:<id>","flags":{"hidesWithFloor":true}}` to a change list for
  `mapmaker patch apply <key> <changes.json>`. This requests cutaway without changing walking or cover.
  Set `hidesWithFloor` to false or null to return to automatic listing. Rebuild, check that the wall no longer
  appears under `not-listed` or `two-floors`, and compare the cutaway from both storeys.
- So: floor boxes meet at the upper floor's deck underside; a deck, ceiling or roof starts above the lower box's top
  less 20; a made floor laid within 20 units under the upper floor's bottom is listed on the upper floor alone.
- **A one-piece deck or roof that reaches down to the ground never hides** (a bookstore's mezzanine, a container's
  roof, a UFO hull in a building made of boxes): both floors list it. Replace it with a made floor at its height,
  or copy the piece from another place in its map where it hides rightly.
- **What a soldier goes into under a roof is a building.** Each boxcar of `URB_Trainyard` has a building volume of
  its own with two floors (base and sides on the first, roof on the second); a copied boxcar without one never hid its
  roof over a soldier inside. Give anything enterable a building record, its boxes turned with it.
- **Tall scenery inside or beside a building's box** (a silo, a water tower) is not cut away: keep it out of play.
- **A flat thing that collides with nothing** (a helipad's marking, a decal) is in no floor's list and stays drawn
  when its floor hides: give it `hidesWithFloor: true`.
- **Ceiling fittings belong to the storey above.** A fitting hung under the slab is listed with the room it lights,
  so it stays in the air when that room's ceiling cuts away. Stand it with its head in the slab, 1.5 under the next
  level: it then touches the next floor's box and is listed there alone.
- **Overhanging signs go into the roof's cutaway.** A sign over a kitchen door hid a soldier after the wall cut
  away. End the lower box five units past the wall line and add a shallow upper-floor box over the pavement in front,
  starting below the sign and above a soldier's head. Keep neighbouring stalls out of it; check lamps and projecting
  trim too.
- **Leave a bridge's banks out of its cutaway.** A deck box that clips the edge of a bank's surface by a few units
  lists that whole surface upstairs, and at channel height the game then draws only the dark foundation. End the
  deck's box a little inside each end of the span. Watch the pier too: an unlit face pressed against the deck shows
  when the camera takes the deck away.
- **Wings joined by a bridge are one building,** their storeys floor by floor in one record. As two buildings, the
  cursor crossing the bridge left the first, and the game hides a building standing between the camera and a cursor
  outside it down to its ground storey: the storey being looked at vanished whenever the mouse reached the bridge's
  end. A skybridge is a slab, two glazed walls and a lid between the buildings, with a box of its own on each of one
  building's floors (ground too, so it cuts away over a soldier under it).
- **Drawn walls, slabs and ground pieces use their own bounds.** A ground block has collision even when the
  original scenery had none. A shape with the Ground role stays off the list. Forcing a piece to hide still
  requires it to touch a floor box within two units and pass the 20-unit test above.
- **Check copies against every building that could list them.** Run `mapmaker compile <key> --json` and read
  the run's `compile-report.json`. A `building-floor` note about a copy outside every floor can indicate a
  missed box, a shallow overlap or an exclusion carried from the source. Confirm the result with the Floors
  buttons and `mapmaker check build <key> --only floors` after building. The check can miss a ground-floor omission.
- **Identify the copy before editing it.** In `mapmaker check build <key> --only floors --json`, the finding's
  `actor` identifies the built piece. Quick and baked builds record its project name in `builtActors`, even
  when a panel, effect or other copy shares its pivot. If an older build reports only the built actor and mesh,
  run `mapmaker build <key> --quick` and check again. A shared position alone cannot identify the copy.
- **Check:** `mapmaker check build <key>` reads the built floor lists: large pieces on two floors' lists, pieces
  inside a building's box that no floor lists (also furniture through a wall, and flat pieces that need
  `hidesWithFloor`). Then look: `mapmaker shots floors <key>` at each floor setting, where every storey must show its
  own floor; furniture standing over the storey below means a slab is hidden or missing.

## The map's own buildings

- **Move or resize one of the base map's boxes.** Find its volume with `mapmaker scene buildings <map> --boxes`
  and read `mapmaker api base_floor_box`. The list starts at floor 1 as in Buildings. Use the volume name
  from the chosen map. A notched volume keeps its outline when moved and becomes rectangular when resized.
  Empty slots after the last floor no longer lock a building. A missing box on a used floor still does.
  Check the edited building with `mapmaker inspect <key> --kind building`, then `mapmaker check build <key>`.

<!-- api -->
```python
# Raise one roof box on Research Outpost. Coordinates are [x0, y0, z0, x1, y1, z1] in game units.
box = ctx.doc.base_floor_box('XComFloorVolume_32')
box[5] += 24
ctx.doc.base_floor_box('XComFloorVolume_32', box)
```

- **Keep a base building as its own record** (`replaces`), never rebuilt from its boxes: a remade one lists by the
  Build's rule and gets hulls and roofs wrong.
- **A roof can inherit a lower listing even after a resize.** If the deck and roof still
  appear together under `two-floors`, inspect the roof's underside and both floor boxes.
  In a working copy, try a fresh lower box in the same building where the saved inclusion
  is unwanted. Keep its footprint and bottom. Set its top and the next box's bottom
  together so the roof reaches the upper box and extends at most 20 units below the
  boundary. A fresh box can change membership across the whole floor. Run
  `mapmaker check build <key> --only floors`, compare other pieces and check the view in
  battle with the cursor on the interior and then the roof. Reselecting a soldier
  can raise the cursor floor.
- **After Clear map**, restoring the original pieces keeps the surviving floor groups without a box edit.
  An explicit building deletion still takes precedence. Rebuild and check the volumes with
  `mapmaker check build <key>` (see [base map](base-map.md)).

## Making a building of several storeys

The game has no office of more than one storey to paste. What worked for made blocks, read back from builds and
walked in the game:

### A storey's parts

- **Walls from 8 under the storey's level to 184 over it,** so they stack without a seam; the ground storey's start
  on the asphalt, 16 under its floor.
- **The floor a made slab 8 thick with its top on the level;** the building's floor box from one level to the next.
  The Build then lists each wall and slab with its own storey alone.
- **A low wall 56 high** round a roof or a stairwell is the roof's parapet and low cover.
- **Made floors and roofs hold in battle by default.** To let one break, use
  [custom durability](features.md#durability-in-battle) such as `durability=80` on a slab.
  With the Default setting, `generated.breaksInBattle` or an older slab's `breaksFurther` still lets it break.
  A soldier standing on a part that breaks away can stay in the air until ordered to move.
- **Made walls keep posts at their joints:** at an L, a T or a crossing, a 32-unit strip of each wall is unbreakable,
  so a blasted building keeps its corners. Nothing to write; `generated.posts: false` turns one wall's off.
- **Blasts near a doorway or window can misfire:** Break near a gap can take a piece out past the blast's reach and
  leave one inside it. Look at the wall after each blast and blast again, or a little further from the gap.
- **A made outside wall that cuts away on an upper storey leaves a grey strip** about half a tile wide on the floor
  where it stood, with shimmering streaks. There is no known workaround; mention it if a map shows it.

<!-- api -->
```python
d = ctx.doc
for k, z in enumerate((16, 208, 400)):                # the storeys of a three-storey block
    d.slab(FLOOR_LOOK, x0, y0, z, 12 * 96, 8 * 96, holes=[STAIR_HOLE], z0=-8, z1=0)    # 8 thick, top on the level
    bottom = -16 if k == 0 else -8                    # the ground storey's walls start on the asphalt
    d.wall(OUTSIDE_LOOK, x0, y0 + 8 * 96, z, 0, 12 * 96, height=184, bottom=bottom)     # outside face toward +y
    d.wall(OUTSIDE_LOOK, x0 + 6 * 96, y0, z, 90, 8 * 96, height=184, bottom=bottom,
           sides={'A': 'B'})                          # a partition: both faces the inner side
```

### Stairs

- **A flight a storey, in two lanes side by side that turn back at each landing.** The police station's wooden stair
  (`WoodStair_05_FilledUnder`) is filled under, so one flight cannot stand over another: pivot 62 from its foot,
  climbs toward +y at no turn, 176 wide by 316 long, rise 192. The steel one (`ConcreteStairs_A_04_NoRail`) has its
  pivot at its middle, 168 by 288, also toward +y. The slab over a flight has a hole of its 2 by 3 tiles; a low
  wall guards the well's open end. A flight is listed on both its storeys, and should be.
- **Give stairs room.** Two flights walled into a well four tiles wide, with a doorway at each landing, worked and
  looked squeezed in. Leave the well open to a stair hall beside the corridor, a low guard only where the well is
  open below. Where a wall is taken out, put cover in its place (a sofa with its back to the stairs, planters): an
  empty open hall is a firing lane.
- **Stairs in an end hall: one flight a lane, the lanes on opposite sides.** The concrete flight (2 by 3 tiles)
  needs two tiles of floor before its foot and two at its head, so the hall is seven deep. The next storey's flight
  goes in the other lane, so no flight stands over another. A lane stands two tiles off any shop front, or the end
  shop's door opens onto a one-tile slot beside the flight.
- **Check every lane of a stair, in both directions.** Two turns of one metal flight sampled different tile levels;
  setting the stair's pivot four units under the low deck gave every lane links both ways. A stair whose tile floors
  stand 9 units under the next level (54, 118, 182 against 63, 127, 191) put a soldier on its slope on the level above,
  with no floor, and the game moved him a tile aside. `mapmaker check build <key>` reads the stair's tile levels and
  links.

### The stair house on the roof

- **The top flight comes out in a head house:** walls round the stair at roof level and a lid slab a storey up,
  with a floor box of its own, so the lid hides while the cursor is on the roof (that is how the house is seen into).
- **It is a box inside the roof's parapet,** not a wall on the roof's edge: the parapet runs unbroken along the edge
  and the house's back wall stands 20 inside the edge line.
- **Close its corners.** Made walls meet on their middle lines and leave a notch 12 square at each outside corner:
  run one wall of each corner 12 past both ends and stop the other 12 short.
- **A lobby at the stair's head:** at least two tiles between the top step and the far wall, and the door a tile
  clear of the stair's top (a wooden flight's newels reach 0.3 of a tile past its lane).
- **The row against the back wall takes no orders,** because the back wall stands in it. Count that row as wall:
  make the lobby a row deeper if two rows are to be stood on, and put something in the dead row (pallets).
- **A thing built against an edge needs its own wall on that edge.** Two stair houses stood open at the back, where
  only the parapet was, and every picture had been from the front. Look at every building from all four sides and
  corners, roof and each storey: `mapmaker shots sides <key>`.

### Doors and windows

- **A door stands in the middle of what it serves:** a one-tile door in a wall or corridor an odd number of tiles
  wide, a two-tile door in an even one. If the grid won't allow it, move a wall a tile.
- **No door in a corner.** At least one whole tile of wall on each side of every door. So a corridor with a door at
  its end is an odd number of tiles wide, three at least.
- **An odd-width hall takes a pair of doors,** not one: two double doors either side of a triple window keep a
  15-wide end wall symmetric.
- **An opening fits its door,** not a whole tile: a 96 by 148 opening round `DoorSwingSingleBarn` left gaps beside
  and over the leaf. That door is 88 wide about its pivot and reaches 154 over the floor (opening from pivot -44 to
  +44, 8 to 154 high). For another door, fit one opening by eye in the editor, read its numbers and use them for all.
- **A wall with a door closes a room.** A wall that stops short of the next wall leaves its door standing in a stub.
- **No window in a wall's last tile before a corner,** and no room wall landing inside a window.
- **ComKit windows stand with their pivot on the floor in the middle of their gap:** gaps 63 to 170 high
  (`StandardDoubleC` two tiles, `SingleC` one, `TripleC` three) or 16 to 170 (`LongDoubleC`).
- **A door is its frame and leaf** copied from one that stands the way the wall runs, whole tiles and storeys from
  its place, the two linked; a double door is two, mirrored.
- **Check:** `mapmaker check project <key>` finds a door with a closed tile beside it, pieces on one tile, pieces
  that float and pieces off the grid, from the saved project alone (it needs the pieces' boxes as placed: a turned
  group is checked at its new turn). Whether every room is reached is asked of the build: declare the rooms and
  doors in the generator (`ctx.intent`) and run `mapmaker check play <key>` on a quick build; a door with no link
  through it and a room not reached are errors there. A door that can be walked round and a window at a corner are
  yours to see: look at every door straight on from both sides.

### Wall faces and materials

- **Check a striped wall across the posts and openings at the same height.** The stripe on RO Beta
  Wall North should run continuously across each face. The grey bands in the original pattern remain.
- **Use one slab for clean restaurant wood.** URBCom Rest Balcony Low, Balcony High and Roof384 Deck
  start with clean boards at any size. Copy a stock piece to retain its painted scorch marks.
  Rebuild older maps before comparing the preview and the package. Check the full surface in both.
- **Walls have an outside.** A ComKit outside look (`Wall_ExtCROWN`) drawn toward +x shows its outside toward +y,
  so draw a building's walls clockwise seen with x right and y up. Some looks are the other way round: build one
  sample wall and look at both faces before drawing a building.
- **One material round the outside of a building, one round the inside of each room.** Most looks draw one thing
  on side A and another on side B, so a building drawn without care has rooms in two materials. A made wall's
  `sides` say what each face shows: face A is toward +y of a wall drawn toward +x (at its `y1`), face B at `y0`;
  each is `'A'` or `'B'` of its own look, or a side of another look.
  - an outer wall: outside face its look's outside, inside face the room's material;
  - a partition: both faces the side that matches the outer walls' inner face (or each face its room's);
  - **a roof is outdoors:** a parapet shows the building's outside on both faces, and a stair house's outer faces
    show it too.
- **A face is one thing along its whole length.** Rooms that should differ need the outer wall drawn in pieces, one
  per room.
- **Judge by the wall's height, not the look's list.** A look's materials go by height bands (192 for most): a
  storey-high wall shows only the band under the first split. `Wall_ExtCROWN` side B, `Wall_IntSPLIT` side B,
  `IndustrialOfficeWall256A` side A and `IndustrialOfficeWall512A` all draw `ComKitWainscoatingB` there, so they
  match; a 56-high parapet is nearly all trim.
- **Keep indoor finishes inside the walls.** Change floor material at the centre line under a wall, and align
  neighbouring patches with the same world mapping.
- **Check:** `mapmaker check project <key>` lists every face that shows something other than its outside's or its
  room's commonest material, storey by storey, with a plan picture. A gable's inner face or a room with a wall
  knocked out reads as outside there: look at the plan before changing them. On a saved project,
  `mapmaker patch faces <key> ...` sets faces without regenerating.
- **Some looks draw wrong in the editor** (several stone and concrete ground looks draw pink; one shop's floor
  tiles draw black). Judge them in a build.
- **A cage ladder is deeper than a wall is thick.** `LadderMetalB_576` reaches 78 from its tile's middle and the
  wall's outer face is at 36: it came 18 through into the room. Draw the wall's one tile behind it 30 further in (a
  wall of its own for that tile on every storey), a recess for the ladder, with no window beside it. A drain pipe (48
  deep) needs none.

## Furnishing by lifting rooms

- **Lift rooms whole from the game's buildings.** Copy every piece in a tile box of a game room, turned by quarter
  turns about a tile corner and moved by whole tiles: chairs stay at their desks and nothing faces a wall. Drop a
  piece whose box meets a wall or a door's free tile, and say so.
- **A lifted box larger than its room goes through the wall** (server racks ended up in an alley): size the box to
  the room.
- **A group's outline comes from its tall pieces.** Rugs and mats reach far past the furniture; counted, they push
  the outline a tile out and the furniture then stands a tile off the wall. Take the outline from pieces taller than
  24, a third of a tile of overhang allowed, and leave out a flat piece whose middle falls outside it.
- **A lifted box is what it holds, not what it is called.** A box named "reception" was a row of filing cabinets in
  the middle of a lobby. Print it (`mapmaker scene plan <map>` with the box) and look at the room it makes first.
- **Cubicle dividers are 194 tall in a storey of 184:** sink them 9 so foot and head hide in the slabs.
- **A piece that reaches past its room's wall in its own map** (the Industrial Office's copier, by a wall half a tile
  off the grid) is placed by itself, turned as its map has it.
- **Shops of one size are described once** and turned half round for the facing row: a unit 7 deep and 8 wide with
  a glazed front (tall window, double door in the middle, tall window); its contents a list of (group, u, v, quarter
  turns) from the back wall and along the row. Twelve kinds from the game's own shops filled thirty-six units with
  none twice on a storey.
- **The generator's walk is not the game's.** It closes a tile a piece covers by a third; a thin row on a tile line
  closes nothing in the walk and a wall in the game. After furnishing, check reachability on a quick build over every
  storey from one ground tile (`mapmaker check build <key>`); it found two 24-tile kitchens the walk had passed.
- **No floor tile in a room that nobody reaches.** What is left unreached must be a thing's own top (a lorry's
  bed), never floor in a room. A desk pod in a corner shut two tiles behind it; a tile clear of both walls opened them.
- **Ask what closes each unreached tile before moving anything.** Sixteen tiles inside a pasted guard booth read
  unreached and stores by its doors were moved for nothing: the booth was two shipping containers whose doors
  (`ShipContDoorL` and `R`) are shut panels, in their own map too. What stays unreached by rights: a shut
  container's floor, a small case's own tile, the ledge tiles behind a ledge's fence.
- **A market stall is a hollow assembly.** The hive's `fishMarket1` is the low return, `fishMarket2` the tall frame
  with a rear doorway, `fishMarket5` the serving counter, and the `2_Top`, `3` and `4` pieces the upper parts; at no
  turn the front is +y. Put `fishMarket5` four units farther forward than the frame and the produce pile 96 forward
  and 58 up, and make pile and counter break together. Leave the rear open, give each stall a cutaway of its own, and
  test its rear panels, doorway, counter and wings for cover separately: the audit sees a box.

## An open well under a glass roof

A hall of shops round a well, with galleries and bridges on the upper storeys and a glass roof, played well built
this way:

- **The well is holes in the upper floors, in one building.** Each upper storey is the whole footprint's slab with
  the well as holes (the bridges are what is left between them) plus each flight's hole; the roof slab has the
  whole well as one hole. One building record, a floor box a storey and one for the roof. Each storey then cuts
  away cleanly with the cursor on the well's floor, a gallery, a bridge or in a shop.
- **The glass roof is EXALT's ridge skylights** (`ComKitSkylightWindow_*`, `EWI_ExaltHQAssault`, where four ridges
  side by side roof a hall). A ridge is three tiles wide: a side piece on each eave line (`StrDoubleA`, two tiles
  long, its pivot on the eave line at the middle of its length, the two sides a half turn apart), a flat top strip
  (`TopperDoubleA`) over the middle and a cap at each end (`CapA`, one tile deep, three wide). Ridges side by side
  share their eave lines. Copy each piece from one of its kind in that roof, moved by whole tiles, at the roof deck's
  height. So the well is a multiple of three tiles wide, and two caps plus an even number of tiles long. The panes are
  breakable, seen through and ignored for cover; the sun comes through them in a baked build, and the cursor falls
  through them to the floor below, so nobody stands on the glass. A pod that came through the roof is a pair of top
  strips left out over it.
- **Other glass roofs the game has:** the truck stop's flat sheet (`TS_RoofSkylight_FRACTURED`, 4 by 9 tiles,
  fracturing) and the train station's arched frames (`TrainStationRoofFrameA/B`, halves 13 tiles long whose feet
  stand 24 tiles apart, in bays of 6, 660 over the floor).
- **Glass railings give low cover.** The bullet train station's panels (`RailingGlassPanelx1/x2/x3`,
  `DLC1_2_CnfndLight`: a hull 64 high and 8 thick running from the pivot toward +x at no turn, the pivot on the tile
  line) with a post (`RailingGlassPost`) at each end of a run. Break a run into threes and twos, and take the lightest
  instance.
- **Cover in the well:** bench islands three tiles across by two along (`TrainStationBenchA`) down the middle, kiosks
  under the bridges, a planter or a bench every six tiles on the well's edge columns and at the piers between shop
  fronts on every storey, a planter in the middle of each bridge (one lane stays open).

## Roofs

- **A walkable roof is judged at each tile's middle.** A tile has a floor where a line down its middle (30 over the
  level's middle to 34 under it) meets a face no steeper than about 45 degrees (normal z over 0.7). A sloped tile
  (normal z under 0.985) links to the levels beside it whatever the step; a flat one only within 32. The Farm barn's
  roof halves (`BarnARoofA` in `CSmallScout_Farm`) have a gentle slope, a step too steep to be a floor, then a flat
  top; each half reaches over the ridge, so the half whose pivot is east of the ridge is the west slope. Stand them so
  the step lies between tile middles with a few units to spare (pivots 139 either side of a ridge on a tile line).
  With the step under a tile's middle, that slope had floors and no way to the ridge.
- **The standing-room rule:** a tile has no floor where the tile over it is filled at its middle (a box 40 by 40
  round the middle, 124 to 156 over the floor's level). Keep low roofs, vaults and overhangs clear of it over tiles
  soldiers stand on.
- **A roof in play needs cover that collides.** `RooftopACUnitA` (a big roof plant) collides with nothing and no
  floor lists it; the Industrial Office's `ACUnit_D` and `ACUnit_B` and EXALT's `RooftopVentLoStrA` collide, and a
  soldier beside an `ACUnit_D` reads full cover. Turn Floor off on the tall AC units, or their tops become places to
  stand (34 unintended destinations on one map).
- **Check grenade throws from high roofs separately.** In LWR 3.00.02 the aiming limit counts
  the drop, and even a bare edge can catch a short throw. If the layout relies on a grenade
  reaching the street, ask the player to aim from the intended tile at the first open tile below
  and at a farther landmark. Check the arc endpoint and whether confirmation allows the throw.
  A reachable roof and a clear view of the street do not establish grenade range.
- **A roof that looks worth a fight gets ways up:** stairs with a stair house, a ladder, drain pipes. Plan a walkable
  roof's access with the building, not after.
- **Walk every roof and deck a soldier can stand on, end to end, on a quick build:** `mapmaker check build <key>`
  reports how many floor tiles are reached from one of them by the game's own links and lists the rest. A barn roof's
  slope of 64 tiles had floors and no link to the ridge. A fault fixed on one roof is looked for everywhere the same
  piece is placed.

## Ladders and drain pipes

- **The game's ladders and drain pipes are copied like any piece** (class `XComLadder`). Each stands with its pivot on
  the middle of the tile before the wall, its mesh toward +x at no turn, and is climbed from that tile to the roof
  tile behind the wall. For three storeys (ground to a roof deck at 592): `DrainPipeA_576`
  (`URB_ConvienienceStore_Terror`, pivot 16 over the asphalt) and `LadderMetalB_576` (`EWI_HQAssault_MP`).
  `mapmaker library ladder` and `mapmaker library drainpipe` list every height (a search holds every word it is given
  and has no alternatives: one search for each).
- **A ladder keeps whole levels from its original** (`off-grid` otherwise): the 576 ladder's own map has it at -229,
  so on asphalt at 0 its foot stands 27 over the ground.
- **Leave the parapet out over the tile a ladder comes up at.**
- **Read the Build's ladder lines.** The compiler notes `ladder-new-floor` when a ladder climbs to a floor the project
  adds, and `ladder-climb` when its foot or top has no floor. The Build's log has a line a ladder with its foot and
  top tiles: read that the top is the roof's tile and level. `mapmaker check build <key>` says whether the game's
  ladder step links its foot and top tiles.
- **Check which floor owns each rail and post near a ladder.** A post copied from a donor with an upper-floor
  listing kept a listing on a platform ten tiles away and hung in the air when the near deck cut away. Prefer
  outdoor copies with no saved floor entries for posts and rails, and read the built lists. A floor box run through
  a ladder hides the rungs as well as the floor.
- **An invisible ladder** is a climb with nothing to see: a record of its own in `added` (a prefab's `pieces`). Use
  one where a way up must not show or a ladder can't stand: onto a lorry, a container, a rock, a deck, an engine's
  roof (onto an invisible floor there), up a wall where a cage ladder would come through into a room, a lift in an
  alien ship. Group it with what it climbs onto, so a later move takes both.

  <!-- api -->
  ```python
  {'id': ..., 'actor': 'TheWorld.PersistentLevel.InvisibleLadder_copy<serial>',
   'template': {'kind': 'ladder', 'version': 1}, 'ladder': {'type': 'ladder', 'height': 192.0},
   'location': [x, y, z], 'rotation': [0, yaw, 0]}
  ```

  - `type` is the climb's animation: `ladder`, `pipe` (a drain pipe) or `lift` (the aliens' lift).
  - `location` is on the foot floor, at the middle of the tile before what it climbs, and the yaw faces the top. As
    a ladder's, its top point is 76 ahead and its foot 16 behind.
  - `height` is the rise from the foot floor to the top floor, over 0 and up to 2048. Under 64 is warned
    (`ladder-short`; at 48 or less the game plays the climb the wrong way).
  - It takes no donor, components, cover, light, flags, size, state or blasts; a pitch or roll is built as 0.
  - All three animations climb 1 to 10 storeys, onto invisible floors and onto a roof behind a parapet, and a shot
    across it is not stopped. Plan ladders as routes up. Reaching the foot alone cannot tell a
    climb down from a drop.
- **A sized ladder** (`sizeBy` on Z) is drawn at its size and climbed from its foot to the floor its top reaches. It
  needs a floor at its new top (`ladder-climb` warns otherwise). Its climb can still end up to half a storey off, and
  one sized to a roof behind a parapet may stop up to a storey short: prefer a copied ladder of the right height.
- **Walk a deck ladder in both directions** in the build's links, and check cover at its rail.
  Run `mapmaker check build <key> --only ladders start` after changing cover or sight, even far away.
  The writer puts affected original tops before their feet when both are queued. A missing stored link
  (`ladder-not-stored`) matters before rebuilding. A predicted loss afterwards (`ladder-lost`) can
  persist if the top alone is queued. Streamed volumes and mission-specific changes can affect the
  actual order. A battle can offer a drop even where a package predicts a climb down.
  Watch the descent in battle and check again after loading.
