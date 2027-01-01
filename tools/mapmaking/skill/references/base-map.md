# Choosing the base map

Read this when you choose a new project's starting layout. For a project based on a game map, the base
decides the sky, the far scenery, the sun or moon, the fog, the background sound, the landing intro and the missions
before a single piece is placed. Choosing well saves relighting, rebuilding a backdrop and fighting leftovers.

## Starting on flat ground

**New map** starts with one editable ground patch, the Bar's night sky, one editable landing zone,
six soldier starts and one Abduction mission. The [Skyranger](missions.md#the-skyranger) flies to
the landing by default. Adjust the backdrop in [Sun, moon and sky](light-weather.md#time-of-day-fog-and-colour):
a day needs the sky changed too, `mapmaker settings time <key> 13:00 --sky follow`.
Preparing an older starter adds the landing to its working copy and keeps the saved source unchanged.
Check the six starts and evacuation area against existing scenery before building again.
Abduction is the initial mission. Check all selected mission records under Additional.
A direct battle skips campaign selection.
To check rotation, keep the build installed and look for its family in the game's map selection
log. Keep installation and game tests under the user's control.

1. Check an unused workspace key and the local files without writing anything with
   `mapmaker blank "Pier 7" --key pier --size 47 53 14 --ground flat --mission Abduction --preview --json`.
   Width and depth take whole tiles from 5 to 256. At least one side must be 8 or longer to fit
   the squad and evacuation area. Choose 3 to 30 levels. The default is 54 by 54 by 12. Read
   the preview warnings before creating a small, wide or tall grid.
2. Create it with `mapmaker blank "Pier 7" --key pier --size 47 53 14`. After an interruption repeat
   the same command. The starter is kept in `maps/pier/base.json` for later generations.
3. Use `mapmaker settings show pier --json` and `mapmaker inspect pier` to check the grid, mission,
   floor and identity. The patch starts plain. Paint it directly with local XY, give it a Look, or delete it
   before laying your own [ground](ground.md#laying-ground). Check any replaced floor for gaps, collision and
   accessible starts. Use `mapmaker compile pier`,
   `mapmaker build pier --quick` and `mapmaker check build pier`.
4. A New map starts silent. To add [background sound](missions.md#background-sound), try
   `mapmaker settings sound pier Forest --volume 60`. Use `mapmaker settings sound pier --none` to remove it.
   The starter's alien pod and points are not the level's to move (`move_base` on
   them is left out of the build: `spawn-unlisted`, `spawn-view-only`). For Long War, keep some of the grid 29 tiles
   or more from the landing's middle, where its pods may stand (the preview warns of a grid too small; the compile's
   `stage-small` of a resized one).
5. For a fetched starter, check `mapmaker needs <key> --json`. The recipe requires matching local game
   files, including the blank level and Bar. Restore it with `mapmaker prepare --blank <key> --no-library`
   and check the needs again. For older starters this can take up to three builds. The editor tries
   earlier boundary and compression settings only to reproduce the exact source. Playable builds
   retain the current boundary fix. With `--json`, check `starterBuild.method`, `attempts` and `seconds`.
   On `blank-digest`, keep the saved digest and restore the matching local starter package and
   its original `map.json` from this installation. Never copy the generated package from another
   installation. If an input differs, report the file and keep the original document.

### Resize and change missions

Keep the saved starting recipe. In the editor use Map grid and Missions. In a generator set
`stage` before placing pieces so that `d.dimensions` reflects the new size. The starter patch keeps its dimensions.
After growing the grid, resize the patch by hand or add ground to the new area. If you supply the entire floor,
use `d.starter_ground(remove=True)` and set `ground` to `False` in `stage` when changing the grid. This example shrinks
the play area without clearing it and adds Terror. For Terror alone omit the first entry.

<!-- api -->
```python
def generate(ctx):
    d = ctx.doc
    d.set('stage', {'grid': [39, 49, 11]})
    d.set('missions', [{'record': 0}, {'kind': 'TerrorSite'}])
```

Run `mapmaker compile pier` and check for pieces or landing zones outside the new grid.
The origin and placed objects stay where they were. Rebuild with `mapmaker build pier --quick`
to update the playable bounds. If a resized New map built with 0.11.0 shows reachable tiles
that reject moves or kill units, rebuild the saved project with a fixed editor. Keep its starter.
For a playtest, check movement across the old edge on continuous ground inside the new grid.
For missing red boundary stripes, rebuild the saved map. Run
`mapmaker check build pier --only start --json` and read `data.coverage.tiles.border`.
Compare `keptByLayer` with `perLayer` on the floor and the layer just above it.
`interior` should be zero. The main map's queue can still touch special tiles
such as ladder endpoints. Mission scripts and streamed levels can rebuild more
tiles. In a battle, point at the last walkable tile, look for red stripes and
check movement to cover and back. A saved battle keeps its previous tile data.
Check the [mission requirements](missions.md)
before adding EXALT, UFO or Council bomb missions.

## Choosing a game identity

An ordinary project starts as a variant. Clear map preserves its choice. Setting an independent family
keeps the saved layout and source references. New map always has an independent family.

- Use `mapmaker settings identity <key> --independent --preview --json` to see each proposed mission
  record and any blockers. The editor generates mission names automatically from the output name and
  mission type. Check the names before replacing a published build. Campaign saves may use the previous
  names. Unsupported missions block Build. Resolve them before packaging.
- Apply in the workspace with `mapmaker settings identity <key> --independent`.
  `--borrow-picture` and `--include-minimods` opt into the source
  picture fallback and matching rules in the build notes. Use `--no-borrow-picture` and `--no-include-minimods`
  to turn them off. Omitted settings keep their previous values. Independent uses Additional distribution.
- For LWR, preview the squad screen's Area of Operations with
  `mapmaker settings identity pier --loadout-area railway --preview`. Check each name ends in `|8`.
  Use `mapmaker settings identity pier --loadout-area railway` to apply to all missions. The map picture
  stays the same. See `mapmaker settings identity --help` for all ten choices. Omit the flag to keep
  the setting or use `mapmaker settings identity pier --loadout-area default` to restore per-mission text.
  In generators, `loadoutArea` takes a number from 0 to 9. Zero means Commercial District. Clear with None.
- To return an ordinary map to its original naming policy, use `mapmaker settings identity <key> --variant`.
  Check `mapmaker settings show <key> --json` afterwards. On a generator map the setting survives generation.
  On a fetched map only the working copy changes. Follow the [handoff steps](published-projects.md) for
  any write to the user's editor. Review the final names again if the receiving editor allocates a new one.
- If a command reports an older schema, run `mapmaker upgrade <key>` and inspect its migration report.
  A generator's starter is upgraded separately from the generated layout. A fetched project's working
  copy stays local until a reviewed transfer.

A generator normally keeps the choice in the starter. Only if the generator should replace that
choice on every run, supply the complete setting through `mapmaker api d.set`.

<!-- api -->
```python
d.set('mapIdentity', {'mode': 'independent'})
```

## What a clear keeps

The editor's Clear map (which `mapmaker new <map> "<name>"` runs headless, with an optional grid size
`[w h levels]`) takes out the parts you tick: pieces, lights, effects, triggers and Long War's patch levels. It keeps:

- whatever stands **outside the play area** when "keep the outside" is ticked for that part: the backdrop, far
  hills, buildings past the grid, their effects and sounds;
- the map's **sun or moon, sky light, fog and colour grade** and its **sky dome**;
- the map's **background sound** bed;
- its **landing intro** (the Skyranger's flights) and its **mission records**;
- **water that is not a piece** (a water plane baked into the level), and some wires (below).

So pick the base for those things first, and for the layout second:

- **Take a base whose time of day, sky and surroundings already fit.** A night office block came from
  `URB_OfficePaper`, a night map ringed by lit brick buildings with a city bed of wind and traffic: nothing had to
  be relit. Changing a day map into night is possible (see [light and weather](light-weather.md)), but the far
  scenery keeps its baked light.
- **Read the base's fog, not only its sun.** A day map can still read as dusk: `URB_OfficePaper_EWI` has a warm
  afternoon sun under a thick dark blue fog (density 0.05). Look at the base scene's atmosphere before choosing,
  and plan the fog you will set (a thin pale haze of about 0.012 turned that map into day).
- **Mind story maps.** The alien base, the hive, the Temple Ship and the Meld tutorial run scripts of their own.
  To keep a story mission, begin with its layout intact and check each trigger against the new rooms.
  See [Alien Base Assault](missions.md#alien-base-assault). For an unrelated mission prefer a base without
  a story script. Clearing triggers takes sight points and touch volumes, but some events can remain.
  Check for voice lines and unexpected spawns [in the game](in-the-game.md).
- **Prepare the base and every donor map before working with them.** `mapmaker prepare <map>` makes sure the map
  has a current export and the piece library knows it. Opening a map whose export is out of date re-exports it
  first, one map at a time; pictures taken meanwhile show the export dialog instead of the map.

## The grid

- **The grid's corner and its bottom never move.** New maps and cleared projects resize only at the far
  sides (across, deep and up). Plan the layout so that the room you need lies toward the far sides.
  Shrinking preserves placed objects. Move pieces or landing zones that end up beyond the new bounds.
- **Tiles are 96 units, levels 64.** A storey of the game's buildings is 192 (three levels). The editor places by
  the grid's `origin`; the game counts tiles from a corner one unit lower on every axis (see
  [buildings](buildings.md#heights-and-the-grid)).
- **The clear takes the base's whole old play area, its ground pieces too, not only the new grid.** A grid smaller
  than the map's own leaves the rest of the old play area bare (or showing nothing) past the new grid's far sides: lay
  ground there and mark the edge (see [ground](ground.md#laying-ground) and
  [where the play area ends](ground.md#mark-where-the-play-area-ends)), or keep the map's own grid.
  - **Check:** `mapmaker scene left <key>` says how large the cleared play area is beside the grid, and the stretches
    of it past the grid that the clear left bare.
- **Start a base over under the same key** (another base map, another grid) with
  `mapmaker new <map> "<name>" --key <key> --replace`: a new cleared project that the map then names, its
  generator, sources, marks and runs kept. The old project, the workspace's own draft, is moved out of the
  workspace's store with its builds into a run of the map (`replaced/` in the run the answer names), never deleted, so
  the new project takes its map names and builds and publishes under them. Where a page keeps unsaved changes of the
  old project it stays in the store with its names, and the answer warns of it. Check that the generator's tiles
  still fit the new grid.
- **Leave room above the highest walkable roof and remove unused levels.** Large grids can exhaust
  memory before turn one. LWR reached battle at 86 x 80 x 20 and 128 x 128 x 8. Both failed one level
  higher. The exact limit is unknown, and smaller grids can still fail. Both game settings show this
  advice. Check `mapmaker blank Trial --size 128 128 9 --preview --json` for `blank-grid` and
  `mapmaker compile <key> --json` for `stage-levels-tall` from 21 levels or `stage-grid-volume` on
  shorter grids from 144,480 cells (width x depth x levels). The warning leaves the size unchanged.
  Ask the map maker to try a Quick Build in battle before adding detail.

## Keeping parts of the base

- **Keep the base's hardscape where it fits** instead of laying new ground: asphalt, pavements, road paint, kerbs,
  lamp posts with their lights, parked cars and benches. Kept pieces keep their baked light and their own floors.
  In the generator, use [restore_base](#restore-selected-ground-after-a-clear) for the pieces you keep; a
  car stays or goes whole, with its glass and parts.
  - **Check:** `mapmaker scene plan <map>` prints the base's ground as a tile plan (asphalt, pavement, paint, lamps,
    cars, fences) so you can choose what a clear should keep.
- **What stays is judged like anything placed.** Two lorry trailers left at an office block, or a garage's tow
  trucks left in a mall's car park, read as wrong for the new place. A base car stays only if it could belong to
  the new place; otherwise put ordinary saloons and an SUV in the bays (see [placement](placement.md#vehicles)).
- **Green scenery just outside the grid stays after a clear.** Trees, shrubs and grass a few tiles past the edge
  are outside the play area and survive "keep the outside". On a snow map delete them by name, or they show green
  at every low camera angle.
- **To keep a building after Clear map**, restore its original pieces. The Build keeps surviving floor
  groups without a box edit. Leave the [original building](buildings.md#the-maps-own-buildings) in place
  and check the volumes with `mapmaker check build <key>`.
- **A base van can own a building volume.** A van the clear leaves (or deletes) can carry a building of its own;
  the compiler warns `building-overlap` against it and the Build drops it with the van. Read the built map's
  buildings in `mapmaker check build <key>` to see that it is gone.

## Leftovers to look for after a clear

Run these on the first saved project of the cleared base, before writing the generator:

- **Effects and sounds past the grid.** Every emitter, ambient sound and lens flare outside the play area stays,
  and some are heard: animal effects carry their own sound (a seagull flight screeches, crows caw). Two seagull
  flights just past the east edge screeched over a snow town for a whole battle.
  - **Check:** `mapmaker scene left <key>` lists every base effect, sound and flare a build of the cleared project
    still holds, with how far outside each stands, and the base's trigger and sight point counts. Delete what does
    not belong in the generator with `d.delete_base('<actor>')`, by the short name `scene left --json` or
    `mapmaker scene pieces <map> --each` gives (it writes the record the editor's Delete writes, `{target, deleted:
    true}`, and takes a car's glass and doors with its body), or with `mapmaker patch delete-base <key> <actor>` on a
    saved project. `mapmaker scene left <key>` no longer lists it after the next generation.

    <!-- api -->
    ```python
    for actor in ('XComLevelActor_301', 'XComLevelActor_302', 'Emitter_14'):     # the base's footings and gulls
        ctx.doc.delete_base(actor)
    ```
- **Effects the map's script names.** Read each `mission-linked` warning. Removing an effect clears the script's
  references to it when you build. Moving an effect in place keeps its links. A trigger volume may still stand
  at the old ground height. Check that the trigger still reaches the intended area after reshaping the ground.
- **Wires.** Overhead lines on some maps (the train yard's) are separate cable and cable-point actors the editor
  does not draw. A clear of pieces takes them, but outside scenery keeps a span that misses the play area entirely.
  When you rebuild all the surroundings, clear the pieces part fully. Check the quick build's actors for cables whose
  poles were cleared, and look at the edges from the battle camera.
- **Water that is not a piece** stays after a clear. Cover it with ground, use it, or pick another base.
- **Long War's hidden cover blocks.** Some patch levels back map pieces with invisible cover blocks (the Bar's
  dumpsters and vans). When the project deletes or moves every piece a block stands in, the Build takes that block
  out of its copy of the patch. A moved piece does not take its block along (it gives what its own collision gives),
  and a copy of a backed piece gets none. The piece panel's chip **Long War cover block** marks a backed piece. A
  clear of pieces streams none of Long War's patch levels at all.

## A kept UFO

A landed or crashed UFO of the base is often the reason to choose it. It comes with ground and cover of its own.

- **Give a kept ship room: eight tiles or more of open ground** between its hull and any building. Buildings three
  to five tiles from a large scout's hull read as packed in. Grow the grid rather than squeeze; since the corner
  cannot move, the room comes from moving your own buildings and growing toward the far sides.
- **Low cover round a ship goes in a few groups,** for example snow drifts with a rock or a log, each group its own
  shape. An even ring of cover reads as scattered.
- **A kept ship's earth reaches far.** A large scout's ground skirts are dark earth out to some 30 tiles from its
  middle, up to 12 units over the surrounding level in places. A kept piece cannot be given another look, so lay made
  ground over the skirts where they show (see [ground](ground.md#a-kept-ship-and-laid-ground)).
- **Diagonal cover of a kept ship is lost when the tiles around it are rebuilt.** Mark it again in the Diagonal
  cover view (see [cover audit](cover-audit.md#diagonal-cover)).
- Keep the Skyranger's landing and the ship's own landing records consistent with your new layout (see
  [missions](missions.md)).

## Clearing only part of a map

To reshape one part of a map and keep the rest as the game made it (high ground on one side of a forest map, for
example):

1. Clear the whole map with `mapmaker new <map> "<name>"`, then take back, in the generator, every deletion of a
   piece outside the part you rework (a rule by box).
2. Leave `cleared`, `landingZones` and `missions` out of the generated document. A `cleared.pieces` mark makes the
   Build take building volumes, decals and other hidden actors out over the whole play area, not just your part.
3. Never clear a backdrop-sized piece (far mountain rings, cliff pieces that run past the grid).
4. Remove the diagonal cover marks of pieces that went, and move any pod or Meld point that stood where the new
   shape goes (their path nodes stay where they were).
5. Read the cleared ground's heights off a quick build without the new shape before fitting to it (see
   [shapes](shapes.md)).

## Make the backdrop anew when the base's does not fit

A base's cliffs and green tree clusters past the grid can be deleted when you lay a backdrop of your own (a snow
map on a green forest base, for example). Keep the far mountain ring and the sky. See
[ground](ground.md#a-backdrop-of-your-own) for what to lay instead.

## Restore selected ground after a clear

Look up the original actor with `mapmaker scene pieces <map> --each`. In the generator, call
`ctx.doc.restore_base('XComLevelActor_80')` with that actor's name. It removes just the deletion
and restores the original pose. For an assembly core, deleted members come back together. Call it
before placing new pieces. Check `mapmaker scene left <key>` and the top picture for duplicates.
