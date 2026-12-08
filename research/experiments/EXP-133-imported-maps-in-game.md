# EXP-133: Imported maps, builds on them and their lent pieces in the game

Date: 8 December 2026. Status: **played** on the LWR v3 lab copy (beta 24), five hidden runs. Plans:
`private/plans/done/import-map-plan.md` (stages M4, M5) and `private/plans/done/import-map-lending-plan.md` (L2).
Findings: F-360 (verified), F-361.

## The question

The editor now imports a map package from outside the game into a library and uses it like a game map. Does the game
play:
1. an imported map alone, staged by Play in game (a converted Enemy Unknown map as one file, its textures inside);
2. a full Build of a project on such a map (Enemy Unknown's format through the Build's lighting, a made wall written
   in that format);
3. a Build of a project on an imported map that this editor built earlier;
4. pieces lent by imported maps to a game map of Enemy Within?

## What was built

All on a test server's scratch folders (`<lab>\scratch\import-map` keeps the projects and builds), staged into the
lab copy with Play in game on a server started with `--dry-play`:
- the library: `EU_GasStation` and three more converted Enemy Unknown maps (licensee 59), imported from a map pack's
  folder with their records, landing zones and landing copies; `Test_exalt_fast_food_2`, a built map imported from a
  build's folder; `Lend_Source`, a built Bar with a made ground and a made fracturing wall;
- "Gas station proof" on `EU_GasStation`, built with its lighting: a backdrop car moved, a wall lamp deleted, a point
  light changed, a pavement drain copied from URB_Bar, a made wall 768 wide in a look of URB_IndustrialOffice;
- "Fast food import check" on `Test_exalt_fast_food_2`, a quick Build with a moved piece;
- "Lending proof" on URB_Bar, built with its lighting: from `EU_GasStation` a car (`VEH_SedanB_LOD2`), a fracturing
  pillar (`GSIslandPillar_FRACTURED`) and, as a prefab, a diner counter and a cake display case; from `Lend_Source`
  its made fracturing wall.

## The runs

Each: `hidden_game.py --game lab3 --play-file <the play's commands file> --squad tools/viewer/tests/squad_default_lwr.txt`,
the console opened by `key 0x91` once the battle had loaded (T-54).

### Run a: the imported `EU_GasStation` alone
- **Loads and lands: passed.** `LoadMap: EU_GasStation_Play`, its own landing copy streamed, the intro done at 12 s,
  turn 1 with the interface whole.
- **The log: passed.** No shader-map line; every failed import, load and file line is one of the known interface
  ones; none names map content or the landing copy.
- **Textures: passed.** The overview matches the earlier runs of the map with its cache beside it
  (research/eu-maps-log.md); the diner's corner and the pumps are sharp close up.
- **A turn plays: passed.**

### Run b: the full Build on it
- **Loads, lands, log: passed.** The made wall loads as a fracturing actor of the editor's generated package, with
  the game's usual note that it cooks its collision.
- **The made wall: passed.** It stands textured and lit like the room it is in; a soldier beside it reads in cover
  (`m_bInCover True`, cover value 50); a burst (`ExplodeIt 200 100 1000`) beside it takes out the half toward the
  burst, the rest still gives cover, no error line.
- **The copied drain, the moved car, the deleted lamp: passed**, each seen at or gone from its place.
- **A turn plays: passed.**

### Run c: the quick Build on the imported built map
- **Loads and lands on the map's own landing: passed** (the squad in one of the five zones staged from the imported
  map's lines).
- **The log: passed.** The Abduction record streamed the build's landing copy and the game's own patch levels; the
  build's two mission stream copies were installed and not loaded, being other records'.
- **Overview, a turn: passed.** Two dark patches (a rectangle on the road, a blotch in the restaurant) on this build
  that was not relit: not judged.

### Run d: the lent pieces
- **Loads, lands, log: passed.** The only lines naming a lent piece are a duplicate-index error between two groups
  of the car's package (as the converted maps log them) and the collision cooking notes for the made wall and the
  counter.
- **All five draw: passed.** Car paint and glass, the pillar's concrete, the wall, the counter's top and doors, the
  case's glass and cake; lit like their surroundings.
- **The pillar breaks: passed.** Its outer fragments go and a darker core stands.
- **The counter and the case: passed.** One burst between them destroys both; their tiles open.
- **The made wall: one tile broke, read as "not broken" at first** (the burst was off the wall's end and the two
  pictures were from different cameras: F-361). Settled in run e.
- **The car gives no cover: as the piece is** (a backdrop car with its collision off, F-270). Settled in run e.
- **A turn plays: passed.**

### Run e: the wall hit beside its middle, and the car's tiles
- **The made wall breaks: passed.** One camera before and after; a burst beside the middle (`ExplodeIt 200 100 1000`
  at x 1583, the wall running x 1160 to 1912) opens a hole of about three and a half tiles, a stub left at each
  end; the log's damage line is followed by the tile rebuild (71, then 99 and 109 tiles).
- **The car's tiles are closed to walking: passed.** The cursor on two of its tiles reads `PathActionEmpty: True`
  (a tile of open street beside it reads `False`), and a move ordered onto each leaves the soldier where he stood.
  Beside the car he has no cover (`m_bInCover False`, value 0). That is what the Build wrote for a piece whose
  collision is off (occupied, no cover) and what the Flags section says of it.

## Result

All four questions: yes. Not seen: the Skyranger's fly-in itself (the log's intro lines only); the fast-food
build's two mission records in play; a lent piece of an Enemy Unknown map with a floor component standing on an
upper storey.
