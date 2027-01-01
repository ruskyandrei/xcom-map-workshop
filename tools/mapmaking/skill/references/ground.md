# Ground, edges, water and the backdrop

Read this when you lay ground on a cleared map, shape high ground, mark where the play area ends, make a creek or
pool, or build the scenery past the grid. Ground is what soldiers stand on and what every camera sees, so its
faults show twice: as floors and links that are wrong, and as flicker, seams and bare patches that only a build or
the game shows.

## Laying ground

- **Laid ground starts where the map's own ground is,** not at a tile line. Read the map's ground heights where you
  lay (`mapmaker shapes kit-land heights ...` on the base map or a quick build of the cleared project).
- **Overlapping ground patches need tops at least 0.6 apart.** Patches meet in hard rectangles; where two overlap
  with tops closer than that, they draw striped through each other in the game. A terrace of 44 blocks with tops
  0.02 apart flickered in rectangles wherever two overlapped.
  - Give the blocks of one terrace the fewest levels 0.6 apart such that no two overlapping blocks share one (assign
    the most constrained first), all under whatever lies on the terrace.
  - Measure what the base leaves at that height first: a large scout's ground skirts lie flat at 128.0 to 128.4, so
    a block at 128.5 flickers with them. Keep the lowest level for a block far outside the grid.
  - **Check:** the shape checks' flicker test (G6, faces of two pieces within half a unit in one plane) on a quick
    build: `mapmaker shapes check <key>` (see [shapes](shapes.md)). Run it over whole junctions: a road, tyre tracks
    and a crossing road at the same two heights showed a dark hatching in the game that the Neutral look hid. What it
    lists afterwards and is fine: a sloped surface crossing a flat one, a container's floor underside on the ground,
    faces inside a ship's own kit.
- **On a New map, choose which surface units stand on.** To replace the starter floor, leave Floor on for
  `d.ground` and cover the area where you remove the starter patch. Find it with `mapmaker inspect <key>`.
  In a generator, use `d.starter_ground(remove=True)` before drawing a replacement. On an older project with
  original plates, delete those actors individually. The build stores links for the new floor before Long War
  checks routes to the landing. Rebuild older projects to get those links.
  - For a decorative skin over original starter plates, keep the plates and set `flags={'floor': False}` on `d.ground`. Place the skin's
    top at least 2 units above the plates' drawn top (2 units) so they don't show through at a distance.
  - Run `mapmaker build <key> --quick` and `mapmaker check build <key> --only start`. Investigate
    `start-cut-off` along the replacement's edges. Quick and baked builds reconnect isolated stops on intact
    starter plates only where ordinary steps are legal both ways. A remaining warning identifies a difference
    in the routes available during the spawn check. Verify deployment separately in a fresh battle.
- **Laid ground reaches every wall.** Snow laid in rectangles left bare asphalt in strips beside buildings, and its
  edge stood over it as a ledge. Tuck a patch a few units into the wall it ends at, and look at the foot of every
  building on all four sides at ground level.
- **A raised lawn's open edge gets a bank:** a ramp a tile wide down to the lower ground (16 over 96 is 9 degrees,
  still a floor). A bare side face is dark and reads as a ledge.
- **Road paint goes where snow is laid:** the base's painted lines draw above a snow patch 2 thick and show as grey
  stripes. Delete them.
- **Lay ground a dozen tiles past every side** of the grid, and put scenery beyond the edge. Past the grid a cleared
  map shows bare ground or nothing.
- **Judge a ground look in the game, not the editor.** A dark rough look came out flat and smooth. Scorch planes and
  skid marks draw pale blue in the editor and right in the game. A quick build lights made ground with one flat light
  taken from a nearby piece that stays in place. With no suitable sample it keeps the donor's
  lighting. Use a baked build to judge colour and shadows.
- **A deck is a thin plate.** A made floor or ground patch counts as floor for the compile's checks (a landing, a
  pod place, a ladder's foot) only while it is flat, no more than 40 units thick. A quay or platform made as one block 200
  deep reads as a solid thing with no floor on it: the compile warns `landing-floor` and loses the spawn places
  over it, though the built map may still let a soldier walk there. Make the walking top a thin patch and the
  face below it a separate piece.
- **Measure floor levels on both sides of each change of material.** A garage finish from another kit left a second
  standing surface under the bank top. Compare the built floor heights and links against the levels you meant.
- **Rebuild older maps with flat plates on level boundaries or moved terrain.** A top-only plate on a
  64-unit boundary now counts on the level starting there. Check the landing's stored links after a quick
  build (`mapmaker check build <key>`) and the floor under each start (`mapmaker check play <key>`).
  Check movement in both directions across any terrain step.
- **A level piece with step-up is climbed 64 at a time:** a top at 128 needs a shelf at 64 or a ramp beside it.
- **A made ground block one storey high can be climbed onto from its side** without a ramp; nothing found stops
  it yet. Don't rely on a single-storey block to keep units off its top.
- **Count ramp stops separately from cover.** A soldier can end a move halfway down a steep slope, and the game
  works out no cover there. Compare cover on the flat tiles with comparable game maps, and include ramp tiles that
  are destinations when checking what can be reached.
- **Check the depth the player sees from the rim** of anything sunk or terraced: look at all the bends in one low
  view, number the decks, and leave room on each intermediate bench for a squad to change routes.

- **Check sculpted slopes in a baked build.** A custom rock hull with edited points, Floor on
  and a dirt physical material uses smooth shading across gentle upper faces. Steep sides
  and sharp folds keep their edges. This leaves the hull and cover rules unchanged.
  [Test each standing tile](cover-audit.md#cover-on-a-slope) even where the slope looks smooth.

## Paint the original New map ground

You can keep the original grass. On intact LWR starter planes, Quick checks the existing lightmaps
before correcting a join. If removed scenery left a shadow, Quick looks for a clear patch with
matching light on the same textures. Without a match the plane keeps its original lighting.
Use a full bake to check a new prop's shadow. Look across the join and under the prop when the
game camera fades it out.

Older LWR maps with their original planes have one map-wide target, `starter:ground`. Use
`mapmaker paint inspect <key> starter:ground --json` to see the world XY bounds, active
blocks, skipped locations and the cost of assigning the palette. Use `earth`, `grass` or `leaves` on this surface.
The brush crosses the original floor planes without adding a piece. A new assignment
changes the whole active surface to grass. It uses the GroundForest look from
`CLrgScout_Stonewall` with a 192-unit world repeat. Leave the map source and recipe alone.

This generator example runs the track across a nine-tile join on a map at least 12 tiles
across. The stroke uses world game units measured from the map's origin. For a patch,
the same numbers would be local to that piece.

```api
d = ctx.doc
road = dict(op='paint', layer='earth', size=[192, 192],
            paths=[[[d.x(6), d.y(3)], [d.x(9), d.y(2)], [d.x(11), d.y(3)]]])
review = d.paint('starter', road, assign=True, snap='off', dry_run=True)
d.paint('starter', road, assign=True, snap='off')
```

For a saved map, take the project id and copy values from the inspection above. Here
the first change assigns the palette alone and expects stock ground. Omit it if already
assigned. Alternatively, put `"assign":true` beside the first change's `stroke` to assign
and paint at once.

```changes
{"format":"mapmaker-changes","version":1,"operation":"starter-road","snap":"off",
 "project":"00000000-0000-4000-8000-000000000001",
 "copy":{"revision":1,"sha256":"0000000000000000000000000000000000000000000000000000000000000000"},
 "changes":[{"op":"paint","target":"starter:ground","was":{"assigned":false},"stroke":{"op":"assign"}},
            {"op":"paint","target":"starter:ground","stroke":{"op":"paint","layer":"earth",
             "paths":[[[-1536,-1056],[-1248,-1152],[-1056,-1056]]]}}]}
```

Run `mapmaker patch apply <key> <changes.json> --dry-run --json`. Review the diff, cost and
any skipped blocks before applying the same list without `--dry-run`. A moved, hidden or
removed plane keeps its old marks for later. New strokes exclude its missing area. Check
`mapmaker paint inspect <key> starter:ground --at -1248 -1152 --json` for red 0 at the join
in the example. Check points either side too, then rebuild and check movement.

Use `{"op":"reset"}` as the stroke to clear painted marks and keep grass. Use
`{"op":"reset","restore":true}` to remove the whole assignment and return to the stock ground.
Only maps have this field. In a prefab, paint the patches themselves.

## Paint a ground patch

Keep the selected ground look or named top material. Use a drawn patch, block or ramp under
60 degrees in a map or prefab. Find a brush with `mapmaker looks material --on paint wood --json`
or `mapmaker looks material --mine --json`. Use its returned game path or asset id and revision
as the stroke's `source`. Check the chosen material exists in that library first.
Each new source or mapping creates a layer on the same top. Erase reveals the base.

The editable New map floor is already a patch. Its default plain surface accepts picture strokes directly.
Use `mapmaker paint inspect <key> added:starter-ground --json` to read its local bounds. A generator can
pass `d.starter_ground()` to `d.paint`. For a saved map, target `added:starter-ground` in a `paint` change.
To choose a base Look, use the editor's Look row or a `made` change with `set` containing `look`
and a name from `mapmaker looks ground <words>`. If the workspace piece library has yet to be scanned,
run `mapmaker prepare` before applying the Look. A `material` change on `top` sets a specific material.

```api
d = ctx.doc
patch = d.starter_ground()
d.paint(patch, dict(op='paint', source={'game': 'TexLibrary_Floor.Materials.FloorWood_ADark'},
                    paths=[[[96, 192], [576, 192]]], size=[96, 96]))
```

For example, on an existing plot with a Workshop sand material and a game wood material,
use the following two stroke objects in successive paint changes. Substitute the actual
asset id, revision and game path. Equal diameters give a circle and equal sides give a square.

```json
[
  {"op":"paint","source":{"asset":"sand","revision":1},"shape":"ellipse","size":[288,288],
   "paths":[[[96,384],[672,384]]]},
  {"op":"paint","source":{"game":"TexLibrary_Floor.Materials.FloorWood_ADark"},
   "shape":"rectangle","size":[192,192],"hardness":1,"paths":[[[384,96],[384,672]]],
   "mapping":{"mode":"size","u":192,"v":192,"turn":0}}
]
```

Use `mapmaker paint inspect <key> added:<id> --at 384 384 --json` to check the base, layer
references, final weights and page count. Check a point outside the crossing too. The opaque
picture blend uses colour and available normals. It omits animation, transparency, glow and
shader effects. Each page normally spans up to eight tiles per axis. Beyond 256 pages the
same area uses coarser samples. Check the result in the game. Use one top per texture stroke.

The `paint` row covers the colour, normal and mask textures and materials made for baked
pages. They stay in memory during the mission. With a non-glowing Workshop picture as the
base, Build reuses the original tiling on clean areas. On small tops it can split pages to
keep the same painted detail in less space. An erased area can qualify too. Matching
normal textures can be shared even where the colours differ. A thin stroke through every
page can still cost nearly as much as a fill.

Full builds limit baked paint pages to 256 pixels per side. Check fine grain and narrow marks
up close. For the 512-pixel limit use `mapmaker build <key> --no-paint-256`. Quick builds
use 512 by default. To preview the smaller pages use `mapmaker build <key> --quick --paint-256`.
Both modes compress packages automatically. The paint limit leaves the saved strokes alone.

Use `mapmaker check size <key> --forecast --json` for the grid before reuse. Under
`data.forecast.surfacePaint`, compare `pageBytes256` at 256 pixels with `pageBytes` at 512.
Both are upper estimates for the initial paint images before sharing and package compression. The final
triangle and page counts can change. Build, then use `mapmaker check size <key> --json`
and read the `paint` row in `data.assets.assets` for measured disk and estimated memory.

### Built-in dirt and grass

`mapmaker looks ground "Ground Forest Dirt" --json` finds two looks named Ground Forest Dirt on
`grassPlanes.grassPlaneFlat`. Use `GroundForest.Materials.GroundForest_Dirt` or
`EarthElevation.Materials.GroundForest_Dirt` by full path. Their textures and original
control bytes differ. Leave the top material alone. Paint `earth`, `grass` and `leaves`
on patches, blocks and ramps under 60 degrees. Leaves enables the green control. Blue and
alpha stay unchanged. A stroke leaves floor and cover settings alone.

On a patch drawn with tile Snap, inspection may show ground version 2. Its first effective
stroke saves the same footprint and plate heights in free-form version 5. Check `upgrade` in
the dry run. Inspection, a dry run and an empty reset leave the original patch untouched.

For an 8 by 8 tile plot in a generator, choose the corner x, y and base height z by the rules above.
Use `mapmaker api paint` for the signatures.

```api
d = ctx.doc
look = ctx.sources.look('ground', 'GroundForest.Materials.GroundForest_Dirt')
plot = d.ground(look, 'patch', x, y, z, 768, 768)
road = dict(op='paint', layer='earth', size=[192, 192], hardness=0.4,
            paths=[[[384, 0], [240, 192], [384, 384], [528, 576], [384, 768]]])
estimate = d.paint(plot, road, snap='off', dry_run=True)
result = d.paint(plot, road, snap='off')
```

- Paths use local X,Y in game units. On a ramp X starts at x0 and runs by distance uphill,
  Y stays local. One point is a dab. A stroke never gains strength
  where it crosses itself. Two separate 0.5 strength strokes give 0.75. The ellipse size is
  the two full diameters. Use `"shape":"rectangle"` for full side lengths. Turn is in
  degrees. Strength and hardness run from 0 to 1. These brushes work on starter ground too.
- For an irregular edge use `"variation":{"amount":0.4,"size":48}`. For separate dabs use
  `"scatter":{"spacing":96,"jitter":0.2,"offset":0}`. The offset is the distance already
  travelled at the start of a path. Set a reproducible unsigned 32-bit `seed` (default 0).
- Snap `off` keeps fractions. With `fine` or `tile` the first point stays fixed, offsets from it
  and both sizes, variation size and scatter distances take the across step. Turn takes the angular step. Check the resolved
  stroke and the affected bounds in the result. Bounds are conservative. The saved clip defaults
  to the current patch bounds. To limit it further, supply `clip` with `bounds` [x0,y0,x1,y1].
- Fill with `{"op":"fill","layer":"grass"}`. Erase restores the original through a fill.
  Use the same paths with `"op":"erase"` and leave out layer. Use `"op":"smooth"` without a
  layer or scatter to soften earlier strokes on one surface. Sample spacing defaults to 12.
  Use `{"op":"reset"}` to remove
  every stroke while keeping the look and mapping.
- To change output detail on one already painted native or tiled patch, block or ramp,
  use `{"op":"detail","detail":"fine"}` as the stroke. Choose `coarse`, `standard` (default)
  or `fine` for a sample interval up to 96, 48 or 24 game units. A narrow mark can need
  closer samples. Check the dry run's vertex and triangle counts. Later strokes keep this choice.
  Set detail back to `standard` before switching to baked pages.

### One road across several tops

Pass a list of actors to either generator or replace `target` with
`"targets":["ref:west","ref:east"]` in a paint change. Use the first top's local frame.
Choose a rectangle of upright pieces with full shared edges and matching orientation,
look and texture mapping. A size mapping aligned to the world helps both ends match.
Check the dry run for gaps, a mismatched join or a shift at the crest of a ramp. The
whole stroke is checked before any piece changes. Each piece keeps its own clipped copy.
Smooth each top separately. On starter ground, Smooth crosses the original plane seams.

```api
mapping = dict(surfaces=dict(top=dict(mode='size', u=192, v=192, world=True)))
west = d.ground(look, 'patch', x, y, z, 384, 384, mapping=mapping)
east = d.ground(look, 'ramp', x + 384, y, z, 384, 384, z0=3, z1=291, mapping=mapping)
road = dict(op='paint', layer='earth', shape='rectangle', size=[144, 192],
            paths=[[[96, 192], [768, 192]]], seed=7, variation=dict(size=48, amount=0.3))
result = d.paint([west, east], road)
```

### Saved ground

For a **saved map**, inspect the existing patch with
`mapmaker paint inspect <key> added:<id> --at 384 384 --json`. Use the values in `data.copy`
for the project id, SHA-256 and revision below. Use the target from `mapmaker inspect <key>`
or `ref:<name>` for a ground patch made earlier in this change list.

```changes
{"format":"mapmaker-changes","version":1,"operation":"dirt-track","snap":"off",
 "project":"00000000-0000-4000-8000-000000000001",
 "copy":{"revision":1,"sha256":"0000000000000000000000000000000000000000000000000000000000000000"},
 "changes":[{"op":"paint","target":"added:00000000-0000-4000-8000-000000000002",
             "stroke":{"op":"paint","layer":"earth","size":[192,192],"hardness":0.4,
                       "paths":[[[384,0],[240,192],[384,384],[528,576],[384,768]]]}}]}
```

Review `mapmaker patch apply <key> <changes.json> --dry-run --json`. Check the diff and
`data.paint` for the bounds, stroke count and estimated geometry. Then use
`mapmaker patch apply <key> <changes.json>` on the workspace copy. Retry the identical list
after an interruption. A new operation name applies another stroke. For a saved prefab, follow
[prefab painting](prefabs.md#paint-a-prefab).

Read the centre back with `mapmaker paint inspect <key> added:<id> --at 384 384`. The path above
gives red 0 there. A clean corner on the original grass gives 255. The colour rendered by the
game also depends on the texture alpha. Check `mapmaker check project <key>` and
`mapmaker check size <key> --forecast`, then `mapmaker build <key> --quick` and
`mapmaker check build <key>`. Compare the visible stripe, margins and joins in the editor
and built map. A stored brush sample alone cannot verify how the game draws a narrow path.

## Custom ground pictures

To replace a preset layer everywhere it occurs, use `mapmaker looks material --mine --json`
for the workspace's material ids and revisions. For independent brushes on any ground look,
use [stroke sources](#paint-a-ground-patch).
The layer uses a material's pictures. The ground keeps its gameplay surface. Assign a palette
on one piece with the first stroke, or change pictures later with `{"op":"palette"}` as the
stroke and the new `palette` beside it. A change list takes `palette` beside `target`. Keep the
palette out of later strokes to reuse it. Reset clears the palette and strokes together.

- **Tiled.** Find the Rock Plateaus look with `mapmaker looks ground tiled`. Each layer keeps
  the donor's pictures unless given a `source`. Earth and leaves take colour and normal.
  Grass takes colour only. All three use the same mapping. For joins, assign the same
  pictures to each top before drawing across them.
- **Baked.** Use `mapmaker looks ground baked` for a flat GroundForest patch. List grass,
  earth and optionally leaves in that order. Each can have its own size mapping in game
  units. Snap steps the two repeats and the turn in degrees. A 768 by 768 patch needs one
  page, 256 pixels per side on a default full build and 512 on a default Quick build.
  Each patch takes up to 16 pages. Check narrow details at game distance.

For a material called `gravel` at revision 1, on separate plots in a generator, use

```api
earth = dict(id='earth', source=dict(asset='gravel', revision=1))
rock = ctx.sources.look('ground', 'RockPlateaus.Materials.RockPlateaus_Ground')
west = d.ground(rock, 'patch', x, y, z, 768, 768)
road = dict(op='paint', layer='earth', paths=[[[384, 0], [384, 768]]])
d.paint(west, road, palette=dict(mode='tiled', layers=[earth]))
forest = ctx.sources.look('ground', 'GroundForest.Materials.GroundForest_Dirt')
east = d.ground(forest, 'patch', x + 768, y, z, 768, 768)
path = dict(earth, mapping=dict(mode='size', u=192, v=240, turn=30))
d.paint(east, road, palette=dict(mode='baked', layers=[dict(id='grass'), path]))
```

Verify `data.palette`, `data.dependencies` and `data.cost` with
`mapmaker paint inspect <key> added:<id> --json`. If a material changed, review the new
revision before rebinding it. Run `mapmaker check size <key> --forecast`. The asset
estimate includes the tiled pictures. The report lists instance counts and baked page
bytes separately. Check the finished package after Build.

## Floor wear

Use `mapmaker looks slab paint --json` to find the two verified original floor looks.
Keep the donor and its top material. Use local XY over the whole unsplit floor. Inspect
an intact point outside any holes. A brush changes red only and erase exposes the underlying
floor. Smooth is unavailable on breakable sections.

- `URBCom Rest Balcony Low` wood takes layer `char`. A clean floor starts at red 255.
- `URBPier AWH Floor Sub` takes layer `clean`. Keep both dimensions at or below 1536 units.
  Original red varies by vertex. Inspect reports a weight and an unknown red value where
  the original still contributes.

```api
wood = ctx.sources.look('slab', 'URBCom Rest Balcony Low')
deck = d.slab(wood, x, y, z, 768, 768)
mark = dict(op='paint', layer='char', paths=[[[240, 192]]], size=[288, 192])
d.paint(deck, mark)
```

## Scripted high ground

A ground shell can have several plate or terrain tops at the same X,Y. Give each one
its own part, using a supported GroundForest or EarthElevation skin. Get `data.charts` with
`mapmaker paint inspect <key> added:<id> --json`. For a prefab use
`mapmaker paint inspect <name> piece:<actor> --prefab --json`. The chart id identifies a
part and its skin, both numbered from zero. After reordering the script's parts or skins,
inspect their ids again. A chart stays together when Build splits its mesh.

```api
mark = dict(op='paint', layer='earth', paths=[[[96, 96], [288, 192]]])
d.paint(hill, mark, chart='part:0:skin:0:top')
```

Use the shell's local XY after the part's own move and turn. In a change list give `chart`
beside `target`. Check `mapmaker paint inspect <key> added:<id> --chart part:0:skin:0:top --at 96 96`.
Erase reveals the skin's previous slope and edge colours. Reset clears just the named top.

## A kept ship and laid ground

- **Laid ground stops at a kept ship's glass floor.** `LSmallScout_River`'s small scout has a glass ring
  (`SScout_IntGlass`, top 65) over a pit whose floor (`SScout_IntFloor_B`, at 14) carries green lights; a ground
  patch at 67 run under the whole ship lay 2 over the glass and showed inside the ship. A patch can't have a hole:
  cut it into rectangles round the glass's own box, keeping the patch's place and changing only its numbers (its
  texture is planar, so it runs on across the cuts). Cut only what the ship's floors cover; its corner floors are
  walkway strips, not their boxes. Test every cut by casting rays down over the floor, after the page's meshes have
  finished loading.
- **Made ground stops at a kept ship's hull.** A square of snow whose corner reached under a ship lay flat under its
  glass floors and showed from above as pale triangles inside the hull.
- **A kept ship's earth reaches far and stands over the level.** A large scout's four ground skirts
  (`LSSkirtHighA` to `D`) are dark earth out to some 31 tiles from its middle, up to 12 over a terrace in places, with
  a moat by the hull. A kept piece can't be given another look, so read the skirts' heights on a grid and lay made
  snow: a ring from the hull's foot out past the terrace's inner edge, a little over the terrace's top (land
  collision, so units stand on it), and squares of snow 2.5 over the earth wherever it shows through, sunk under the
  terrace elsewhere (no collision), none inside a building's box. A made shape holds at most 8,000 collision pieces,
  so a large ring is two shapes.
- **Compare a kept ship with the bare base map:** the same camera from straight above with floor 1 picked, on the
  project and on the base map, side by side. The editor's Game look draws the skirts pale like snow; whether dark
  earth shows is told only by the numbers (the skirts' heights against the snow's tops) or by the game.
- **Moving a base piece makes it a piece of the project:** compile again and read the mission warnings (pods and
  Meld points standing in the skirts' boxes).

## Made high ground

Raised ground, ramps and cliffs that no game piece gives are made shapes of the ground role, written with the shape
tools' land library (see [shapes](shapes.md)). What made them play and look right:

- **A two-level top's lip is a way up unless tile middles stay off it.** A tile middle on a sloped lip just past the
  crest reads as a ramp floor a level lower, and the game joins a ramp tile plainly to the ground tile beside it:
  soldiers walked straight up a two-level face.
  - Build the top with its outline aligned to the tiles (`land.plateau(..., align='tiles', grid=...)`), which keeps
    every middle off the face from crest to foot, and record the shape with land collision at the aligned tolerance
    (`collision=dict(mode='land', tolerance=land.ALIGN_COLLISION)`): at the default of 12 the collision's crest
    strayed onto middles.
  - Keep the face's band narrow: a run of 16 with a lip of 4 cleared every middle; a run of 20 with a lip of 6 left
    nine.
- **Stand a one-level terrace three or more rows from a two-level top.** A soldier may climb onto the terrace (as on
  the game's own maps) but must not get from it onto the top. Stacked one-level faces can't keep middles off.
- **Ramps:** a ramp that meets a level above must be steeper than 10 degrees there, and is seated flush on the
  crest (see [shapes](shapes.md#made-ground)). Give a ramp's sides a third of the faces' roughness, or they fold where
  they meet its floor.
- **Top cover rocks take their tile's floor** (`RocksNoWalk96` on a top): the shape checks then report no floor on
  the top. Say so, or use cover that leaves the floor.
- **Keep foot and crest dressing a tile apart in plan where a face is steep.** A crest bush hanging within 150 over a
  foot bush's tile middle is warned of as a floor without standing room, though the game gives bushes no floor: dress
  the crest first and step foot pieces out from under it.
- **A long rise across a whole map** is several tops: split it at tile lines, the tops lapping 0.6 of a tile, one
  made shape a top (a shape holds 250,000 triangles). A top's two ends are buried in its neighbours: leave them out
  of the crest line the generator reads.
- **A way up is a valley that fans into the lip, not a ramp between walls.** A ramp against a straight face reads as
  a tongue with straight edges; a ramp through a square cove reads as a pale rectangle. What looked right: a
  rectangular cove in the plateau (sides on tile lines, three tiles deep, rounded corners of radius 48 and 84) with
  one surface laid over all of it, its floor climbing at about 15 degrees from a couple of tiles before the crest to
  the top's height just short of the cove's back, each side rising from the floor's edge at about 36 degrees so the
  lip fans out from head to mouth, and spurs falling from the lip outside the crest. Paint it by slope like the rise.
- **A made surface that laps another's top sinks at its outline,** or the outline shows as a dashed dark line: take
  its heights 3 under the lapped top over the last 24 units to the outline.
- **Paint by the layer's own name.** A forest snow material's middle layer is brown earth; its snow is another
  layer name. Read the paint catalogue for the material.
- **The low ground runs on under a rise** as far as its coves reach, so the face's foot never stands over nothing.
- **Nothing nearer the crest than a tile and a half.** A yard's gravel laid from the tile line hung over the face
  where the crest wandered. Check every building and patch against the crest's furthest point over its span.
- **Look at every ramp and made slope close up from its low side:** no straight-edged tongue, no rectangle or line
  where it meets the top, nothing hanging over the face. Night maps are too dark to judge a shape in the Game look:
  take the same pictures in the Neutral look.

## Mark where the play area ends

- **Open ground running on past the last tile reads wrong in play.** The game's own maps show the edge in their
  scenery: `CSmallScout_Farm` lays `WoodenFenceBoundA` (eight tiles long, 73 high, scenery) end to end on its grid's
  edge lines, with two-tile pieces where eight don't fit, and rows of `WheatPatchA` about 130 past the edge; wooded
  maps stand bushes, pines, rocks and plateau pieces within five tiles past it.
- **Lay a line of something along every edge** (fence, hedge, wall, tree line, bank) **just past the edge line**,
  open where a road leaves and at a landing that backs onto the edge, with something behind it for depth. Before
  laying, list what already stands along each edge.
- **How far past decides the edge tiles' cover.** A tile reads cover from a face up to 28 past the tile line it looks
  across, and the edge line is one. A solid fence 10 past the edge (the farm's `WoodenFenceBoundA`, as the farm lays
  it) gave every edge tile low cover; 60 past, the edge tiles read none. A see-through fence the cover sweep passes
  (the train yard's chain fence) gives none even at 10 past. So stand a solid boundary more than 28 past the edge
  (60 is enough) unless the edge tiles are meant to be cover. **Check:** `mapmaker cover map <key>` (the edge rows
  read `l` or `.`), and `mapmaker cover why <key> <i> <j> <level> --hits` on an edge tile names what each sweep meets.
- **A fence closes at its corners.** Fence pieces come 8 and 4 tiles long: a run whose length is no sum of them ends
  with a 4 lapping the piece before. Look at every corner close up.
- **A fence along a ledge** (a compound's crest) is turned piece by piece to follow the crest a little behind its
  furthest point, open at the ways up. Many fence panels come from outside their map's play area and stop no one:
  lay a Blocker along such a fence (see [cover audit](cover-audit.md#blockers-and-invisible-floors)) so units can't
  walk off the ledge through it, while it stays seen through.

## Animated water

Use a flowing water surface for creeks, rivers and other visible currents wherever it fits; snowy banks can surround
open water. Keep deliberate ice frozen (a made surface laid along the creek's curve in short stretches can carry an
ice look) and choose gentler motion for still pools. If a donor or the site prevents it, try another animated game
material and explain any surface left static.

- **Start with the bed and banks.** Give the channel depth and vary its width. A good bed is
  `GroundForest.Materials.River_RockGrassDirt` from `LSmallScout_River`, colour `00000000`, a 320-unit repeat: its
  rock detail makes the refraction visible even at night. Shape the banks so the water sits in a channel (sides
  raised by up to 20 units, lowered at crossings). A creek or path follows a curve, not a few straight pieces.
- **Give the current two surfaces.** Use `LSmallScout_River`'s `FX_Water.Stream.Flow_Thin_B` as the donor for
  `FX_Water.Stream.MI_Stream_Water_Thin_B` and `FX_Water.Stream.MI_Stream_Froth_Thin_B`. The first distorts and
  reflects the bed and surroundings; the second carries the moving froth. A matching pair of stock sheets can fit a
  straight reach; for bends or changes of width, fit both materials to the channel.
- **Make the texture follow the bend.** Sample matching points on both banks and loft strips along the channel
  between them, with U from 0.25 to 0.75 across the channel and V equal to the distance along the centre line divided
  by 1920. Keep V continuous across pieces and allow for the profile bands' inset.
- **Fit the surfaces to the site.** Start with water about 12 units over the bed and froth about one unit over the
  water; taper both into the banks. Clip them at the sides of dry bridge decks, keeping the channel aligned across
  the gap: a nearly coplanar surface flickered through a road. Give the water layers no collision, see-through
  `field`, and walking, cover, sight, floor and mouse off; keep movement and cover on the terrain, crossings and
  rocks.
- **For a pool use a flat plate or a height surface,** not concentric rings of a loft (those turned some faces
  down, which the double-sided editor preview hid and the game showed as a dark wedge). Project the water across the
  pool in one mapping with U within 0.25 to 0.75, keep the outer samples at the base height so no translucent edge
  climbs the bank, and check that every top face points up.
- **Accents, sparingly,** at rocks, bends and crossings once the current is in: the stone splash meshes
  (`FX_Water.RockSplashes`, `ASE_RiverRockSplash_SM/MD/LG`) give a stone local froth; `URB_StreetHurricane`'s
  `P_Splash_Combined_Flowing` gives about four tiles of spray along its local +X (aim it downstream). Avoid covering
  the channel with `P_Flat_Splash_Flowing`, which looks like a teal net in the game. `P_Leaves_Floating_Stream`
  travels 800 units straight along +X: keep it for straight reaches. Keep small stones (`RockC_04`) low where the
  stream is crossed; taller boulders get their own cover blocks. Splash meshes can draw as flat pale polygons in the
  editor.
- **Sound:** `LSmallScout_River`'s stream sound (`StreamFlowing`) with an inner radius of 700 and an outer of 2200,
  about every thirteen tiles; check it is heard from the play camera (see [missions](missions.md#background-sound)).
- **Only the game shows the motion.** See [in the game](in-the-game.md#the-checklist-for-the-player) for what to
  ask the player to look at.

## A backdrop of your own

What a clear keeps past the grid is often little, and it is seen at every low camera angle and through the whole
landing flight.

- **Look from all four sides,** before and after: `mapmaker shots sheet <key>` takes a picture looking out across
  each edge from over the grid, at the battle camera's angle, the whole edge and what lies past it in view (as a
  player scrolled to that edge sees it). For a low view, or one from far out as the landing flight sees it, write
  cameras of your own into the map's `marks.json` and take them with `mapmaker shots marked <key>`.
- **Check the joins from the saved opening camera and from above each corner.** A view from the road looked
  continuous where from overhead the sky showed between a yard's apron and a curved rock bank nine tiles past the
  edge. Extend pieces under their neighbours' shoulders and keep all backdrop pieces free of collision; then compare
  two builds' movement and sight to confirm the play area did not change.
- **Check the view from behind each edge.** With the cursor three to five tiles inside the edge, the battle camera
  (1256 units out, 45 degrees down) looks in from off the map, and a backdrop piece can stand between camera and
  squad: the back of a shop and a projecting sign hid a kitchen at one of the camera's turns. Keep tall shopfronts
  across a street, with low walls and lamps nearer the grid.
- **The parts, far to near** (a snow backdrop that worked):
  - long mountains on the horizon (the hive's `LongMountain_NoTrees` at scale 100, 55,000 long and 9,700 high, 23,000
    to 31,000 from the middle; its near side is its local -y);
  - a ring of snowy rock hills (the hive's `CHive_LargeRockA` to `D`; a copy keeps its source's scale, so pick the
    source by its scale, and sink it a tenth of its height) with snowy pine clusters on them (`pine_Periphery`, at
    about 0.42 of the hill's height);
  - strips of forest behind the tree line (`pine_PeripheryFire_B` is 47 tiles by 10 and not burning, whatever its
    name);
  - ground laid 96 tiles out in pieces under 100 tiles a side, a hair under the site's own.
- **Nothing long at a diagonal.** The compiler takes a piece by its box along the axes: four long mountains turned 45
  degrees each covered the whole site, and every landing zone read `landing-blocked`, every pod place and Meld group
  was lost. Keep long pieces near the axes; four of them close the horizon.
- **Read the compile's warnings after anything is added past the grid.** For a purely decorative
  model or generated shape, collision None keeps its box out of point checks. For solid scenery,
  `landing-blocked`, `spawn-pod-places` and
  `spawn-meld-group` appearing together mean one large piece's box covers the site. The Skyranger's place and flight
  are in the compile's notes (see [missions](missions.md#the-skyranger)).
- **Weight:** keep a belt of bare snowy trunks thin and let clusters make the forest (a cluster weighs a thirtieth of
  a bare trunk; see [pieces](pieces.md#always-the-lightest-instance)).
- Flags set on a plain `StaticMeshActor` are not built (`flags-unsupported` notes): harmless past the grid.
- A hill past the grid hides where a rise or a creek ends.
