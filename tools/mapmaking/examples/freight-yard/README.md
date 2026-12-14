# The freight yard: a worked example

A small map made with the map maker from the brief in [BRIEF.md](BRIEF.md), the way an agent works through the
skill's order of work: study, new, prefabs, generator, pictures, checks, light, baked build, report. Every command
below ran in this order in a fresh workspace and gave what is said: the whole list, from an empty folder to the
baked build and its checks, took under 10 minutes on one ordinary computer (each step's time is given). Working the
map out the first time, with the pictures looked at and the faults fixed, took about an hour. The generator is [freight_yard.py](freight_yard.py), its helpers [freight_yard_kit.py](freight_yard_kit.py), and the
marks of the in-game list [marks.json](marks.json).

## What was made

- **Base:** the game's train yard, `URB_Trainyard`, cleared to a grid of 30 by 30 tiles and 8 levels. Its backdrop
  stays (the roundhouse, the trains on the far sidings, the pylons); its play area comes back with no ground at all,
  so the generator lays one patch of the yard's own ground over the cleared hole.
- **The workshop:** the Progress Pier's site office (`URB_PierA`, building `XComBuildingVolume_1`, 8 by 9 tiles, a
  flat roof with a ladder, a door on each long side, an office room inside), made into the prefab "Yard Workshop" by
  the generator itself, with tool chests from the truck stop's garage along one wall.
- **The loading apron:** concrete across the top of the map, with a flat car of tarped loads on the right-hand
  siding, a forklift carrying a pallet of drums, a stockpile of crates and pallets, and a fog pod come down on it
  (the train yard's own pod site: pod, rubble, vapour, the green glow). Abduction is the map's mission.
- **The rails:** two sidings ending at the train yard's buffer stops, and a boxcar of crates, the train yard's own
  boxcar building saved whole as the prefab "Freight Car".
- **The two ways the brief asks for:** the squad lands at the bottom right. The sheltered way goes in at the
  workshop's front door, through the workshop and the office and out of the back door onto the apron; the exposed
  way is the open lane up the right, between the workshop's wall and the fence: 15 moves to the apron, the quicker.
- **Dusk:** 19:30, the sun low and warm; floodlight posts past the edges, wall lamps and ceiling lights on the
  workshop.
- **Edges:** a chain fence just past the top and right edges, shipping containers behind it, wagons on the sidings
  past the bottom edge.

## The commands, in order

Run each from the workspace folder (`.\mapmaker.cmd` there on Windows). A command's answer ends with a `Next:` line;
it was followed except where said.

### 1. The workspace (seconds)

- `mapmaker init <folder>` makes the workspace (this example comes with it in `examples\freight-yard`), then
  `mapmaker doctor` from inside it: the editor, the game install, the headless browser and the server all ready.

### 2. Study (about 2 minutes, most of it preparing maps)

- `mapmaker prepare URB_Trainyard URB_PierA URB_TruckStop_EWI DLC1_2_CnfndLight` (a minute and a half): the base,
  the workshop's donor, the garage with the tool chests, and the map with the floodlight post. The first prepare
  also reads the piece library of every map.
- `mapmaker shots map URB_Trainyard` and `mapmaker scene buildings URB_Trainyard`: the yard as the game has it, its
  boxcars and sheds as buildings. `XComBuildingVolume_12` is a boxcar with its doors open and crates inside.
- `mapmaker scene buildings URB_PierA`: `XComBuildingVolume_1` is the site office, 8 by 9 tiles, one storey and a
  roof.
- `mapmaker library forklift` and `mapmaker library toolChest`: where the forklift and the tool chests stand in the
  game. `mapmaker looks ground concrete` and `mapmaker looks ground trainyard`: the apron's concrete look and the
  yard's own ground.

### 3. New (10 seconds)

- `mapmaker new URB_Trainyard "Freight Yard" 30 30 8 --key yard`: the cleared base, saved as revision 1.
- `mapmaker scene left yard`: what the clear kept. Outside the grid the backdrop stays; on the grid nothing, not even
  ground, and the base's alien pods and Meld points are deleted (the generator moves them back in).
- `mapmaker settings show yard`: the map's own orange light, Abduction among its missions, the train yard's sound.

### 4. Sources (10 seconds)

- `mapmaker sources resolve yard WoodenCrateStackBShortA WoodenPalletStack_A TarpedCrateB woodenCrateA_A BarrelMetalonPalletA WoodenCrateStackBTallB ExplosiveGenerator_Small BarrelMetalGroupA LumberPile_F toolChestTall toolChestShort`:
  each piece's measured box, read while laying the map out (one tile or two, how high). The generator resolves what
  it names by itself; `ctx.sources.name(name, prefer=map)` takes that map's placing where the map has the piece.

### 5. Prefabs (under a minute)

- `mapmaker prefab from-building URB_Trainyard XComBuildingVolume_12 "Freight Car"`: the boxcar saved whole, 4 by
  10 tiles. Its height 0 is the train yard's grid bottom, which is the ground there, so it pastes at height 0.
- `mapmaker prefab check "Freight Car"`, `mapmaker prefab test "Freight Car" --quick` (about 10 seconds), then the
  test build's own checks: `mapmaker check build --prefab "Freight Car"` and `mapmaker check cover --prefab "Freight Car"`
  (ok: 10 pieces judged, every side tile reads cover). `mapmaker shots prefab "Freight Car"` pictures it.
- The workshop is not made by `from-building`: the pier's grid starts a level under its deck, so a from-building
  prefab of the office would stand 64 over any ground it is pasted on (its test failed: the ladder no longer
  reached the roof). The generator makes "Yard Workshop" itself (`workshop_prefab` in the kit): every piece of the
  office copied with `like` about the office's own floor, its floor boxes as the building, `cursor=True` for its
  own storeys, and lights at its lamps.

### 6. Generate and look (2 minutes)

- `mapmaker generate yard examples\freight-yard\freight_yard.py`: 40 seconds the first time (it measures each
  piece it copies), 10 after. The generator's log (beside the run) ends with the spacing lists of its `Plan`: tall pieces within 4 tiles of each other, cover lined up, cover in
  the outer two tiles.
- Pictures, each looked at before going on:
  `mapmaker shots top yard` (the overview), `mapmaker shots floors yard` (the workshop roof-off and its roof),
  `mapmaker shots fronts yard` (both buildings from four sides), `mapmaker shots sides yard` (each edge and what lies
  past it), `mapmaker shots eye yard` (from the landing toward the middle and each building), and the two approaches:
  `mapmaker shots eye yard --from 25,22 --to 25,4` (up the lane),
  `mapmaker shots eye yard --from 16,24 --to 18,18` (to the front door),
  `mapmaker shots eye yard --from 18,17 --to 21,11` (inside, toward the office door) and
  `mapmaker shots eye yard --from 22,6 --to 19,12` (the back door and the ladder from the apron). About 10 seconds
  each.

### 7. The saved project (10 seconds)

- `mapmaker compile yard`: ok, 139 added and 799 deleted (the clear); its counts (`--json`) have the base's ten
  pods and Meld points moved. Its warnings, read by code:
  `ladder-new-floor` (the workshop's ladder climbs to the prefab's roof: meant, the build check proves it),
  `floor-headroom` (the tiles under the flat car's loads, the boxcar and the forklift's load get no floor: meant),
  `building-cursor` on the Freight Car (the game's boxcar keeps its own storeys) and `stage-outside` (the fence,
  posts, containers and wagons past the grid: scenery, meant).
- `mapmaker check project yard`: 6 errors, all `floats`, all the boxcar's own crates and its roof: the game's
  boxcar has them where the game put them, on a floor the check has no box for. Answered, not moved. To judge:
  the groups (the pod site, each post with its light, the forklift with its load; each one thing) and the
  fences off their tiles (past the grid on purpose).

### 8. The workshop prefab's own checks (20 seconds)

- `mapmaker prefab check "Yard Workshop"` (to judge: the office's walls reach a fraction under the prefab's
  ground, out of the grid's heights), `mapmaker prefab test "Yard Workshop" --quick`, then
  `mapmaker check build --prefab "Yard Workshop"` (ok: floor and roof reached, the roof by its ladder) and
  `mapmaker check cover --prefab "Yard Workshop"`. The last reads 10 errors that are not faults: the office's
  fractured walls share one pivot, the audit takes them as one box the size of the building, and the two side
  tiles it finds bare are the tiles outside the front and back doors.

### 9. Quick build and its checks (1 minute)

- `mapmaker build yard --quick`: 23 seconds, 20.7 MB.
- `mapmaker check build yard`: ok; 3 buildings, 922 floor tiles; the workshop's floor and roof all reached.
- `mapmaker check cover yard`: ok; 28 pieces judged, 120 side tiles, none bare.
- `mapmaker check play yard`: ok against the generator's intent: 3 rooms reached from the landing and back, 3
  doors linked both ways, 3 routes, 2 sight lines (the lane is seen from the apron, the workshop's inside is not),
  and the two ways tile by tile as clearances. To judge: 16 unreached tiles, the boxcar's roof (aliens may jump
  onto it; soldiers have no way up, as in the train yard), and the door leaves in the doorways.
- `mapmaker shapes check yard --quick --only P1 P5 --deck XComFracLevelActor_257 XComLevelActor_2789`: the shape
  checks the checklist asks for. P1 names the boxcar's roof (reached only by jumping aliens) and the workshop's roof
  (by its ladder): both the game's own buildings, answered.

### 10. Weight (20 seconds)

- `mapmaker sources lightest yard --apply`: nine pieces have a lighter placing of the same mesh (the tracks, the fog
  pod, the wagons); kept for the next generate. Seven donors are not weighed (their maps are not prepared): said,
  not a fault.
- `mapmaker generate yard examples\freight-yard\freight_yard.py` again, `mapmaker compile yard`.

### 11. Dusk (10 seconds)

- `mapmaker settings time yard 19:30`: the page shows "19:30, dusk", the sun low in the north-north-east, the
  fog and colour of the hour. Set after the last generate: a generate starts again from the cleared base and the
  time set before it is gone.
- `mapmaker settings show yard` confirms it.

### 12. Quick build again, then the baked build (3 minutes)

- `mapmaker build yard --quick`, `mapmaker check build yard`, `mapmaker check cover yard`, and
  `mapmaker check play yard --intent maps\yard\runs\<run>\intent.json`, where `<run>` is the run of the last
  generate (`mapmaker runs yard` lists them): the time's save is a run of its own with no intent beside it, so the
  check is told where the generator's is.
- `mapmaker check size yard`: 20.7 MB, its lightmaps the sources' (1.8 MB).
- `mapmaker build yard`: the baked build, under 2 minutes, 29.3 MB, 25 MB of it the map's own lightmaps (the
  check size answer lists them). Then `mapmaker check build yard`,
  `mapmaker check cover yard`, `mapmaker check play yard --intent maps\yard\runs\<run>\intent.json` and
  `mapmaker check size yard` again on it: all ok, as on the quick build.
- `mapmaker shots marked yard examples\freight-yard\marks.json`: the numbered list for the game, below.

## What the checks and pictures changed

- **The workshop floated a level** (the from-building prefab's test: the ladder did not climb, the roof was
  unreached): made by the generator about the office's own floor instead (step 5).
- **Two things on one tile** (the generator stopped: a tool chest on a tile the `Plan` gave the whole workshop):
  the plan no longer takes the building's tiles; it keeps the tiles before each door and window free instead, and
  takes the room's furniture as indoors (left out of the open-ground spacing lists).
- **A pod among the desk corner's cabinets** (the floors picture): moved to an open tile of the workshop.
- **Lined-up cover** (the spacing lists): drums, crates and lumber moved off shared rows and columns.
- **A bare bottom edge** (`shots sides`): the fence, the wagons on the sidings and the containers past the edges.
- **A sight line into a table** (`check play`: no floor, so no eye height): aimed at an open tile of the workshop.
- **The lane had a pallet stack in it**: taken out, so the lane is the exposed way the brief asks for; the landing
  moved three tiles right to the lane's foot so that it is also the quicker way.
- **The forklift and its load overlapped** (`check project`): a load on the forks, grouped with the forklift to
  break together, as the skill says of a load on its pallet.
- **The fences past the grid failed the cover audit**: the audit judged pieces wholly past the grid; it no longer
  does (they mark the edge and give its tiles nothing).

## The report

What was built: the project "Freight Yard" (key `yard`), checked at the revision the time was saved at, its quick
and baked builds. Chosen where the brief left room: the train yard as the base, the pier's site office as the
workshop, 30 by 30 tiles, Abduction, 19:30 for dusk. Checked: the saved project (compile, project check), the quick
build (floors and links, cover, routes and sight with the intent, the shape checks P1 and P5), both prefabs in their
own tests, the weight, and the baked build. Not checked here: anything in the game; the cover of the workshop's own
members inside the map (the audit leaves a pasted prefab's members to its test, which reads the false door errors
above). The pictures: the overview, the landing views, the two approaches, the workshop inside and from the apron.

## In the game: what to look at

The numbered marks of `mapmaker shots marked yard examples\freight-yard\marks.json`:

1. The landing: the squad stands up the map from the zone at the bottom right; the Skyranger is heard.
2. The ladder on the apron: a route up to the workshop's roof.
3. The workshop: the mouse wheel stops at its floor and its roof; its lamps are lit at dusk.
4. The fog pod site: the vapour, the rubble and the green glow show.
5. The boxcar: its crates sit on its floor; its roof is left to aliens.
6. The forklift and the drums on its forks break together.
7. The pod moved into the workshop: aliens are met on the sheltered way.
8. The floodlight posts past the edge are lit; the edge's tiles read no cover from the fence.

Also: the six Abduction pods and four Meld points stand where the generator moved them (the editor's overview draws
the base's markers at their old places; the build has them at the new ones).
