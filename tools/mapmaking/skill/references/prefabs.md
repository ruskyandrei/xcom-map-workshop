# Prefabs: pasted buildings, prefabs of your own and their tests

Read this when you capture a game building as a prefab and paste it into a map, when you make a prefab of your own
(a ship, a building, an assembled vehicle to drop into any map), and when you test one on the editor's blank stage.
A paste is done by the editor page, not by the generator, so what it brings (and what it leaves behind) only shows
in the saved project after the paste.

## Pasting a game building

- **Capture a whole building:** `mapmaker prefab from-building <map> <building> "<name>"` saves everything standing in a game
  building's volume as a prefab, with its floors. `mapmaker scene buildings <map>` lists a map's buildings.
- **To put the bottom of the selection at height 0**, use
  `mapmaker prefab from-building <map> <building> "<name>" --ground-bottom`. The lowest piece or
  floor box sets the height for the entire saved copy. The editor offers the same option for a selection.
- **By default its height 0 is the building's own ground:** the level most of the map's floor tiles round it are on. The
  editor's own Save as prefab puts height 0 at the map's grid bottom, and a building on a deck a level over that (the
  pier office of `URB_PierA`) then stood a level over any ground it was pasted on, its roof unreached. Its own floor
  is not always its ground: a boxcar's floor box starts on the car's deck, most of a level over the yard. The answer
  says how far over the grid bottom the ground was (or that no floor tile was round it, leaving the grid bottom).
  Paste it at the height of the map's ground where it stands: `d.z(<that ground's level>)`, plus what laid ground
  stands over the level. `d.z(0)` is right only where the map's ground is its grid's bottom; on a base whose ground
  is two levels up (`mapmaker scene plan <map>` gives each level's z), `d.z(0)` buries the building.
  `--keep-height` keeps the editor's height 0.
- **The answer says where it stood:** the tile of its corner on the map's grid and the level of its height 0 (in
  `data.corner`, with the world point), and the paste that puts it back there on a map of the same base.
- **A capture is saved twice:** the page's Save as prefab saves it, then the command saves its building and height
  into it, so a new prefab is at revision 2 (a `--replace` adds two).
- **`--skip` takes whole mesh names in any case;** a name that leaves nothing out is warned of. The answer names each
  piece taken that stands outside the building's floor boxes (within `--pad` of them): a wide pad takes a car parked
  by the wall too.
- **Give it the cursor's floors** with `--cursor` (the building's floors stop the mouse wheel where it is pasted,
  as the editor's Buildings view sets them). A building whose floors start between the cursor's storeys (a boxcar's
  deck at 61, an office roof at 239) otherwise draws the compile's `building-cursor` warning on every paste, and in
  the prefab's own check and test.
- **The same name again:** `--replace` saves over the library's prefab of that name as its next revision (a second
  capture of a name is refused without it), and `mapmaker prefab delete "<name>"` takes one out of the workspace's
  library (a name two prefabs share is refused: name one by its id from `mapmaker prefab list`).
- **Paste it:** `mapmaker prefab paste <key> <prefab> <x> <y>` has the page paste the prefab into the saved project (as the
  editor's Place does) and records the placement; `mapmaker prefab unpaste <key> <prefab>` takes a recorded
  placement out again. The page gives pasted pieces fresh ids and puts them in a group of their own, which is right:
  a pasted building is one thing.
- **A paste must bring every piece.** A paste that leaves pieces out (an anchor missing, a donor map not prepared)
  is a failure, not a smaller building. Compare the pasted count with the prefab's, and paste a new prefab once at
  a quarter turn as well as unturned before relying on it.
- **Paste by whole tiles and levels.** Grid pieces (doors, ladders, fracturing walls and floors) keep their per-tile
  data only whole tiles and levels from their originals; a paste lifted by 2 units took 21 fracturing walls and doors
  off the grid (`off-grid` for each). The editor never rounds a paste for you: choose the offset.
- **Compile the saved project after the paste,** not only the generator's document (`mapmaker compile <key>`): what
  the page pasted is in neither the generator's compile nor its warnings.
- **A building's lights don't come with a paste.** Read its map's lights inside its boxes (`mapmaker scene near <map>
  <piece>`) and place lights where they were, or at its lamps and ceiling fittings.
- **A pasted building stands on its own ground level.** Line its floors up with this map's (some maps' levels start
  a couple of units off a whole 64), and look inside it from above with floor 1 picked
  (`mapmaker shots floors <key>`).
- **A pasted building's floor can end up under the ground you lay.** The Research Outpost's observatory keeps its
  floor piece 2 over its ground; on a terrace of snow 3 over the level it was buried and the inside showed snow. Lay
  a copy of its floor piece over the ground's top at the prefab's own offset (its top half a unit over the snow); do
  not lift the building. Give a pasted building with no floor piece of its own a made concrete patch.
- **A building's outside ladder is left behind unless `--pad` reaches it.** A ladder on an outside wall stands a tile
  outside the building's volume, so a capture with the default pad of 10 misses it and the wall shows only the
  ladder's baked shadow. A pad of about a tile (`--pad 100`) takes it, and whatever else stands against the outside
  walls: read the answer's kinds (or `--dry` first) and `--skip` the meshes that are the street's, not the
  building's. Otherwise, after pasting, list the source map's ladders (class `XComLadder`) near the building and copy
  each one that belongs to it by the paste's offset (copy location minus source location, the turn too). Check its
  ends in the compile (`ladder-new-floor`, `ladder-climb`) and its links in `mapmaker check build <key>`.
- **The map's cover audit leaves a pasted building's own members out;** they are judged in the prefab's own test
  (below). Run it once per prefab, not once per map.

## A prefab of your own

A prefab is one document in prefab space: game units, with a tile corner at ground level as its origin. Write it with
a generator, as a map is written, and rerun the generator for every change.

<!-- api -->
```python
p = ctx.prefab('Scout Bow', (6, 4))                    # a prefab of the generator's own: its name, its tiles
blister = p.copy('LSmallScout_River:<blister actor>', x, y, z, deg=45)
block = p.cover('high', bx, by, 0, 3 * 96, 96, [-12, 192])
p.group([block] + blister, together=True)              # a block breaks with the piece it stands for
p.building('Bow', [[[x0, y0, -10, x1, y1, 186]], [[x0, y0, 186, x1, y1, 460]]], kind='ufo')
p.save()                                               # into the workspace's library; ctx.paste('Scout Bow', ...) places it
```

- **Its pieces:** copies of map pieces (by map and actor, `copy`, or as a group of pieces about an anchor of their
  map, `like`), made walls and patches in a map piece's look, made shapes, lights, effects, cover blocks and
  invisible floors, buildings with floor boxes, and groups.
- **Save it through the workspace's test server.** The server checks the document whole and answers with its
  measured bounds; a document of an older schema is refused (the generator writes the current one).
- **Check a drawn piece at its edges.** The saved location is the actor pivot. A donor's mesh can start
  away from that pivot. After pasting, run `mapmaker compile <key> --json` and find the actor's
  `newBox` under `entities` in the saved compile report. Its limits are X min and max, Y min and max,
  then Z min and max. Compare the edges with the intended opening or surface before moving the pivot.
  For a mirrored mesh component, verify the result in a Quick Build.
- **Look at it in the prefab builder:** `mapmaker shots prefab <prefab>`. Hide pieces by name to look under a roof
  before the building has floors, and hide cover blocks for pictures of the look. The builder's Game look goes near
  black once a prefab has lights of its own: take its pictures in the Neutral look.
  List actors with `mapmaker drop --prefab <prefab>`. Preview [Align to > Floor](placement.md#what-holds-it-up)
  with `mapmaker drop --prefab <prefab> <actor> --dry-run`. Add `--ceiling` for **Align to > Ceiling**.
- **The builder's notes are the to-do list:** "pieces off the tile grid" and the warnings chip must both be gone.
  "Sticks out of the grid" is fine for pieces whose box dips just under the prefab's ground (deck plates 3 under, a
  door leaf's bounds 9 under), as the game's own ships have them.
- **Assemble a vehicle once and paste the prefab.** A locomotive that collides with nothing needs a high block over
  its body, an invisible floor on its roof and the engine itself in one locked group (see
  [cover audit](cover-audit.md#standing-on-vehicles-and-decks)); saved as a prefab it is pasted whole on any map.

## Paint a prefab

In a new prefab use the [ground example](ground.md#paint-a-ground-patch) with
`plot = p.ground(look, 0, 0, 0, 768, 768)` and `p.paint(plot, road, snap='off')`.
The same `palette` option takes [custom ground pictures](ground.md#custom-ground-pictures).
Use `chart` for [scripted high ground](ground.md#scripted-high-ground).
For a saved workspace prefab inspect its existing pieces so unrelated work survives.

1. List actors with `mapmaker paint inspect "<name>" --prefab --json`. Read their material zones in
   `data.materials`. To inspect a painted patch use
   `mapmaker paint inspect "<name>" piece:<actor> --prefab --at 384 384 --json`.
2. Use the same `paint` or [`material`](pieces.md#game-materials-by-name) operations as for a map. Take
   `project`, revision and SHA-256 from this prefab's `data.copy`, and use the exact `piece:<actor>` target.
3. Review `mapmaker paint apply "<name>" <changes.json> --prefab --dry-run --json`.
   Then run `mapmaker paint apply "<name>" <changes.json> --prefab` and inspect the saved pieces again.
   An unsaved edit or a different revision blocks the write. Retry with the same operation name and
   contents after a lost answer. The change stays in the workspace library.

## Testing a prefab

Run these in order, and fix before going on:

1. `mapmaker prefab check <prefab>`: what the editor's Test in game would warn of, with nothing built. A part
   reaching out of the grid's heights is listed to judge; a piece whose foot goes no more than 17 under height 0 (the
   game's walls stand 16 under their floor, a crate's box a few units) is only noted, in one line.
2. `mapmaker prefab test <prefab>`: a quick test build on the blank stage (seconds; a full bake on request). Keep
   its test id and the stage's translation (below).
3. On that build: the floor tiles and links (which tiles are taken, whether every floor tile is reached by the game's
   links, and the links across walls, doors and energy fields), with `mapmaker check build --prefab <prefab>`.
4. The cover audit on the same build, `mapmaker check cover --prefab <prefab>` (see [cover audit](cover-audit.md)): a prefab's
   own props are judged here.
5. The shape checks on the test, `mapmaker shapes check --prefab <prefab>` (see [shapes](shapes.md)).
6. A paste into a scratch project, unturned and at a quarter turn: every piece must come across.
7. The game: the user's **Test in game** in the builder (see [in the game](in-the-game.md)).

**Test-stage coordinates.** The stage puts the prefab's corner at the translation the test reports, with the ground
at world z 0 (a soldier stands at about z 67). A place in a test's reports is the stage map's, in game units: the
prefab's own place plus the translation, so take the translation away for the prefab's own (a translation of
(-1920, -1056, 0) puts the prefab's (768, 864, 16) at the stage's (-1152, -192, 16)). Tile numbers count from the
stage's corner: the test names the stage's tile of the prefab's tile (0, 0), such as (2, 3), and the stage's tile
(10, 7) is then the prefab's (8, 4). The test, `check build --prefab` and `check cover --prefab` each say both in a
note (`stage`).

## Ships and alien structures

- **A roof must stand clear of the rooms' floor box to cut away.** A piece is listed on every floor whose box it
  touches with its bottom more than 20 under the box's top, and a piece listed on two floors never hides. So a hull
  shell that reaches the ground (the abductor's nose, the small scout's one-piece roof) can't be a prefab's roof:
  take roof pieces that start at the walls' top, and split the floors just over the door frames' tops (rooms -10 to
  204 and roof 204 to 460, for walls 190 high). Leave the court of a horseshoe out of the boxes (three boxes a floor)
  so the roofs stay on while the cursor is in it.
- **The abductor's hull kit** (teal, on a 3-tile module, a storey of 192 with its pieces at 193): deck plates
  `AbductorWalkPlateCrnSquareA` (6 by 6, top at the pivot), walls 190 high, roof edges `AbductorRoofAngleAlt` (6 long,
  3 deep, outside toward -y at no turn, pivot on the inner line at the wall's top) and `AbductorRoofAngleCorner` (3 by
  3, outside toward -x and -y). Two edges back to back are a barrel vault six tiles wide, two corners its hipped end;
  at an inside corner run both edges on through the square (the higher hides the lower, the crease is the valley).
  The kit has no straight edge 3 long: plan runs in sixes between corners of three.
- **Fracturing hull walls keep their originals' offsets:** the abductor's hull wall (`AbductorExtWallStrx6`) stands
  one unit outside its tile line, its thin wall (`AbductorExtAltWallStrx3`) twelve to one side and one along. A thin
  wall twelve off its line takes the row of tiles it reaches into (21 units): draw its body back onto the line with
  the wall's own across numbers, the record staying where the grid wants it.
- **One-tile energy doors:** `AlienDoor_1Wide_ANIM` with `AlienDoor_Ext1WideFrame`, copied from a pair standing the
  way the wall runs (`LAbductor_FarmOutskirts` has both), a level under the walls' base.
- **The game has no energy field for a straight opening; its energy doors are the upright ones.** The fields are
  shells made for one ship: `SupplyCrateEnergy` is a quarter barrel seven tiles long that leans a tile and a half;
  `SSEnergyFieldA` is a band of the small scout's dome on a circle of 1010. A copy can't be flattened (a size
  stretches the curve but never straightens it). What fits a six-tile opening is the supply ship's three-tile energy
  door with its frame (`AlienDoor_3Wide_ANIM`, `AlienDoor_Ext3WideFrame`), two side by side, frames meeting in the
  middle; its original stands one unit past its tile's middle and the copy must too. A closed door hides what is
  behind it, where a field does not: say so when offering it. Before a piece goes into an opening, compare its box
  and shape with the opening and with what stands behind the walls at both ends.
- **A field looks right only in the section made for it: take the section whole.** The small scout's corner in
  `LSmallScout_River` is nine pieces about the field's own middle: the field, its cap, its lit sill, two blisters with
  their linings, the inner wall with its portal and the column. Alone it reads as a finished bow window.
  - As the map has it, it is a rounded outside corner: its ends lie on tile lines and straight walls carry on from
    both, tangent.
  - Turned an eighth, it is a bow front 13.3 tiles from tip to tip that bulges 2.2 tiles: it needs an opening of 12
    or 13 (in 12 each tip comes 44 through the side wall; a pilaster in the wall's look stands over it inside). Stand
    the circle's middle so the blisters' inner corners (6.26 tiles from it) lie on the wall line behind. None of its
    pieces fractures, so the eighth turn is allowed.
  - The blisters are hollow, walked in and open on top: the scout's dome closes them and can't be used on another
    ship. Flat deck plates 3 by 3 (`AbductorWalkPlateSngl`) at 190 behind the rim close them; keep each half a tile
    inside the shell's outer face and slide them under the roof edge behind. Give the bow boxes of its own on each
    building floor, split under the plates (186), or the plates hide with no floor.
  - Cover at an eighth turn reads none on the tiles before the blisters: a high block on the row of tiles each
    shell fills, grouped with its blister, breaking together.
- **A console 214 wide centred on a tile line takes four tiles; on a tile's middle, three,** as the small scout has
  it.
- **Loot comes with what belongs to it.** The power core with `P_Power_Core_Persistent`, its hum
  (`UFOPowerSourceCue`) and green lights; a copied core gave no cover on two of its sides, so give it a cover block
  where it should give cover. A flight computer (`AlienNav_CollectableA`) in its console (`AlienNavComputerA_Small`, the
  computer 128 in front of the console's pivot) with `P_Alien_Hologram_Nav`, the nav hum and a warm light.
- **Effects that start off and wait for a script never play as copies** (`effect-starts-off`): the small scout's
  interference holograms are such. Leave them out.
- **The one alien ground look draws pink in the editor** (`UFOIndustrialTileComboGREEN`): it cannot be judged there.

## Ladders in a prefab

A prefab's ladders follow the same rules as a map's (see [buildings](buildings.md#ladders-and-drain-pipes)). An
invisible ladder is a piece of the prefab like any other; group it with what it climbs onto.

## A prefab of the user's library, and putting one into it

After reimporting a source map, run `mapmaker prefab list --editor --json` for the editor or
`mapmaker prefab list --json` for the workspace. Each prefab's `missingMaps` lists source packages unavailable
from that game and its imports. An empty list means all named packages are present. A missing or null field
means availability is unknown. This check works before the All maps scan finishes and does not check individual pieces.

The two go opposite ways. `mapmaker prefab fetch <id> --editor <url>` takes one of the user's prefabs into the
workspace (it only reads their editor; `mapmaker prefab list --editor <url>` lists their library), after which it is
pasted by its name like any prefab of the workspace: by a generator (`ctx.paste`) on a map made here, by a change
list's `paste` operation on a map fetched from or published to the user's editor, which no generator runs over
([editing-a-project.md](editing-a-project.md)). `mapmaker prefab import <prefab> --editor <url>` sends
one of the workspace's to the user's library, on their word; one that places a model of the workspace's assets
(`p.model`, [models.md](models.md)) is refused (`assets-not-in-library`) until the user's library holds that model,
naming `mapmaker asset import <id> --editor --proposal` for it ([models.md](models.md#giving-a-model-to-the-users-library)),
and a model lists no map among a prefab's donors. A prefab made in the workspace stays there until the user
asks for it to be published. How both work safely is in [published-projects.md](published-projects.md).

A prefab also travels as a file the user imports themselves: `mapmaker prefab export <prefab> --with-assets` writes
the prefab, models and materials from pictures as one ZIP, even for a prefab with only a painted surface.
Check `left-out` for missing assets. Without `--with-assets` the JSON references assets by ID and the recipient
needs them in their own library. Use `mapmaker asset import <bundle.zip> --preview` to check an incoming
bundle, then omit `--preview` to import it ([models.md](models.md#single-assets-prefabs-and-zip-imports)).
