# Shapes: choosing the shape tools and reading their results

Read this when you need to know a game piece's real shape, check a built map or prefab test for leaks, flicker,
floors and cover beside drawn pieces, or place a made shape (a hull, roof, vault, curved wall, ramp or piece of high
ground that no game piece gives). The shape tools read built maps and the install's pieces offline, without the game
or the editor page; their reports are long, and most of the skill is reading them by code.

## Which tool for which question

| Question | Tool |
| --- | --- |
| What does a piece look like in section or in plan? Where are its open edges? What module do a building family's walls come in? | `mapmaker shapes kit ...` |
| How high is the map's own ground under a box, and where is its level line? What are a game ground piece's tops and faces? | `mapmaker shapes kit-land ...` |
| Does a built map or prefab test leak, flicker, show backs, have unreachable floors, cover beside nothing, roofs on two floors' lists? | `mapmaker shapes check <key>` |
| Is each piece that looks like cover giving cover on every side? | `mapmaker check cover <key>` ([cover audit](cover-audit.md)), not the shape check |

- **Read a shape, don't guess it from a box.** `kit` cuts a piece by a plane (its profile, `section`) or at a height
  (its plan, `outline`), each stretch with its material; lists its open edges (`edges`, where the game expects another
  piece) and which open edges of some pieces fit which (`sockets`); gives texels per unit of its surfaces and
  lightmap (`density`); and gives a building family's numbers (`kit`: the module its walls come in, wall top, crest,
  curves, materials, small details). A pivot, a box and a front picture only guess.
- **`kit-land heights`** reads a map's own ground under a box as heights by rays, from the install's map or from a
  built map (its collision and its drawing), with its level line; **`kit-land land`** reads a game ground piece's
  tops, faces and roughness.

## The shape check

`mapmaker shapes check <key>` runs on a quick build of the project (or on a prefab's test build) and writes a report
with a picture aimed at each finding and a sheet a list. Tell it which tops are meant as floors (a walkable roof or a
deck; the checker's `--deck` option names their actors), and that a build is unbaked when it is (its `--quick`
option), or the light checks look for lighting the quick build never made.

- **Two lists.** *Must be none:* the work is not done while one stands; fix it, or answer it in a line in the report.
  *To judge:* look at each, then fix it or answer it. Nothing in it stops a Build or a save.
- **A check that ended early or wrote no report has checked nothing.** Read the lists even when the command returns
  zero, and treat a missing report as a failure.
- **The codes:**
  - G1 leaks (rays from every room tile at head height, and toward the battle camera), G2 seen backs, G3 open edges,
    G4 seams, G5 pieces through walls, G6 flicker (faces of two pieces within half a unit in one plane), G7 facets,
    G8 bad triangles and folds.
  - P1 floors (a roof top that is a floor; floor tiles no soldier reaches, with the link that first reaches each), P2
    cover beside drawn pieces and cover beside nothing drawn (an invisible block), P3 sight and walking across a hull,
    P4 collision against the drawing, P5 floor lists (a roof on two floors' lists), P6 weight (a tall sight-blocker
    standing alone), P7 a prefab at four turns.
  - P8 to P12 made ground; T1 to T5 texture; L1 to L4 light (L1 to L3 need a baked build); F1, F5 and F6 whether a
    made thing belongs (F5 the standing-room rule below, F6 natural ground).
- **What it looks at.** On a prefab test, the prefab's pieces. On a map with its project, what the project's own
  buildings' floors list in the built map (a building is found by its floor boxes, within 2 units) and its made
  shapes, with the map's pieces near them closing them in. Every made piece (walls, floors, ground and shapes alike)
  is held to the strict rules (open edges 48 long or more, and bad triangles, must be none); a copied game piece's own
  faults are to judge, as the game has them.
- **A pasted prefab's pieces against each other are to judge.** On a map, a must-be-none finding that lies wholly
  between two or more pieces of one pasted prefab (a game building's poster flat on its own wall, a tray on its own
  table) is listed to judge, "as its prefab has it": the prefab's own check (`mapmaker shapes check --prefab <name>`)
  is where it is answered. A finding about one piece of a pasted prefab stays must be none and names that check: it
  tells whether the prefab has it on its own (a roof the prefab's own ladder reaches) or only where it is pasted.
- **On a map with no made shapes the useful parts are P1, P2 and P5, and G1, G2 and G5 on made buildings.** T, L, F
  and P8 to P12 say something only of made pieces and made ground. Run over a whole map of a thousand pieces, it gave
  some 300 must-be-none (most of them G6 between made walls and floors, and laid ground level with a base's pavement)
  and some 5,000 to judge (most G4 seams and T2 densities): read them by code, with the pictures, before fixing
  anything. A prefab test takes under half a minute.
- **P1 calls a walkable roof a roof top that is a floor** until you name it as a deck; **P2 lists tiles reading cover
  from invisible blocks**, which is meant where you placed a block.
- **P1 and P5 check each building separately.** Floor numbers in the report run across the map. When P5 lists a
  piece shared by different buildings, check its cutaway from both sides. A roof also listed on a lower floor in
  its own building still needs a fix. The offline views cut away the upper floors of the selected building.
  P1 can flag an exposed platform above the building's base. Use `--deck` only for pieces meant to be walked on.
- **Judge G1 leaks only for enclosed rooms.** On a map of open stalls, arcades, gates and walkable roofs, G1 also
  lists views into open air, which are meant. Read the leaks of enclosed ground-floor rooms, with their real openings
  and deliberate roof holes counted as closed.
- **For a P10 height report, read the name of the first thing the ray met:** a fork or a door over the ground can
  intercept the ray on an otherwise level, usable floor.
- **Answer G2 and F5 under the ground by height.** The map's wide ground planes are left out of "the map", so a back
  sunk under the ground (a ramp's buried foot) is still called seen, and a foot sunk under the grass plane reads as
  standing off.

## Game rules the checks read

- **The battle meets collision, not drawing.** A drawn face with no collision behind it is walked and seen through;
  collision with nothing drawn stops units and shots. A made shape's collision mode: `shell` makes thin pieces behind
  the surface, `given` takes boxes by hand, `land` fills ground up to its top, `none` collides with nothing.
- **See-through skins:** `seeThrough: 'field'` turns walking, cover, sight and mouse off whatever the collision mode;
  `'glass'` turns sight off.
- **The standing-room rule:** a tile has no floor where the tile over it is filled at its middle (collision within a
  box 40 by 40 round the middle, 124 to 156 over the floor's level). A vault drawn 186 over its tiles lost them all,
  because its collision's straight chords near the walls came lower than the arch. Keep low roofs, vaults and
  overhangs clear of that box over tiles soldiers stand on. A wall within 28 of a tile's middle (inside a tight
  corner) takes that tile's floor too. F5 reads it on a build.
- **A leaning or bulging inner wall takes the floor beside it.** Keep inner faces plumb up to about 160, then lean.
- **Building boxes come from the walkable tiles,** not a curved hull's bounding boxes, which take in courts and the
  ground outside (G1 leaks, floor tiles seen).
- **A made roof can stay undrawn in the game** while its collision is there (seen once on a ship made wholly of made
  shapes). Look at a made roof in the game before relying on it.
- **A made shape keeps its own lightmap** at its own density, and a skin in another map's look brings that material
  into the map.

## Made ground

For brush strokes on a flat patch use [ground paint](ground.md#paint-a-ground-patch).
Automatic colouring on a made high ground shape has its own rules.

- **A ramp that meets a level above must be steeper than 10 degrees there,** or the top it meets is not reached: a
  plain floor links a level up only to a floor facing within about 5 degrees of its own. For a long rise use a level
  causeway first, then 12 degrees (`land.ramp_along` with landings).
- **Seat a ramp flush on the crest,** its floor ending on the crest line at the top's height; a floor laid 1 over the
  top flickers. Cut the face's crest at the ramp on the ramp's own points, and end the face inside the ramp's body.
- **Crest points 16 apart or less;** where points are pruned, crease both ends of the long stretch.
- **Rough near a lip:** hold the face's top 10 units and a ramp's sides 16 at each end still, or the roughness folds
  the lip. A rough top deeper than about 6 lifts the drawn ground off its collision past P10's 4 units.
- **A one-level top is climbed onto without a ramp;** a tile whose middle meets a face steeper than about 45 degrees
  has no floor. Two-level faces need tile-aligned outlines (see [ground](ground.md#made-high-ground)).
- **The collision's lip:** land collision simplifies a two-level face's lip into a chord of about 28 degrees; a tile
  middle 1 or 2 units inside the drawn crest can stand on it, a sloped floor on the top's own level with no cover
  (P11). It is no way up.
- **Paint from the game piece's own colours,** and by the paint layer's own name.
- **What still gives made ground away:** tops blurrier and lower in contrast than the map's ground beside them; ramp
  sides as flat triangles with straight edges; a rock face stopping on a straight diagonal where a ramp starts; ten
  identical cover rocks set evenly round a rim; a neat oval rim of even height and a flat top where the game's high
  ground is angular and broken into sections. Give tops the ground's own texture at its density, roughen and dress
  ramp sides, vary rocks' donors, turns and spacing, and break outlines into angled sections of differing height and
  slope. F6 measures straight crest runs and even slopes against the game's.
- **Limits of a made shape:** a surface's cell is 24 to 48 units and holds 16,384 heights; a shape holds 64 parts, 512
  points a line, 250,000 triangles and 8,000 collision pieces. A strip along a long curve is cut into short stretches
  and into more than one shape.

## Cost of made shapes

- **Made shapes are where a build's time goes.** A map of game pieces builds in a minute; a map with a dozen large
  rough shapes took many minutes, mostly the rough parts (a rough shape of 50,000 faces takes about half a minute each
  time it is made). Use roughness only on what is seen close, a cell as coarse as the look allows, and count the faces
  before adding another shape.
- **Long rough shapes also slow the project's first opening** in the editor (the server makes their meshes as the
  project opens, about half a minute for each large top; a second opening is quick). Time the first opening and say
  it in the report.

## Making a shape

Use a made shape for geometry that joins the map's walls, floors and ground. Use a [model](models.md) to place
an asset from a file with its own textures and optional break settings.

A made shape is a record of kind `shell` on a copy of a plain game piece (its donor): numbers the Build turns into a
mesh with its own collision, lightmap and flags. A generator writes those numbers with the shape tools' libraries
(`make` for profiles, paths, lofts and plates; `fit` to carry a piece's section along its open edge, bridge or close
edges and meet a wall; `land` for ground: plateau, terraces, ramp along a path, cliff, bank, mound, roughness, paint,
meeting the map's ground and dressing) and saves it through the document:

<!-- api -->
```python
d = ctx.doc
top = land.plateau(outline, levels=2, align='tiles', grid=GRID)        # GRID: the tile corner in the shape's frame
numbers = land.record(SKINS, top.parts, collision=dict(mode='land', tolerance=land.ALIGN_COLLISION))
d.shell(GROUND_DONOR, numbers, x, y, z)                                 # checked by the compiler's rule first
```

- **The editor shows, moves, copies and groups a made shape;** Mirror and Size leave it to its script (a size is
  refused). Change its numbers and rerun the generator.
- **Check the cutaway.** Each mesh of a structure hides with the building floors its own box touches when it has
  collision. For a structure without collision, use `hides=True` on `d.shell` or `p.shell` to list it with those
  floors. Ground-role shapes stay off the lists. Verify with `mapmaker check build <key> --only floors`.
- **Pick an unscaled donor.** A sized donor with an offset mesh can put the editor's drawing beside the built piece.
- **Keep a working shape's seed stable.** A fracture or roughness seed taken from the copy serial changes when a piece
  is inserted before it; add new pieces after the established ones so tested shapes keep their seeds.
- **Before relying on a new kind of shape, test it on a prefab** (see [prefabs](prefabs.md#testing-a-prefab)), then
  in the game.
