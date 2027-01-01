---
name: map-making
description: Make a new XCOM map for XCOM Map Workshop from an idea (a place, a mission, a mood), or rework one - choose a base map, clear it, write a generator, check it offline, build it and hand it over as a project the user can edit. Use when asked to create, generate, design, lay out, dress or rework a map or a prefab, to fix how one looks or plays, or to audit its cover.
---

# Making a map

A map made here is an editor project written by a generator: a cleared game map (the base) plus the records your
generator adds. You write the generator, the `mapmaker` command runs it, checks the result and builds it, and the user
gets a project they can open, edit and play. Keep the generator: a later change is an edit and a rerun, until the
project is the user's ([published-projects.md](references/published-projects.md)).

Run commands from the workspace folder as `.\mapmaker.cmd <command>` in PowerShell or
`bash ./mapmaker.sh <command>` in Git Bash (written `mapmaker <command>` below).
`mapmaker --help` lists them, `mapmaker <command> --help` explains one, and `--json` gives any result as one object.
A result ends with what to do next. An exit code of 0 is a pass, 1 a failed check, 2 a wrong command, 3 a conflict
(something changed under you: read, don't force), 4 a thing this computer lacks.

The commands share the workspace's test server. Start it once when you begin, `mapmaker server start`, and stop it
when you are done, `mapmaker server stop`: without it each command starts and stops one for itself, which works
and is slower. Commands that only read (`maps`, `library`, `looks`, `scene`, `sources resolve`) may run side by
side. Run one at a time the commands that change or build a map (`generate`, `settings`, `prefab`, `build`), and
take its pictures and run its checks after the build they are of has ended.

## Three places, and which one you are in

- **The workspace** (this folder): its own maps, prefabs, assets, builds and test server. Everything you make and try
  lives here. Nothing here can reach the user's editor or game.
- **The user's editor**: their projects, prefabs, assets and imported maps. Only `fetch`, `fetch-map`, `projects`,
  `project-folder`, `publish`, `put`, `recover`, `needs --editor`, `prefab list --editor`, `prefab fetch`,
  `prefab import`, `prefab recover`, `asset list --editor`, `asset fetch`, `asset import --editor` and
  `asset recover --editor` talk to it. Of those, `fetch`, `fetch-map`, `projects`, `needs --editor`,
  `prefab list --editor`, `prefab fetch`, `asset list --editor` and `asset fetch` only read there, copying what they
  take (if anything) into the workspace. The others write only with `--apply`. Use it only with the user's permission
  for that map, prefab, model or change to project folders.
- **The game**: only the user plays it. A check in the workspace is not a check in the game; say which you did.

## Before the first map

Outside a workspace, run `mapmaker init [<folder>]` with the editor's own `mapmaker.cmd` to make or find one.
Read its `AGENTS.md` and this skill there, then work from that workspace.

1. Run `mapmaker doctor` first. It checks Python loopback and the selected WebGL2 browser's access to a local page separately. The tools try installed
   Edge, Chrome, Brave, Chromium, Vivaldi and Opera, then local Playwright Chromium, Firefox and WebKit builds.
   Regular Firefox and Safari installations cannot drive the agent page. No browser is downloaded.
   To select one, set `XCOM_MAP_BROWSER` to its name or a Chromium browser's absolute executable path in this
   session. Clear the variable to restore automatic choice. Run the doctor again after a change.
   Without a browser you can still fetch, inspect, edit and build an existing project. Use
   `mapmaker review <key> --no-pictures` for text. Report missing visual checks. New maps, prefab pastes,
   extracting buildings as prefabs, floor and ceiling alignment, time changes, upgrades and pictures need a browser.
   If the doctor mentions a sandbox, check permissions before reinstalling anything.
2. Read `LESSONS.md` in the workspace: what earlier maps here taught.
3. Read the worked example, `examples/freight-yard` in the workspace: a brief, its generator and the commands it was
   made with. Run it once on a new workspace if a first map seems long; it takes a few minutes.

## Decide what is open, and go

Choose the base map, size, buildings and mood yourself where the brief leaves them open, and say in the report what
you chose and why. Ask only what you cannot choose: which of two readings of the brief is meant, or a word to publish.

## The order of work

1. **Study.** Use `mapmaker maps --contains dock --contains truck` to find both kinds of piece before exporting
   candidates. The first library scan takes time. For editor projects use
   `mapmaker projects --editor --filter yard` and choose the exact ID if names repeat.
   To organise the editor's files, preview `mapmaker project-folder move <id> --to Yard --editor`.
   See [project folders](references/published-projects.md#project-folders) for creating folders, permission and verification.
   `mapmaker maps <words>` finds game maps; `mapmaker prepare <map>` makes one readable; then
   `mapmaker scene pieces <map>`, `mapmaker scene buildings <map>`, `mapmaker scene plan <map>` and
   `mapmaker shots map <map>` show what the game itself does with such a place ([pieces.md](references/pieces.md)).
2. **Choose a starting layout** in [base-map.md](references/base-map.md).
   Use `mapmaker new <map> "<name>" --key <key>` to clear an existing map. The key names the map's folder,
   `maps/<key>`. `mapmaker scene left <key>` shows what the clear kept. For a flat starter,
   preview `mapmaker blank "Pier 7" --key pier --size 47 53 14 --preview`. Change the grid and
   missions later in the generator. On an existing project,
   `mapmaker settings identity <key> --independent --preview` shows the proposed family and automatic mission names.
   For LWR loadout text use `mapmaker settings identity <key> --loadout-area railway --preview`.
   Check [mission requirements](references/missions.md) before adding a UFO, bomb or EXALT mission.
   When moving a set piece in a retained mission, inspect its [script cues](references/missions.md#base-script-cues)
   with `mapmaker cues <key> --json`. Keep the original triggers. Move each linked cue by the same offset.
3. **Find the pieces** you will place with `mapmaker library <words>`. Distinguish identical meshes by
   `--actor-class XComLevelActor` or find props with `--after-destruction wreckage`. See the
   [piece checks](references/pieces.md#what-a-piece-does-in-battle).
   `mapmaker sources resolve <key> <piece>...` shows what a name gives (the map and actor it is copied from) and its measured box, which is
   worth reading before you lay a piece out (`--prefer <map>` as a generator's `prefer`). A generator resolves a
   name by itself, so this is for looking, not a step it needs. `mapmaker looks wall <words>` (or `slab`, `ground`)
   finds the looks of made walls, floors and ground. `mapmaker looks material brick --tiles` searches every
   material of the game's maps by its path, with its repeat and whether the game draws it on a plain or a
   fracturing piece (`--on fracturing`, `--setting <words>`), from an index the workspace's server makes once
   (`mapmaker looks material --scan`, about a minute). Use the [material change](references/pieces.md#game-materials-by-name)
   directly on a plain piece. Choose `both` for both wall faces, `A` or `B` for one, or `top` for a floor,
   roof or ground shape. `mapmaker looks material brick --on wall` lists compatible game materials.
   On a New map, inspect its editable floor with `mapmaker paint inspect <key> added:starter-ground --json`.
   For the original planes of an older LWR map, see [starter ground](references/ground.md#paint-the-original-new-map-ground).
   To [paint patches, blocks or slopes](references/ground.md#paint-a-ground-patch),
   use `mapmaker looks ground paint` and `mapmaker api paint` or a change list.
   Keep the selected ground material. Pick a brush from `mapmaker looks material --on paint`
   or `mapmaker looks material --mine` and give its reference in the stroke's `source`.
   For [floor wear](references/ground.md#floor-wear) use `mapmaker looks slab paint`.
   For [scripted high ground](references/ground.md#scripted-high-ground) choose a top from the shell's charts.
   For [whole preset layer replacements](references/ground.md#custom-ground-pictures) use `mapmaker looks ground tiled`
   or `mapmaker looks ground baked`.
   A wall's face can take its trims apart from what it shows (none, or another look's), and its body smaller or
   larger pieces ([trims and fragments](references/pieces.md#a-faces-trims-and-a-walls-fragments)).
   A material made from the user's own pictures goes on the same zones and on a model's slot:
   `mapmaker asset new material <id> --colour <file> --normal <file> --preview`, then without `--preview`, and
   `mapmaker looks material --mine` lists them ([materials from pictures](references/materials-from-pictures.md)).
   A dressed wall's whole look can be kept and given to other walls: `mapmaker asset new look <id> --from <key>
   --piece added:<id> --preview`, then `d.wall(ctx.assets.look(<id>), ...)` or the change list's `apply-look`
   ([saved looks](references/saved-looks.md)).
   Save whole buildings as prefabs:
   `mapmaker prefab from-building <map> <building> "<name>"` ([prefabs.md](references/prefabs.md)). A model made
   outside the game (a `.glb`) comes into the workspace with `mapmaker asset import <file> --preview`, then without
   `--preview`; `mapmaker asset show <id>` gives its size in tiles and storeys, its collision and the tiles it fills
   and covers, and `mapmaker asset set <id> --cell 12` and its other options change what it is built as
   ([models.md](references/models.md)). `mapmaker asset list --editor` lists the user's own models, and
   `mapmaker asset fetch <id> --editor` copies one into the workspace to place it.
   To share [an asset pack](references/models.md#asset-packs), preview the workspace selection with
   `mapmaker asset export --select model/crate --select look/brick --preview --json`. Check the included
   dependencies and export with the returned stamp. The user can drop the ZIP on the Open window's Assets side.
4. **Write the generator**, `maps/<key>/generator.py` (below), and run it: `mapmaker generate <key>`. Each run
   starts from the saved base, so the same generator and seed give the same map. It saves over the map's project
   only while that project is as the last generation, settings command or `new` left it: a change made by hand in
   the workspace's page (or an unsaved draft there) stops it before the generator runs, and the change is kept.
   `mapmaker generate <key> --into <new key>` then generates into a new map of its own beside it (its own key,
   project and map names, from the same cleared base), and `mapmaker diff <key> <new key>` compares the two. The
   time of day and the background sound are set by command (`mapmaker settings time <key> <hours>`,
   `mapmaker settings sound <key> <sound>`) whenever the brief makes them plain, once: each writes into the base
   too, so every later generation keeps it (on a project the user already has, into its working copy alone).
5. **Look.** `mapmaker shots top <key>`, `mapmaker shots floors <key>`, `mapmaker shots eye <key>` and
   `mapmaker shots sides <key>`. The final paths appear on stdout. For a script, read each
   `evidence[].path` from `mapmaker shots top <key> --json`. Progress goes to stderr. Grid numbers mark the
   starting lines of the numbered tiles. Each shot records its drawing scale as `pixelRatio` in
   `shots.json`. The isolated picture browser uses a pixel ratio of 1 regardless of personal view settings.
   Read the eye caption for forward and picture-right directions.
   Open every picture. Most faults of a first layout show here: a piece facing the
   wrong way, a roof over nothing, an empty quarter ([placement.md](references/placement.md)).
   Preview [Align to > Floor](references/placement.md#what-holds-it-up) with `mapmaker drop <key> <piece> --dry-run`.
   For **Align to > Ceiling**, add `--ceiling`. Omit `--dry-run` to save the move in the workspace.
6. **Check the saved project**: `mapmaker compile <key>` (no errors; read each warning by its code), then
   `mapmaker check project <key>`.
7. **Quick build and its checks**: `mapmaker build <key> --quick`, then `mapmaker check build <key>`,
   `mapmaker check cover <key>` ([cover-audit.md](references/cover-audit.md)) and `mapmaker check play <key>`.
   Keep loose half cover sparse. Leave two clear tiles between pieces where practical, except in deliberate
   groups. Check [cover to cover at 8.0 Mobility](references/placement.md#laying-out-cover) from each landing.
   For a missing shield on a hill, [check the soldier's footing](references/cover-audit.md#cover-on-a-slope).
   Fix a new map in its generator. For a [published project](references/published-projects.md), patch the
   fetched copy. Build again and run `mapmaker check cover <key>` after the last change to geometry,
   on every variant, and read its corner leans (a full shield with no lean down an open lane:
   [cover-audit.md](references/cover-audit.md#corner-leans)) before the map is handed over.
   `mapmaker check size <key> --forecast` estimates the saved project's models and picture materials before a build.
   `mapmaker check size <key>` weighs the build, and
   `mapmaker sources lightest <key>` says which pieces have a lighter placing to copy from in the maps prepared here
   (it counts the install's maps that are not); its `--apply` acts on the next generation, so apply,
   `mapmaker generate <key>`, then build and check again. Every build is an attempt with its own checks, and a
   check reads only a build of the project as it is saved now: after any save (a generation, a setting, a paste, a
   fetch, a change in the page) a check answers a conflict until you build again. Each check's answer names the
   run, attempt, mode and revision it read; `mapmaker runs <key>` lists the quick and baked attempts apart, each
   with its own checks.
   Both build modes clear and check mission script links to actors removed from the base level.
   Review `mission-linked` warnings before handing over a map. Moving a base piece replaces it with a copy
   without those links. Keep the original in place if a mission event needs it. Rebuild older packages
   to pick up the cleanup. For a reported reload crash, check the same save with the rebuilt map in a
   user-controlled game test.
8. **Baked build**: `mapmaker build <key>` (minutes; lit as the game will show it). It starts unchecked: run the
   checks again on it, as the quick build's do not carry over.
   Quick and full builds apply lossless compression automatically. Full builds default to 256-pixel
   [paint pages](references/ground.md#paint-a-ground-patch), which can soften fine detail. Use
   `mapmaker build <key> --no-paint-256` for the 512-pixel limit. Quick builds default to 512 pixels.
   To preview the smaller pages, use `mapmaker build <key> --quick --paint-256`.
   Check `mapmaker check size <key>` for actual bytes
   and compare the same lighting mode. The size forecast cannot predict exact compressed savings.
9. **Report** (below) with pictures, and the short list of what to look at in the game
   ([in-the-game.md](references/in-the-game.md)). Run [checklist.md](references/checklist.md) before calling it done.
10. **Publish only on the user's word**: `mapmaker publish <key> --editor` shows what would be saved to their editor;
    `mapmaker publish <key> --editor --proposal <reference> --apply` saves it. After that the project is theirs too. A publish that ends in
    part, or whose outcome it calls unknown, is finished by `mapmaker recover <key> --editor` (then `--apply`), never
    by publishing or putting it again. A map that places a model of the workspace waits for the model: publish names
    `mapmaker asset import <id> --editor --proposal` for each one the user's library lacks, which shows what would be
    written there; on their yes for that model, `mapmaker asset import <id> --editor --proposal <reference> --apply`
    writes it, then publish again ([models.md](references/models.md#giving-a-model-to-the-users-library)).

For publish and put, use the reference from the preview (data.proposal) for exactly the work approved.
An existing instruction to save is enough. After a conflict preview again, review the difference and check
that it still matches the request. Save or discard any open workspace draft before editing.

## Piece durability

Use `mapmaker inspect <key> --target <target> --json` to see the default and current HP.
The [durability operation](references/features.md#durability-in-battle) sets one piece to Default,
Indestructible or Custom HP. Use `mapmaker patch apply --help` or `mapmaker api d.piece p.copy wall slab feature`.

## Mission objects, patch levels and diagonal cover

`mapmaker features <key> --json` lists available objectives and their groups, stage destinations,
Long War patch levels, change IDs and original diagonal marks. See [features](references/features.md)
for the change list operations or use `mapmaker api feature` in a generator.

## An intact layout, variants and validation

For edits to a game map, use `mapmaker new URB_Bar "Evening Bar" --key bar --keep-layout` then inspect
and patch it. The intact map needs an edit before the editor will build it. Make an independent copy of a
saved map with `mapmaker variant bar evening`. This includes hand edits. Its project ID and output names
are new, its picture starts empty and the original keeps its editor binding. `mapmaker diff evening@parent evening`
compares with the source snapshot. For a shared UFO layout see [missions](references/missions.md).

**Tactical Preview is a work in progress (WIP).** Treat results as predictions for the intact map.
Use `mapmaker tactical summary <key> --json` to verify the current package. Read one tile with
`mapmaker tactical tile <key> 3 4 0 --explain --json`. Coordinates are zero-based. For a prefab,
use `--prefab <name>` in place of the key and use stage tiles. Check the placement
translation before comparing with the prefab. Add --prefab-space for the builder's tile numbers. These are base-package predictions.

Predict one shot with `mapmaker tactical pair <key> --from 3 8 0 --to 4 3 0 --json`.
To simulate an airborne target try `mapmaker tactical pair <key> --from 3 8 0 --to 4 3 0 --to-lift 2 --json`.
Use --from-lift for the shooter. Both offsets count whole grid levels from the picked floors.
Zero is grounded. An offset unit gets no ground cover or lean. Check los, effectiveCover and coverReason.
Add --overlay to a tile or pair for a browser picture kept with the run. Check current and
source.buildId. A stale conflict needs a fresh matching build. Confirm with the user before a game test.
See the [cover audit](references/cover-audit.md) for a corner and optional pairs assertions.

After adding or editing ramps or stairs, run `mapmaker tactical ramps <key> --json` on a fresh build
or `mapmaker tactical ramps --prefab <name> --json` on a ready stage. Check sight both ways, even
when soldiers can walk the slope. Review one-way shots first. Also check diagonal and side views
with the pair command and verify the space beneath the landing. Follow the
[ramp checks](references/cover-audit.md#sloping-roofs-and-ramps).

Use `mapmaker tactical range <key> --from 3 8 0 --mobility-tiles 8.0 --basis predicted --json` for reachable stops.
Give range or route the Mobility shown in LWR. The equivalent internal stat here is --mobility 12.
Use band 1 to check a single move to the next protected stop. Band 2 includes the dash.
LWR truncates the internal stat times 2.4 before converting the dash distance to link costs.
Use --budgets for explicit cost limits instead.
Try `mapmaker tactical route <key> --from 3 8 0 --via 4 7 0 --to 4 3 0 --basis predicted --json`, then reverse
the endpoints. Use --suggest instead of --via for a stop facing the destination or --landing 2 1
instead of --from to start at the second zone. Use --basis predicted to match Tactical Preview
on a built map or prefab stage. After moving an obstacle, check reach and a route through the
newly open tiles. Compare with --basis stored (the command default) for the links available
before the battle rebuilds them. Those can still describe the old obstacle.
For a ladder, check both directions between the foot and the top. A climb down replaces
the first drop at the top. A drop toward a different tile can still be legitimate.
Use `mapmaker tactical tile <key> 3 8 0 --explain --json` at the top to compare the links.
Costs are cumulative. Verify the action count in play.

Use `mapmaker tactical scan <key> --to 4 3 0 --only flanks --level 0 --json` for incoming threats.
Use --from for outgoing visible tiles or for exposure and bottlenecks. Check the denominator and
the matches flag. A bottleneck is a verified loss from that start. The candidate search is partial.

Run `mapmaker validate <key>` to compile, check the saved project and check build, cover, play and size on
one current attempt. It uses a verified current build or makes a quick one when needed. `--existing` forbids
a new build. Use `mapmaker validate <key> --baked --shapes` to build with lighting and include shape checks,
or `--quick` to rebuild quickly. Both use their mode's defaults. To check a different paint limit, run the
build with that flag first, then `mapmaker validate <key> --existing`.
Give `--intent <file>` for the rooms and routes on a fetched map. Read the
validation.json report and its skipped findings. `--strict` fails on skips too. Still check the pictures and
report what needs a game test.

## The generator

Use `mapmaker api scene` for common records in `ctx.scene.s`. Narrow it with
`mapmaker api scene lights` or `mapmaker api scene effects`. Check optional fields before use.

One function in one file; helpers may lie beside it. `mapmaker api` lists everything a generator can call (`ctx`,
`ctx.doc`, `ctx.sources`, a prefab's), read from the code with each signature; `mapmaker api <word>` gives those
whose name holds the word with their whole docstring (`mapmaker api paste` says how a pasted prefab is placed and
turned).

<!-- api -->
```python
def generate(ctx):
    d = ctx.doc                                   # the project, starting from the cleared base
    crate = ctx.sources.name('AlienCrate')        # a library piece by its name, resolved on first use
    made = d.at_tile(crate, 12, 7, deg=ctx.rng.choice([0, 90]), tag='crate')
    d.cover('low', d.x(12), d.y(7), 0, 96, 96, on=made)       # the crate's cover breaks with the crate
    ctx.paste('Yard Office', d.x(20), d.y(10), 0, deg=90)     # a prefab of the workspace
    ctx.intent(rooms=[{'name': 'office', 'tiles': [20, 10, 27, 18, 0]}],          # a box of tiles: i0 j0 i1 j1 level
               routes=[{'name': 'landing to the office', 'from': 'landing', 'to': 'room:office'}])
```

- `ctx.doc` writes records: `piece` and `at_tile` (copies of game pieces), `like` (a copy standing as its own map
  has it, at its place, turn and tilt, moved by any amount: `d.like('<map>:<actor>', dx=..., dy=...)`), `wall`,
  `slab`, `ground` and `shell` (made from numbers), `model` (a model of the workspace's assets, drawn in its own
  textures: [models.md](references/models.md)), `cover` (cover blocks, blockers, invisible floors), `ladder`,
  `light`, `effect`, `group`, `move_base` (one of the base map's own spawn points, pieces or effects moved, as the
  editor's move writes it: `d.move_base('XComAlienPod_0', x, y, z)`; `d.spawns()` and `mapmaker scene left <key>`
  list the base's spawn points and where they stand), `delete_base` (one of the base map's own pieces, effects,
  lights or sounds deleted, as the editor's Delete writes it: `d.delete_base('XComLevelActor_12')`) and `set` for the
  project's own fields. `d.x(i)`, `d.y(j)` and
  `d.z(level)` give a tile's low corner in the game's units (a tile is 96 across, a storey 96 or more high; a
  building's storeys are read off its prefab). `d.fog(...)` and `d.colour(...)` change the map's fog and colour
  grade ([light-weather.md](references/light-weather.md)).
- `ctx.sources` gives pieces and looks by name, resolving each on first use (and keeping it in the map's
  sources.json); `ctx.sources.name(name, prefer=<map>)` takes that map's own placing where the map is prepared
  here and has the piece, and one taken from another map is said in the generate answer. Preparing that map later,
  or exporting it again, is seen by the next generation: the piece is looked up again and measured anew if it now
  comes from another placing (a lighter placing kept for the old one goes, said as `lighter-dropped`: weigh again).
  A name it does not know stops the run with the near names.
- `ctx.prefab(name, tiles)` starts a prefab the generator makes itself ([prefabs.md](references/prefabs.md));
  `ctx.paste` places a prefab; the editor's own paste runs it after the save, so a prefab's buildings, floors and
  groups arrive as the editor makes them.
- `ctx.rng` is the only randomness to use (seeded: `mapmaker generate <key> --seed <n>`), so a run repeats.
- `ctx.intent` says what the play checks should prove: rooms, doors, routes, sight lines, clearances
  (`mapmaker check play --help` gives each one's form). When the brief asks for two ways to a place, declare each
  as a route with the places it passes (`'via': [[i, j, level], ...]`): the check then gives each way's moves and
  how many of its tiles have full cover, low cover or none, which is what the report should say of them.
- Keep a tile map of what is taken while generating, and add new pieces at the end of the generator: names and ids
  come from a counter, so a piece added in the middle renames every later one.
- Group only what must break together or move as one thing. Never group a zone of the map.

## What every map needs

- **Ground everywhere a soldier can stand.** A cleared base may have no ground at all on its grid
  ([ground.md](references/ground.md)).
- **A landing, spawns and a mission that fit** the base's missions ([missions.md](references/missions.md)), and a
  chosen background sound.
- **Light and weather that suit the brief** ([light-weather.md](references/light-weather.md)): `mapmaker settings
  time <key> <hours>`, kept by every later generation. Check the sky light in shade and the fog
  of war beyond the squad's sight, especially at night. For experimental continuous rain on a New map use
  `mapmaker settings rain <key> on`. This includes rain audio, thunder and lightning flashes in game.
- **Check the exact piece for cover.** The yellow *No cover* warning beside Flags means collision is off even
  though Gives cover is on. For cover, choose a [matching actor with collision](references/pieces.md#what-a-piece-does-in-battle)
  or fit a cover block to the piece. Check every exposed side on a quick build of each map and prefab
  ([cover-audit.md](references/cover-audit.md)).
- **Things that make sense where they stand**: seats face tables, cars stand along streets, a roof worth a fight has a
  way up ([placement.md](references/placement.md), [buildings.md](references/buildings.md)).
- **Shapes no game piece gives** (a hull, a curved wall, high ground) are made from numbers
  ([shapes.md](references/shapes.md)): they fit the game's own pieces, take its materials, can break and can be
  walked on. A thing with a form of its own that numbers give badly (a statue, a market stall, a machine), of which a
  model exists or the user hands you one, is a model of the workspace's assets
  ([models.md](references/models.md)): drawn in its own textures, it stays whole or breaks as its asset says
  (`mapmaker asset set <id> --breaks nothing|wreck=<id>`), and its textures add to the map's memory (`mapmaker asset
  show <id>` says how much).

<!-- api -->
```python
stall = ctx.doc.model('market-stall', ctx.doc.x(8), ctx.doc.y(5), ctx.doc.z(0), deg=90, scale=[1, 1, 1.2], tag='stall')
```

## Working on a map the user already has

For a report about a distributed map, [identify the exported build](references/published-projects.md#identifying-an-exported-map)
with `mapmaker pack-info <path> --map <name> --json` before comparing it with the current project.

A project the user has opened, edited or made is theirs. Never run a generator over it: `mapmaker generate` refuses
a fetched or published key, and one with a transfer under way, before the generator runs. The worked example
`examples/depot-gate` in the workspace does all of this on a project the user made: read it first.

1. **Fetch it.** A map the workspace holds by its key (`mapmaker fetch --from-key <key> --editor`); one it does not
   hold yet by its id (`mapmaker projects --editor` lists them, `mapmaker fetch <id> --editor --key <key>` takes one).
   Make what the answer says it needs (`mapmaker prepare <map>`), then `mapmaker needs <key>` asks again, fetching
   nothing, until it says all of it is here. For a measured comparison, build and run
   `mapmaker check play <key>` on this copy before changing it.
2. **Change the copy with a change list.** Find the targets with `mapmaker inspect <key>` and apply the whole list, or
   nothing of it, with `mapmaker patch apply <key> <changes.json>`: pieces, lights, made pieces, prefabs, buildings,
   spawn points, landing zones and missions ([editing-a-project.md](references/editing-a-project.md)). The
   `mapmaker patch ...` commands each do one named job beside it.
3. **Review it.** Build and check play on the result. `mapmaker review <key>` compiles both sides,
   separates new warnings from existing ones and shows cover and movement changes when both checks ran.
   `mapmaker diff <key>@baseline <key>` is the whole difference. Whenever a fetched project changes (your change, or
   their save fetched again), build it and run `mapmaker check cover <key>` before you hand it back; a corner lean it
   lists is fixed only on their word ([cover-audit.md](references/cover-audit.md#corner-leans)).
4. **Put it back on their word.** `mapmaker put <key> --editor` shows what would be sent, and `--proposal <reference> --apply` sends it. It
   stops if they saved in between: fetch again by the key and carry your change onto their save
   (`mapmaker patch carry-edits <key>`). A put cut short is settled with `mapmaker recover <key> --editor`, never sent
   again whole.

All of it is in [published-projects.md](references/published-projects.md).

## The report

Say, in this order: what was built and where it is (the project's name, its key, the checked revision and build
attempt, as each check's answer names them); what you chose where the brief left room; what was checked and how,
each pass by itself (saved project, quick build, cover, routes and sight, baked build); what was not checked or was
skipped, and why; the pictures; open questions; and the short list of things to look at in the game. A check that
could not run, or that answered a conflict, is a failure to report, never a clean check; one that ran with things
skipped did not cover everything. A thing not seen in the game is said so. A draft (not published) ends with how to
open it again, as `mapmaker open <key>` gives it: the workspace's path, the key, the project's name and id, the
command that starts the workspace's test server, the address to open and when to stop the server.

When handing over a completed map, offer [map-review](../map-review/SKILL.md) once, after the report.
For example, "Would you like a separate pass on how the map plays and how the rooms and cover fit the setting?"
Wait for a request or acceptance before starting it. A review starts with findings only unless fixes were requested.
Skip the offer for work in progress, routine edits, prefabs, or a review already requested, offered or declined.
Keep the usual checks above in every handoff. The offer never delays delivery or an authorised transfer.

## Lessons

When a map teaches something that would have saved time or a mistake (a fact of the game, a trap, a check worth
running), write it into the workspace's `LESSONS.md` in the same turn, as one bullet that says what to do and why.
Correct a wrong bullet rather than adding one that contradicts it. A correction from the user about how a map looked
or played becomes a bullet with the check that would have caught it.
