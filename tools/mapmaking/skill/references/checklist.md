# The checks before a map is called done

Read this when a map or prefab looks finished, before the report: every line is a check, with the command that runs it
or the picture that shows it. The pages beside this one say why each matters ([buildings.md](buildings.md),
[placement.md](placement.md), [cover-audit.md](cover-audit.md), [in-the-game.md](in-the-game.md)).

- **Compiler:** no errors; read every warning kind, by code.
- **Background light and fog of war.** Read the sky light and fog colours with
  `mapmaker settings show <key>`. After a lighting bake, check an unlit route and the distant
  outline from the landing. In battle, compare unseen terrain, a scouted area after moving away
  and the same area in view. Keep those states distinct. See [light and weather](light-weather.md).
- **Wait after the dropship intro.** Compare the startup tiles in `mapmaker check build <key>`
  (`coverage.tiles.rebuildQueued`) across builds. The count covers the main map's rebuild volumes.
  Mission scripts and streamed levels can add work. On cleared maps the Build can reuse stored tiles
  inside stacked ground plates. Rebuild older packages to benefit. Check the landing routes and
  ladders in the same report. Only a timed battle can establish the actual wait.
- **Pictures:** an overview; each building roof-off at each Floors setting (every storey must show its own floor);
  each furnished room from above (one picture a room); the streets at eye height; every building from all four sides
  and corners; a kept ship or building beside the base map's own, the same camera. Look at every picture.
- **Floors and lists** on a quick build (`mapmaker check build <key>`): no large piece on two floors' lists, no piece
  inside a building's box that no floor lists, flat pieces with `hidesWithFloor`; the shape checks on the quick build
  (P1, P5, and G1, G2, G5 on made buildings); every must-be-none fixed or answered.
- **UFO command pod.** On every quick and baked variant, run `mapmaker check build <key> --json`.
  In `data.buildings`, compare each `volume` and `box` with the ship. Only the actual UFO's building
  volumes should have `ufo` set to `true`. Keep every other building, including sheds and containers,
  set to `building`. On crashed and landed missions, confirm the ship is flagged and check each
  fallback in `data.commanderPods` against a reachable interior tile. A bounding box can extend
  beyond the hull. Review `building-ufo` and `commander-outside-ufo` warnings. Rebuild older
  packages and check again before packing. See [UFO missions](missions.md#the-mission-list).
- **Overlaps:** every placed piece's box against the others, the walls, the kept base pieces and the free tiles at
  doors; every lamp and car against every piece.
- **Facing and axes:** every seat, sofa, desk, appliance and car in a top-down picture.
- **Ways through:** every door has a free tile on both sides; every room, roof, deck and landing is reached from a
  ground tile by the game's links, on the built map, after the cover is laid; stairs and ladders join the storeys they
  claim to (no `ladder-climb`). For each unreached tile ask what closes it before moving anything; a shut container's
  floor or a small case's own tile may stay unreached, floor in a room may not. A fault fixed in one place is looked
  for wherever the same piece is placed.
- **Routes with intent.** From the relevant starts, check paths both ways across levels to the declared rooms,
  objectives and exits (`mapmaker check play <key> --intent <file>`); each route's note names every climb, drop,
  ladder and door on the way by the two tiles it joins (`data.coverage.routes.ways[].links`), so a way that should
  not climb is found at its tile. Separate a missing link from geometry blocking a soldier at an opening. On the largest set of two-way links, find the tiles a single unit standing on would cut an
  approach with (articulation points), and keep a second lane where one position can shut an approach. For a terror
  map, reserve the civilians' positions and check the neighbouring destinations are still reached. A map with no
  declared rooms cannot pass a claim about every room: report coverage and missing inputs.
- **Cover and walkways.** Check the actual mesh and its use in the source map. A closed case
  can belong outdoors where a computer rack cannot. Trace each lane of a wide doorway from one
  tile inside to one tile outside in both directions. Check the next step too. Walk along both
  sides of a building to catch a dead end. A reachable room and working cover can still hide
  a blocked lane. Check ladder exits, stair landings and the view through the windows again
  after furnishing a room.
- **Ramps and stairs.** After adding or changing a flight, run `mapmaker tactical ramps <key> --json` on
  the quick build. Inspect each one-way or blocked result. Include both landings and test shots from the
  side and underneath with [the slope checks](cover-audit.md#sloping-roofs-and-ramps). Keep an existing
  clear pair, a blocked pair through solid material and direct steps both ways as regression checks.
  At each [cover position on a slope](cover-audit.md#cover-on-a-slope), check the stored shield toward
  the obstacle, the floor height, working leans and a return path after any repair.
- **Sight.** Test the named sight lines from the actual floor heights (zero on a road too), ordered pairs across both
  floors. A straight ray about 99 over the floor is a layout check only: the battle adds step-outs, range and fog, and a
  short aisle that checks well can still leave a sight line through a whole market.
- **Cover.** Run the [cover audit](cover-audit.md). Aim for four tiles between tall pieces. Stagger loose
  half cover with two clear tiles to other cover where practical. Keep deliberate groups intact. Check
  [one move at 8.0 Mobility](placement.md#laying-out-cover) between successive protected stops along the
  approaches from every landing. Keep the outer two tiles clear, high cover the lesser part and only
  genuinely indestructible objects unbreakable.
- **Corner leans:** `mapmaker check cover <key>` on a build made after the last change to geometry, and after a
  fetched project changes, for every variant and prefab test; each `corner-lean` item read with
  `mapmaker cover why <key> <i> <j> <level>`, then fixed on the user's word (its `cover-lost` items read) or reported
  as meant ([cover-audit.md](cover-audit.md#corner-leans)).
- **Wall faces:** one material round each building's outside and each room.
- **Paint detail.** Check narrow marks and texture grain in the baked build. Full builds default to
  256-pixel pages and Quick builds to 512. Both apply lossless package compression automatically.
  For finer detail run `mapmaker build <key> --no-paint-256`. Compare the same camera and lighting,
  then rerun the checks on the chosen build.
- **Weight** - Before building, use `mapmaker check size <key> --forecast` for the saved map's models and picture
  materials. The estimate excludes lighting for placements without a matching previous build. Check missing assets
  and use `mapmaker sources lightest <key>` for copied pieces. After building, `mapmaker check size <key>` measures
  the package including its lightmaps. In JSON, `folderBytes` counts the complete build on disk,
  `packageBytes` the files to install, `metadataBytes` the manifest and README, and `savedBytes`
  the extra compression saving. Before building, `data.lastBuild` in the forecast is a previous
  measurement when available. Edits can change the result. In `packedGroups`, `estimate` splits mixed blocks by overlap.
  `exclusive` counts whole blocks of one kind. `inclusive` counts every block touching it, so those
  columns overlap. Lightmap memory and uncompressed export bytes are separate from installed size.
  Asset disk estimates use standard compression on each export separately. Use
  `mapmaker asset show <id>` for models and `mapmaker asset show <id> --type material`
  for materials from pictures. Generated paint pages are measured together under `paint`.
- **Theme:** every prop, vehicle, light and sound kept or copied belongs to the place; a roof that looks worth a fight
  has ways up; nothing of the base is heard or said that does not belong.
- **After anything added past the grid:** read `landing-blocked`, `spawn-pod-places` and `spawn-meld-group` together.
  Collision None on a generated shape or model excludes it from these obstruction checks.
  Verify actual floors and genuine obstacles before changing spawns.
- **Warnings after a clear.** Check each `mission-linked` warning. The Build removes script references to actors
  it takes out. If a mission still needs an event that depended on one of them, keep that actor in place.
- **Skipped checks** are listed as skipped, with why; a tool that failed to run is a failure, never a clean check.
- **Each check of the build you mean:** every build check reads the newest build of the project as it is saved now,
  and its answer names the run, attempt, mode and revision. After any save a check answers a conflict until you
  build again; a check that answered one is no pass. `mapmaker runs <key>` shows the quick and the baked attempts
  apart. Read checkDetails in JSON for completion and skipped counts. Check every zone independently
  with a route from "landing" or target "landing:2" for the second zone alone. For each attempt: run the checks on the baked build too. An earlier attempt named with
  `--build-run` is read only while its package is still in place, and a build of an earlier save is historical,
  never a check of the map as it is.
- **If another program holds the output**, the build retries for 15 seconds. On failure report the finished
  package path from the error. The editor still lists the earlier build after a successful rollback. Keep the
  new folder for inspection and get permission before changing any editor output.
- **Report** passes separately: saved project, quick build, cover, routes and sight, baked build, in game.

## Check the save and recover local work

- A failed paste leaves an incomplete generation. Read the error in `mapmaker check project <key>`
  or `mapmaker validate <key>`. Fix the paste and generate again on the generator's own map.
- `mapmaker sources lightest <key>` weighs the current save. Recheck after editing. Mesh lookups
  follow the prepared export. Read `mapmaker needs <key>` for materials from other maps too.
- After a local write failed on a new variant or candidate, use `mapmaker recover-candidate <key>`
  on the new key. Inspect the recovered base before generating. For a stopped replacement, preview
  `mapmaker restore-replaced <key>` and use `mapmaker restore-replaced <key> --apply` only to
  restore the missing project. Preserve later edits. If the workspace record is corrupt, repair
  it or restore it from backup. Keep the maps and stores.
- A settings retry can rely on the run or the saved hash. If both writes failed, compare a separate
  candidate and retain any hand edits. Check the workspace queue before retrying an unconfirmed bake.
  If the queue cannot be read, keep its file and backup. Review the workspace Project Manager
  with the user before resetting the queue or submitting another build.
  Build progress goes to stderr.
- For a deliberate negative test use `mapmaker check play <key> --control --intent <file>`.
  Read the separate play-control report. Failures still return a failing exit code. The normal
  play result and comparison tiles stay intact.

## Review cleared maps and donors

- Restore the pieces a building lists if you want its original floors to keep cutting away after a clear.
  An explicit building deletion still takes precedence. Rebuild older saves and read the volumes from
  `mapmaker check build <key>`. A deleted van takes its cutaway with it.
- If `mapmaker needs <key>` reports an unconverted Enemy Unknown donor, use a compatible converted
  source. Preparing the same file again cannot make it lend pieces.
- Check a reported source gap by eye. A copied panel up to 12 units above a supported neighbour with
  the same original placement can be intentional. A missing stored lean remains missing for planning,
  even when the geometry suggests a clear step.
