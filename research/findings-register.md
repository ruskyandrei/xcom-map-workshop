# Findings register

Every detail found so far that a placed or spawned object needs in order to behave like one of the game's own, plus
the toolchain's traps. Each finding has an ID, a status and its fix. The experiment notes
(`research/experiments/EXP-*.md`) keep the run-by-run story and point here by ID; new findings get the next free ID.

Statuses:
- **Open**: not solved.
- **Fixed**: a fix is in place but hasn't been confirmed in game yet.
- **Verified**: confirmed in game; the run that showed it is named.
- **Accepted**: a known limit we live with for now.

## Open now

- F-480 (18 December, the asset library's L1b trial). A placed model builds offline, quick and baked, on a map
  and on the test stage; the baked map build played in [EXP-190](experiments/EXP-190-placed-models-in-the-game.md)
  (its materials group, sRGB mask and role properties drew rightly, F-481); stage L1c's baked trial played in
  [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md) (filled boxes, glow hue, joined mesh:
  F-486 to F-490; the mirror unseen on a symmetric model, F-491). Left: the quick and stage builds in the game,
  KB-106, plain Enemy Within (KB-105 is fixed).
- F-394 (13 December, [EXP-150](experiments/EXP-150-quarry-heights.md)). A battle on an 86 × 80 × 21
  grid failed during unit creation. Removing three unused height levels let the squad deploy (KB-76).
  [EXP-160](experiments/EXP-160-startup-grid.md) repeated the failure. The landed layout played up to 20.
- F-357 (7 December, a play of a quick build of a generated map, then its tiles read offline and a hidden run): a
  backdrop fence copied onto a ledge with Blocks walking on let soldiers walk across it. Its collision is
  off even though its mesh has a hull. Build warns about these copies (KB-66). Use Blockers along the fence.
- F-314 (4 December, the made shells S8 high ground's dressing, compile reports read offline): the compiler's
  floor-headroom counts a thin copied bush or rubble pile as a floor and warns when another copy hangs within 150
  over one of its tile middles. The game's bushes and rubble piles give no floor and block no one (KB-55). Not fixed;
  a warning only, nothing is built differently.
- F-293 (2 December, a user's report on a generated farm map, reproduced from its save): Long War v3's flank sync
  repeats line-check sight tests for every enemy pair when the squad has a squadsight soldier; 44 tall hay bales
  scattered in open ground more than doubled its cost and moves stuttered. Nothing to fix in the editor; the way round
  it is fewer tall sight-blockers in open ground.
- F-290 (1 December, a prefab with a building of its own pasted into a cleared map, the compile report against the
  built map's floors): the compiler notes of every copy inside a building the project adds that it "stands in no
  building floor, so no cutaway hides it", while the Build lists it on that building's floors (KB-52). Not fixed; a
  note only, nothing is built differently.
- F-277 (29 November, a cleared project that keeps the map's landed scout): a cleared map's Build takes every
  building volume of the map out but those the project edits in place, so a map building with no record, or with its
  own boxes, was gone with its floor lists (KB-49). Fixed for buildings with surviving members in EXP-163.
- F-276 (29 November, a player's report on a built map: a mezzanine that never cut away over a soldier under it): a
  piece two floors of one building both list stays drawn while the cursor is on the lower one. The game's own maps
  save decks and roofs so, the Build's rule gives the same for a piece whose box starts under the lower floor's top,
  and nothing in the editor says which floor a piece hides with (KB-48). Not fixed; three ways round it played.
- F-274 (29 November, three built maps of 90 to 130 MB read offline): half to two thirds of a large built map is
  lightmaps and shadow maps, of which most texels are read by no record, and a fifth is bytes nothing reads at all;
  both compress to little only once zeroed. Fixed for the file the same day (the compressed builds plan's S5 and S7:
  both zeroed in the Build's compress pass) and verified in EXP-108; what the game loads and holds (a copy's
  rectangles packed) stays open.
- F-273 (29 November, a baked Build of a project on LSmallScout_River, read from the Build's log): a copy of a piece
  whose detail levels read far-apart rectangles of one lightmap sheet carries the whole sheet: 168 copies of one pine
  held 3 MB each, 500 of the map's 540 MB of lightmaps. Another instance of the same piece copies at a few kilobytes
  (KB-46). Not fixed.
- F-267 (29 November, a report on a quick Build of a project on LAbductor_FarmOutskirts): in a Build without baking,
  a made ground patch is lit in the game by one texel of the nearest lit piece's lightmap, a piece the project deletes
  included, and gets no sun when that piece has no sun shadow map. A 118 by 60 tile patch took a deleted UFO railing's
  green light and showed olive green, where the editor draws it sunlit and brown. Open, KB-41; a baked Build is the
  workaround.
- F-266 (28 November, a built map of 77 MB beside the game's 17 MB): what the Build writes is stored with no
  compression. Every chunk the tools write is literal LZO, so the built map keeps the game's 28.5 MB at the game's
  17.5 MB and adds 59.6 MB at full size: 43.1 MB of lightmaps and shadow maps (the 59 atlases the relight changed,
  which the game keeps in `Lighting.tfc`, and the copies' own), 7.6 MB of other new objects, and 7.2 MB nothing
  reads (tables and objects a later stage replaced). At the game's compression the file would be about 40 MB.
  Verified 29 November in EXP-107: every Build compresses its packages last (77.4 MB to 40.0 MB, 33.1 MB with what
  nothing reads zeroed, F-274), and the game reads them.
- F-265 (28 November, a report on a project built on URB_Bar): deleting a map piece that Long War's patch level backs
  with a hidden cover block (`patch_bar`'s 15 on Bar's dumpsters and moving vans) leaves the block giving cover and
  blocking sight where nothing is drawn; 24 of 40 exported maps have such blocks. Fixed and verified 6 December
  (EXP-132; KB-39 out): the
  Build takes a block out of the variant's copy of its patch level when every piece it stands in is deleted or moved
  (tools/viewer/cover_helpers.py, the compiler's streamHides). Clear map's part Long War's patch levels (project schema
  13), the workaround till then, stays for a map free of all of Long War's changes.
- F-264 (28 November, a report on a cleared LAbductor_FarmOutskirts): a clear that keeps one landing zone leaves the
  map's other landings in the map. Their frame stays drawn but is no zone, and their Skyranger's lights, dust and
  sound can't be deleted ("it goes with its zone"). A plain install still lands at them (the Build's
  `landing-ew-fewer`). Fixed the same day (KB-38 out): a landing no zone holds is taken out of the map whole,
  its Skyranger with it, and the page no longer shows it. Verified in EXP-106.
- F-263 (28 November, EXP-105): a prop built destroyed keeps its full health in the battle (a box pile 20 of 20, a
  van's cab 500 of 500), where one destroyed in play reads 0; a sedan built destroyed took a grenade's damage and,
  its events emptied, neither burnt nor blew. Nothing else was seen to come of it. Accepted.
- F-259 (28 November, EXP-105): loading a save replays each car blown in play: the load runs the car's destroyed
  events again, its radial blast with them, so a burnt car beside it burns again after the load and the blast's
  splash takes its neighbours' health below 0. The game's own, the same for a car the editor moved as for the map's
  own. Accepted.
- F-258 (28 November, EXP-105): a moving van's roof does not cut away over a soldier inside it, in the LWR 2.x lab
  copy, on an unedited van as on one with walls deleted (its building volume is there); the delivery van's does. The
  game's own; the cause not looked into. Accepted.
- F-262 (28 November, the broken props plan's D0): what the game's `DisableCollision` turns off, read from the
  executable: the actor's collision type set to `COLLIDE_NoCollision` (and its replicated copy) and the engine's rule
  for it applied, which turns the actor's `bCollideActors` off; the mesh component's own settings are not touched. A
  save keeps no collision setting of a destroyed prop, only its script record (state, health, which events ran). So a
  piece built broken with its collision off saves `CollisionType`, `bCollideActors` and `bBlockActors` on the actor.
  Verified in EXP-105: a box stack built destroyed and its twin destroyed by a grenade give the same cover (none)
  and the same tiles in a save.
- F-261 (28 November, D0): each destructible's mesh component keeps a lighting record for each of its swap meshes
  (Enemy Within's two mesh-swap records: slot 0 the damaged mesh, slot 1 the destroyed one), baked by the game's
  editor where the piece stands; a swap in play copies the record's shadow maps and lightmap into the component's
  first LOD. 2,660 of 2,661 damaged swaps and 18,918 of 19,011 destroyed ones on the install have their mesh in the
  record. So a piece built broken takes the state's record as the game's swap does, and is lit as the game lights it
  broken. Verified in EXP-105: a box pile built destroyed cannot be told from one destroyed in play beside it, and a
  van built destroyed is lit like the street round it.
- F-260 (28 November, D0): a prop's damaged and destroyed looks are events on the actor (`DamagedEvents`,
  `DestroyedEvents`), saved by every placed actor; no map saves a state; the maps place 29 pieces broken by their mesh
  alone, and use `SeqAct_SetDestructibleActorState` 28 times on one map, all for mission progress. The look the
  editor builds (the broken props plan, S21); verified in EXP-105 (a window, a skylight, a van, a box stack and a sedan
  built broken: each broken from the start and inert where its state empties its events).
- F-252 (28 November, a report on Act1_IntroLevel; read offline): over a grown grid's new area
  the battle's camera turns straight down. The map's camera blocking volumes stand just outside its own grid, the
  game's camera turns down whenever it stands inside one, and the Build grew the grid into them. Fixed (KB-37 out):
  the Build takes out the volumes outside the map's own grid that the grown grid reaches into; verified in EXP-104.
- F-251 (28 November, EXP-103): a cover blocker one tile wide, its faces on tile lines, leaves the occupied bit on
  every tile of the column past its +X face (with their floor), in the build's tiles and the battle's save alike,
  and none on the column past its -X face; a soldier still walks onto those tiles, and nothing else was seen to come
  of it. Open: the cause is not looked into (likely the occupancy test taking the face on the tile line as inside
  the next tile).
- F-247 (28 November, the fixes batch plan's C4): what makes a battle on EXALT HQ an EXALT one, read from the game's
  and Long War's scripts: the battle's mission type (5, 6 or 13) for Long War's start-up save and reload (which beta
  18 took out), the record's display name for the buildings kept revealed and, in Long War, for EXALT's leaders' levels
  (the words "Exalt Headquarters Assault", which an added kind's record kept: fixed, it takes none of its template's
  words now). A reported save that never ends on a cleared EXALT HQ is not explained: Long War's reset of a hung alien
  turn saves on any map. Open for that report.
- F-246 (28 November, the fixes batch plan's C2): a clear of a map's triggers took nothing from the levels the
  missions it keeps stream, which hold most of the game's voice lines (627 narrations in 46 of the 47 missions'
  levels). Fixed: the Build copies each such level with what only speaks taken by the talk rule (F-245): over the 47,
  274 events off (217 lines), 9 sight points and 65 touch triggers out; 385 lines stay in the missions' own scripts.
  Verified in EXP-102 (a council assault and a bomb kept: the copies load, the bomb is still found, saves load).
- F-245 (28 November, the fixes batch plan's C1): an abduction made on EXALT HQ played the EXALT raid's voice lines
  (the opening line as the battle starts, the hologlobe, the robot voice at the turns' ends): EXALT HQ has one record,
  the raid's, so an added kind's record was made from it and streamed its level `EWI_ExaltHQAssault_Stream`, which
  holds nothing but the raid's talk. Fixed: an added kind's record leaves out a level of its template that holds
  nothing but talk, read by a rule of what a script only speaks (kismet_talk.py); over the install's 47 missions'
  levels it finds that one and the Temple Ship's empty one. Verified in EXP-102 (no raid line after the intro or at
  the turn's end).
- F-235 (27 November, a report on Act1_IntroLevel): a baked Build stops with `[WinError 206] The filename or
  extension is too long` when it starts the relight, whose command line names every copy the Build makes in the map
  (about 53 characters each) past Windows' 32,767 characters: about 580 copies. Fixed (28 November, KB-30 out): every
  per-piece list of the relight, of shell.py and of stream_copy.py goes in a file the command names (@FILE).
- F-234 (27 November, two reports on Act1_IntroLevel): a Build stops with `no floor entry of the right shape to list
  <n> with` when it has to list a piece by the rule in an edited map building and finds no floor entry of that shape
  to copy: the template building passes over buildings that save mesh groups, and the fallback reads only the edited
  building's own entries. 40 of the install's 95 maps with buildings have no template; on 22 of them a building
  lacks one of the shapes. Fixed (28 November, KB-29 out): the entry is written from its fields, which every saved
  entry of the install's maps equals byte for byte.
- F-233 (27 November): a mesh emitter's MeshMaterial module sets the materials its mesh's sections are drawn with,
  before the emitter's own override and the mesh's own; the export read none, so CLrgScout_TheBarrens' plasma fire
  (P_Plasma_Fire_A), whose burst mesh has no material of its own, was drawn as a flat green stand-in. Fixed: draw
  version 8 (export 50) draws each section with the module's material. Not seen in the game.
- F-232 (27 November, the game-likeness plan's F1): DLC2_3_Furies' four toggleable point lights pulse by a light
  function, `(1 + sin(pi t)) / 2` every 2 seconds; the other two light functions of the install name no material.
  Fixed: export 46 carries the light function's program and the Game look pulses the light. Three maps flicker a light
  by a looping Matinee instead, which the editor draws steady.
- F-231 (27 November, the game-likeness plan's D5): a fracturing wall the map shows broken has brick chunks along its
  broken edges, an instanced mesh on the map's level volume whose saved bits draw 428 chunks on 9 maps (a chunk where
  its fragment is there and a neighbour is not: all 16,906 entries agree); the editor draws the holes without them.
  Open: a stage to draw them is planned.
- F-230 (27 November, D5): no map has terrain or the engine's other world geometry; one tutorial stream draws a box of
  BSP 3,200 units over its map; the engine's own instanced meshes are empty. Accepted.
- F-222 (27 November, the game-likeness plan's E4): of the particle modules the maps place, two are XCOM's own and
  their rules are not read: VelocityMag (555 placed emitters on 40 maps: a StartVelocityMag) and SizeByDistance (35 on
  9: a MaxDistance and a size multiplier over it). The likeness leaves them out and names them. No map places a beam or
  a trail, and one (EWI_ChryssalidHive) two ribbons, which are not drawn. Accepted.
- F-221 (27 November, the game-likeness plan's E1): the local vertex factory's see-through base pass reads its UVs
  through abs() of a literal (`mul o1, c5_abs.yyzz, v4.xyxx`), which a piece's slice refuses ("texcoord.x is made from
  more than inputs"): most see-through pieces get no program. A particle's slice reads it as the literal's size. Open:
  the same for pieces is track A's to decide (it changes what they draw, and the library's pieces).
- F-212 (27 November, the game-likeness plan's D1): a decal material's program can't be sliced yet for the decal
  vertex factory the game draws decals with (its texture coordinates, blend and depth are made from the decal's
  matrix and planes, which the slice has no input for), and the local factory's slice, which export 47 puts on the
  material's record, refuses most (2,753 of the 3,069 placed decals' materials) because it takes a literal read with an
  `abs` modifier in the vertex shader (`mul o1, c5_abs.yyzz, v4.xyxx`: the mesh's UV) for more than inputs. Open: the
  slice's work before the editor draws decals.
- F-211 (27 November, D1): what the game's decal vertex shader makes of a stored vertex (texture coordinates, a blend
  by the surface's angle, a depth along the decal's normal, the decal's tangent frame on the surface): the shader's part
  read from its bytecode; the engine's part (the decal's matrix, offsets, blend interval) worked out to fit every
  stored vertex of the install's 3,062 clipped decals inside 0..1 and the near and far planes. Which way the texture
  runs across the decal is taken from the shader's own tangent frame, not yet seen in the game. Open.
- F-210 (27 November, D1): a placed decal stores the triangles the game clipped it to on each surface it lies on (in
  that surface's own space) with the component that surface is, and takes its frame from its actor (its place, its -X
  the decal's normal): all 3,351 decal components of the install's 153 map packages read to their last byte, every
  saved frame member its actor's. A decal placed from an archetype keeps its size and material there. Fixed (export 47
  carries every decal with its parts by piece; nothing drawn yet).
- F-203 (27 November, the game-likeness plan's T-S5, EXP-100): in a Build with baking whose sun turned, moving things
  are not darkened in its shadows: a soldier is as bright in a building's new shadow as in the sun, where on a map as
  the game ships it he is about 1.5 times brighter in the sun. Not the bake's: on URB_Bar built quick with the moon's
  own direction and a pure red sun, the sun never shadows a soldier either; in one session it lit him nowhere, in the
  next everywhere, inside the bar too. The cause is not settled. Open (KNOWN-BUGS.md KB-31).
- F-202 (27 November, the game-likeness plan's T-S6): the sky chosen is built as copies of another map's dome where
  the map's own domes stood, in the chosen dome's own scale: Bar's small turned-over dome under the map (0.41 of the
  mesh) becomes a full-size one (2, 2, 2.6). Accepted: in the game (EXP-100) all below the horizon is the fog's
  colour, so nothing of it shows; the editor's view, which draws the sky with no fog, draws each copy in the replaced
  dome's size.
- F-201 (27 November, T-S6): a hidden piece that collides with nothing gets no rebuild volume (as a copy of one seeds
  no tiles, F-93): a sky dome's would have rebuilt every tile of the map. Fixed (read back offline).
- F-200 (27 November, the game-likeness plan's T-S2): the time of day is written on the map's own lights in place,
  with no bake: a Build changes only the sun or moon's actor and component and the sky light's component, the GUIDs,
  the shadow map of the level and its shadow info kept. The sun's component saves no `CachedParentToWorld`: its
  direction is the actor's `Rotation` alone. Verified (EXP-99): the game draws the new colours, the sky light and a
  turned direction on moving things; the map's baked shadows stay the old light's until a Build bakes them.
- F-198 (27 November, the game-likeness plan's T-S4): a piece with the sun on its `IrrelevantLights` (F-184) has no
  shadow map to take a turned sun's field, so it stayed without the sun. Fixed: in a Build with baking whose sun
  turned, each such piece the new sun reaches on a texel at least gets a shadow map of its own and loses the light off
  its list; on URB_Bar turned to a 16-degree sun from the west, 60 of its 314 (5.5 s), their texels as rays on 99.35%.
- F-197 (27 November, T-S4): a Build with baking whose sun turned traces every shadow map of it from nothing for the
  whole map, the debris volume's pieces included, and makes its map of the level and the lighting samples' marks
  again. URB_Bar turned to a 16-degree sun: 708 shadow maps in 28.9 s on 16 workers; their texels on the side a ray
  gives on 99.58% (99.99% away from the edges); 222 marks become 455. Fixed (offline readback); EXP-100 plays it.
- F-196 (27 November, T-S4): T-S0's yardstick for the map of the level (rays from texels' centres within 25 units)
  depends on the light's height: the game's own maps meet it on 92% (URB_Bar's moon), 18% (a 39-degree sun) and 1 to
  8% (11 to 19-degree suns). Read instead by what the map puts in shadow: the lighting samples as rays put them, the
  game's maps 52 to 97%, the baker's for the same lights within 0.2 points or better on each. Accepted.
- F-195 (27 November, T-S4): the dominant light's map of the level as Lightmass makes it: the frame from the light's
  direction (UE3's FindBestAxisVectors), the box of the map's one Lightmass importance volume, a texel of 100 units
  times the level's lighting scale, each depth the deepest of 5 x 5 rays across the texel. On all 93 maps the frame
  within 4e-7, the box within 0.002 units, the size exact; the depths within 25 units on 93 to 99% of texels on four
  of six maps lit from 39 degrees up or more (85% and 70% on the other two), 39 to 55% under 11 to 19-degree suns.
  Fixed (the baker makes it for a turned sun).
- F-190 (27 November, the game-likeness plan's B4): a baked Build's package holds only the lighting textures it wrote.
  A relit atlas is the map's own texture object written again, under the map's name; a copy's are new objects; every
  other texture a relit piece names (3 sun shadow maps in an earlier Build of URB_Bar) stays in the base map's texture
  cache in the game install, which the package's folder lacks. Accepted: the server reads those from the install's
  maps (`build_light.py`), and the page reads a relit atlas in the map's place by its name.
- F-184 (27 November, the game-likeness plan's B3): a lightmapped piece with no shadow map of the sun is wholly in
  its shadow: the dominant light is on its `IrrelevantLights`, and the game draws none of the sun on it (on the four
  maps of track H, all 696 such pieces; 28 more list it and keep a shadow map). The editor drew them with the live
  shadow map, which lit a floor under a cut-away roof. Fixed (export 45's `sunIrrelevant`; likeness 9.66 to 9.46).
- F-183 (27 November, the game-likeness plan's B0): drawing URB_Bar's lightmaps with a material of its own for each
  lightmapped part (1,109 parts, three.js) costs 1.2 to 1.5 ms of a frame of 4.5; the lightmap's own work in the
  shader costs about 0.15 ms. B0's spike measured from track H's ub-1 camera: Neutral 3.8 ms, the Game look with the
  map's lights live 4.5, with the baked light 5.7. Fixed (the game-likeness plan's B2: the materials stay shared, a
  part's lightmap in attributes of its own geometry; 4.9 ms with the baked light as with the lights live).
- F-182 (27 November, B0): what lights what in the game. The sky light lights only the `Gameplay_1` channel on every
  map that has one (67 of 69; the other 2 none), so no static piece, and is in no lightmap; the editor's Game look
  lights every piece with it. The sun or moon is drawn live with the piece's distance-field shadow map; the static
  point and spot lights are in the lightmaps; the 22,008 lights Lightmass made for glowing pieces are in no lightmap.
  A piece with no lightmap (5,533; 917 with a light environment) takes the no-lightmap base pass and a live pass a
  light. Fixed (B2 leaves the sky light and the static lights off the lightmapped pieces).
- F-181 (27 November, B0): the game's lightmap shader weights each of the three direction values by its basis
  vector's squared cosine with the material's normal (a third each for a flat normal; they always sum to one), and
  the stored scales are made for that: summed, as the baker's `relight.flat_light` does, the light is three times
  the game's. Settled against the game's shots of URB_Bar. Verified (offline, against track H's game shots).
- F-180 (27 November, B0): the baked light as the game stores it, over the 96 maps of the install's records: 95% of
  the static mesh components (108,041 of 113,579) have a directional lightmap texture, 5 a vertex one; 13,228 atlases,
  every one DXT1 and read through sRGB (none saves `SRGB`; the class default is true), a median 13.7 MB a map on the
  GPU; 79,140 pieces have a sun shadow map. Fixed (B1: export 44 carries them).
- F-177 (27 November, the game-likeness plan's T-S0): tracing every sun shadow map of URB_Bar from nothing, by the
  baker's own code on its own workers, takes 24 to 27 s with 16 workers (the Build's number on a 32-thread
  computer) and 2.1 minutes in one process: 627 components, 53 atlases, 4.78 million texels, 67.5 million rays.
  81 debris components hold sun shadow maps the baker's component reader does not take (72,900 texels). The
  lighting samples' marks write back through the fixed-size writer. The gate for the baker's T-S4.
- F-176 (27 November, T-S0): the dominant light's own shadow map of the level is a grid of 16-bit depths along the
  light over a light-space box (URB_Bar: 132 by 97, about 50 units a texel; 92% of its texels within 25 units of
  the depth traced from the map's geometry). The light writer (`native_lights.set_property`) writes the light's
  component only from the start past that grid; `native_lights.props_start` gave a start inside it. Fixed: it skips
  the grid now.
- F-175 (27 November, T-S0): the sun across the 97 base maps: 50 blue moons, 10 dim lights, 16 day suns, 15
  low suns, 3 sunsets, 3 maps with no dominant light; records Night on 58 maps, Day on 32, both on 2, None on 5;
  70 sky lights, 93 sky domes; the commonest moon (66, 69, 136 at 1.1, 81 degrees up) lights 18 maps; suns stand
  up to 56 degrees outdoors, the HQ assault maps' to 75. Fog is on in 94 maps. The curve's table and its fog and
  grade columns are in the evidence file.
- F-174 (27 November, EXP-98): the editor's fog and grade sums give the game's colours for the same members;
  see-through and unlit materials now take the fog by their blend. Verified.
- F-173 (27 November, EXP-98): a map's height fog and grade written on its WorldInfo by the Build show in the game,
  with an LWR patch level streamed in. Verified.
- F-172 (26 November, laying LWR 3.00.00 beta 18 over the LWR v3 copies; fixed 28 November): beta 18 reads a map
  pack only as a folder in `CookedPCConsole\LWRMapPacks\` with its own `XComLWRMapPacks.ini`, no longer from a card.
  Fixed: the export writes that folder and ini, Install.cmd puts it there (fixes batch plan, part B). Verified in
  EXP-101 (beta 19: the ini read, two packs side by side, a battle and its save). Its facts are in its section, after
  F-142's.
- F-171 (25 November, a user's report; cause read 26 November): a Crashed Raider mission on
  `RaiderDeepWoodsFixed`, a variant of `CLrgScout_DeepWoods` from a drop-in pack, crashed the game three times from
  an LWR 3.00.00 beta 17 campaign (builds of 0.6.0 and 0.7.0), 6.6 to 6.7 s after the battle's start-up rebuild
  began. The faults are in the writer of one viewer's sight map (exe 0x797D50, called only from 0xCF9660's loop over
  the per-viewer maps at native world data +0x8124, 0x8064 bytes each: research/native/line-of-sight.md 2.2), on a
  worker-pool thread, reading an entry whose memory was gone or past its end. The campaign's mission-start
  checkpoint never logs its finish; LWR's UFO fog (RebalanceMutator, `UFOFogLiftStart`) adds 76 viewers 0.19 to
  0.22 s after it begins. On every UFO mission in the logs the save finished first, by 0.03 to 0.10 s; the game's
  own Deep Woods in the same campaign: save +2.29 to +2.49 s, fog +2.56 s. The variant's rebuild volumes queue
  11,771 to 14,216 tiles before the save (the game's map 1,386); the start rebuild ends at +8.2 and +9.6 s in hidden
  runs against +5.97 s on the game's map, and +5.96 s on the variant with its volumes taken out of the level list.
  Maps with no UFO fog saved fine whatever their rebuild size. Direct starts (no checkpoint) never crash, and a
  quicksave cannot stand in: F10 is ignored until the intro is done. Not F-156. The race is LWR's (a guard on
  `XComOnlineEventMgr.SaveInProgress()` before adding viewers, reported); the Build's volumes reach 2 to 9 times past
  their boxes (the cube of `RebuildTileData(Origin, SphereRadius, SphereRadius)`, `rebuild_fit.fit` sizing a cube by
  the box's longest side, `merge_ranges` joining flag changes into bounding boxes). The variant with no rebuild
  volumes waits on a campaign try. 26 November 12:10: with no pack installed, the game's own Deep Woods crashed the
  same way from the same save (same fault path; 1,528 tiles queued; the fog 0.22 s after the save began, the crash
  0.16 s after the fog), after starting once the night before (save 0.20 s, fog 0.27 s after it): the race is LWR's
  on any UFO map, and a big start rebuild only makes it certain. Confirmed 26 November in the Ironman campaign: with
  LWR's `UFOFogLiftStart` patched to return before starting its fog timer (no fog viewers), the pack map's mission
  started (14,149 tiles queued; save +2.49 to +2.65 s). That save took 0.16 s with the big rebuild running, so the
  rebuild does not simply slow the save; why the pack map lost every time (the fog 0.19 to 0.22 s after the save
  began, against 0.27 s on the game map's one success) is not settled. Open (KB-27).
- F-170 (24 November, the same boat in a hidden run): a building the Build makes is cloned from one of the map's own
  floor volumes and building volumes and stretched, and nothing makes sure their brushes are boxes. On the hive map
  the floor volumes came out as a triangle and the building volume notched, so on the boat's bow tiles the cursor
  counts as outside the building, and the game cuts the whole boat away to its hold as a building hiding the cursor.
  25 of the 78 maps that can take a made building would clone a floor volume that is not a box. Verified fixed the
  same day: the Build makes every such volume a box, and a hidden run read the boat's cursor inside on every deck
  tile probed at both ends, the whole boat drawn on the top stop (KB-26 out).
- F-169 (24 November, a user's report on a boat project): over a building on water whose deck stands over a walkable
  hold, the mouse puts the cursor in the hold with the wheel on the deck's stop, where the pointer is off the deck's
  edge over the water or on something taller than the deck's floor. The game's pick rule, read from the scripts: the
  water catches nothing, walls are skipped, and a first hit lower than the stop asked is kept. Verified gone on 25
  November: what was seen came from the boat's volumes' wrong shapes (F-170); with them boxes, a game played by hand
  no longer drops the cursor into the hold. The rule stands as read, not seen to cause it.
- F-168 (24 November, research for a plan): what the game's picture is made of that the editor doesn't draw, and
  where the game's files hold it: baked lightmaps on two thirds of a map's pieces (the baker's readers decode them),
  each map's fog, colour grade and bloom in its world settings, 1,344 decals on 30 maps, sky domes, and the shaders
  for all of it in the two shader caches. Mostly built (27 November, the game-likeness plan: the baked lightmaps, fog
  and grade, sky domes, materials and effects drawn by their own shaders); the decals are left, with a plan of their
  own.
- F-167 (24 November, a user's question): a material that blends its textures by vertex colour (ENV_ForestGround
  and the other ground and terrain masters) is drawn in the editor in one of its textures, picked by name, and the
  game mixes the layers by the vertex colours: a made ground in Rocks River Vert Paint is rock in the editor and
  grass in the game. Fixed (27 November, the game-likeness plan: materials drawn by their compiled programs mix the
  layers by vertex colour as the game does; KB-25 out).
- F-166 (24 November, the clear-by-parts plan): a clear of the lights alone left the light of 39 channel-only
  lights on four maps baked into the pieces that stay (was KB-24). Fixed the same day: the Build hands them to the
  relight as taken away, and a lights clear relights. Checked offline on URB_SlaughterhouseA.
- F-165 (24 November, the clear-by-parts plan): eleven of the 99 base maps have scripts the game starts at a moment
  of the battle, with no place and no name (the alien bases' closing narration when won, the Chryssalid Hive's and
  the Temple Ship's turn-by-turn mission scripts, a pod-reveal hook on one scout map that leads nowhere). A clear
  left them on. Fixed 28 November (the fixes batch plan's C3) by the talk rule (F-245): a clear of the triggers
  switches off the events that only speak (the alien bases' closing line; the Temple Ship's turn line and ten named
  lines) and leaves the scripts that do more; the map's sight points go but five whose events start the mission.
  Verified in EXP-102 (a cleared AlienBase01 won says no closing line, across a save).
- F-161 (22 November, a report): Play in game of a project whose map a map pack had installed in the game failed:
  the play installed the build under the project's own names, which the pack's copy holds too. Fixed: a play installs
  under play names of its own (<Map>_Play). Not played yet.
- F-160 (22 November, the triggers investigation): a map's background sound is one level-loaded sound with no
  target (88 of 97 base maps, 26 beds); a bed of another map comes into a map as an asset with its nodes and waves,
  and the map's sound pointed at it reads back. Verified in EXP-94: it plays across the map and after a load; none
  plays nothing.
- F-159 (22 November, the triggers investigation): a cleared map kept its triggers, which still act (a water volume
  makes units wade where the stream was, the UFO entry narration plays on an empty field, a sight point speaks).
  Fixed the same day: the Build's clear takes them out and switches their events off, unless the project keeps them.
  Verified in EXP-94: the cleared Bar's rat events read off in the game, and its quicksave loads.
- F-158 (22 November, a user's report): a baked copy of one of the map's own pieces showed black where something
  stands on its source (a floor copied from under a staircase): a texel buried at either place kept the source's
  bake. Fixed the same day (only a texel buried where the copy stands keeps it); verified in EXP-92 (no patch left).
- F-157 (22 November, a user's report): terror civilians stand on the map's stored tiles before the battle's
  rebuild runs, and a Build left a deleted piece's floors and cover points there for the rebuild to clear, so they
  could start in the air where a UFO's floors were. Fixed the same day (the Build writes the tiles near its changes
  as the rebuild will leave them); verified in EXP-92 (2 of 18 in the air before, none of 36 after).
- F-156 (22 November, EXP-91): a built map whose tiles still named actors the Build took out of the level (a deleted
  building's floor volumes, deleted floor pieces) crashed the game on saving; the Build now clears them. Verified:
  the reported project saves, loads and saves again.
- F-155 (22 November, the diagonal cover plan): the Build writes a whole tile as the game's build would (every
  seeded tile of the install's maps comes back as baked); seeded tiles under a change are written whole, copied
  corners carry their marks, made walls and cover blocks get the finder's corners. Verified in a hidden run (six
  written corners, cover 50 with the written flags, walked on and off).
- F-154 (22 November, the diagonal cover plan): the neighbour links read from the exe, 99.96% of the bakes' links
  and every typed link worked out; the rebuild makes typed links too. Offline.
- F-153 (22 November, the diagonal cover plan's C1): the game's cover rule, worked out from a map's pieces, gives
  the 293 marked tiles it works on their baked diagonal cover exactly; the marks themselves follow no rule (a finder
  for corners a project changes takes 245 of 289 and 111 unmarked). Offline; the Build asks it of made pieces'
  tiles since F-155.
- F-151 (22 November, a user's report): a map with many copies built to hundreds of megabytes: each copy cloned its
  source's whole lightmap atlases and shadow maps, held inside the map uncompressed. Fixed the same day (a copy's
  textures the size of what it reads): the reported project 340.8 MB to 55.8 MB, every copy's texels the same;
  verified in EXP-91 (looks as before, 275 MiB less in textures, about 300 MiB less private memory).
- F-149 (22 November, a user's report): a tile the battle rebuilds loses its diagonal cover (the seeds are read by the
  map's full build alone). Fixed and seen in the game for the tiles an edit's own tiles do not hold (a grown
  CSmallScout_Farm keeps 7 of 8, the eighth taken by the game's own rebuild round a Meld canister) and for a tile next
  to an edit; a tile an edit stands on, and copied slanted walls, since F-155.
- F-148 (22 November, a user's report): the train station's far gable wall never hides with its roof; the map saves it
  with no collision, so no floor lists it, in the game's map and in a build alike. Fixed (28 November, project schema
  11): the Flags group's Hides with its building's floor lists such a piece with the floor it stands in. Verified in
  EXP-103.
- F-146 (21 November, EXP-90): a made wall standing inside a tile row takes those tiles (the game's occupancy box);
  the editor reads and says it since 22 November (offline), not played since.
- F-147 (21 November, EXP-90): a made floor is a tile's floor only where it covers the tile's centre (the game's floor
  trace); the editor says which tiles since the same night (offline), and a turned floor's cursor floors stand in
  steps; EXP-90 run 2 (22 November) read the turned floor's cursor over the steps as in run 1; the fractional
  floor's tiles not played since.

- F-143 (20 November, EXP-88): a cover block grouped with a made wall keeps its cover when the wall's columns break
  (the block is invincible and the columns reach it only by damage); a prop in the same kind of group goes.
- T-49 (20 November): Furies (`DLC2_3_Furies`, which LWR stores uncompressed) didn't build in 0.6.0; fixed offline
  (an uncompressed map is written in the compressed maps' layout), the built map not played.
- T-47 (a new case, EXP-83 run A, 19 November): a soldier whose tile on a map roof broke away under her (the roof
  let break further) stayed at roof height through the aliens' turn, with no log line about her, and went down only
  when ordered to move. On a made floor (EXP-76 run E) the game had put the soldier on the ground at once.
- F-119: a moved landing left the grounded Skyranger's dust effect (Bar's `Emitter_0`) where the landing was; fixed
  offline in export 35 (18 November: the dust is the Skyranger's `dust` and moves with it); not looked at in the
  game. Under Long War the mutator destroys that dust on every load anyway (F-120), so this matters for plain EW.
- F-117, F-118: a variant replacing Commercial Alley Redux now keeps the first mission's record name, and Replace
  comments out only the base map's records the variant has records for, so the first mission always has a map
  (fixed offline, 17 November); not played in a new campaign.
- T-42: custom visible walls and terrain have a credible route from the generated cover-box writer, but need a
  general mesh/collision writer and fresh lighting. The farm ramp is an ordinary static mesh; native-style custom
  fracturing is a separate gap (EXP-66, read-only audit, 16 November). 17 November: a fracturing wall made from
  numbers is built (branch `fracturing-wall-poc`), and EXP-67 passed its look and its break in the game: the
  proof of concept worked (one tile at its doorway: F-116). Built since: made walls, floors and ground in the editor
  (the custom geometry plans, played in EXP-73 to EXP-84, on main since 19 November).
- F-116 (the doorway part): a one-tile doorway with no door gives cover toward its sides, by the game's own rule; a
  door in it is not tried.
- F-113 (its sight part): whether a hidden high cover block stops sight at eye level is unchecked; in EXP-59 run 1
  a soldier saw and shot across a one-tile wall, most likely by leaning round its ends.
- F-55: rebaking and whole-map dynamic lighting have credible routes, but need native-data/rendering proofs
  and fidelity/performance checks (EXP-15; separate lighting research).
- T-10: a UDK-free patch builder is plausible from compiled templates, but still needs a writer and in-game
  qualification (EXP-12; dependency-replacement assessment).
- F-48: editor placement must be qualified by piece recipe; source maps use off-corner pivots and non-cardinal/full
  rotations, while current tools impose additional limits (EXP-09, read-only audit). EXP-11 run 1: static pieces
  with full rotations and off-centre pivots stand exactly as posed, and the places moved or deleted pieces left open
  up (run 2).
- F-49: a piece lifted a level (64 units) above the floor gives no cover there (EXP-11 run 1). The viewer marks such
  pieces.
- F-50: effects the map placed around a piece (emitters, lights, decals) stay behind when the piece is moved or
  deleted (EXP-11 run 2: the fog pod's green smoke).
- F-51: Temple Ship's doorway walls aren't drawn in the lab: in the test slot (EXP-14 runs 1 and 1b, also unedited)
  and in the real mission from a tactical save (run 2). Run 3 checks a normal start from the HQ.
- F-52: copies looked bluer than the map's baked pieces (EXP-14 runs 1 and 4). The cause is Temple's sky light, a
  units-only fill in `CompositeDynamic` that every light environment takes. Fixed (run 7); the default for every
  copy and spawned piece since run 8 (`XComMapEdSkyFree`). Damage brought it back (runs 10 and 11). Since run 12
  the sky light is moved to the units' channel instead: passed in the game (a grenade keeps the tone, the soldiers
  look normal).
- F-53: the psi device copies give no cover at their ends (EXP-14 run 1). This is likely the piece's shape and
  lower lean; the sides are not yet checked.
- F-54: copies made after loading a tactical save from before the patch don't block or give cover (EXP-14 run 2).
  The save's own tile data replaces our rebuild. A fresh start works (run 4); check variants that way.
- F-45 again: no Build variant had a dropship intro (EXP-20 run 8). Verified in EXP-20 run 9: the Build streams the
  variant's own intro copy (`intro_copy.py`), and the Skyranger lands.
- F-59: Builds of maps other than Bar and Temple Ship (several records and intros, no `TriggerVolume_0`, pieces that
  cast no shadow) are fixed offline; a copy's rebuild volume cloned from another volume class is still to be played.
- F-77: on Act1_IntroLevel a rebuild volume is cloned from its lightmass importance volume; EXP-30 run 2 played the
  build (the car gone), standing on its tiles not shown (the grid's edge).
- F-78: Act1_IntroLevel alone crashed with no record; Play in game now puts a copy of its record in (offline), EXP-30
  run 3 to play.
- F-68: fragments with no toughness start at 1 HP according to the native code. F-423 verifies custom HP and
  protection in battle on made walls and props.
- F-69: fracturing pieces of their own (walls, storey floors) build since 9 November, their fragment columns carried
  with each copy and its neighbour and door listings kept only for pieces copied by the same move; EXP-28 run 1
  passed for a wall with its doors, a moved counter section and a deleted wall. Still to play: a wall's copy against
  other walls, and a copy moved by a storey.
- F-70: physics props build since 9 November as clones made in the map; Bar's corpses show in the game (EXP-28
  run 1). What their tag `deleteme` is for, and a clone that isn't a corpse lying flat, are open.
- F-71: a floor's copy gets floor only on tiles with standing room over them (EXP-28 run 1: 4 of 10 tiles, the rest
  under an air duct); since 28 November (export 51) the compiler warns of a flat piece under one of the map's own
  pieces too, by the map's static flags.
- T-20: a quick build (no bake) matches a full build everywhere but the lighting, offline; still to play one.
- T-26: a copy of a piece lit per vertex (CLrgScout_Stonewall's vine, Temple Ship's four door volumes) builds
  since 9 November but keeps its original's light: the relight writes textures only. Not played.
- F-06: LWR's landing zone can land the squad on our objects.
- F-85: LWR can replace the landing, pod and Meld points at battle start, and choose a scripted drop-in point
  when its action fires. EXP-43, EXP-51 and EXP-53 cover some of these paths.
- T-31, T-32: pieces from other maps look feasible by copying a piece and what it depends on into the map (the
  game's art is the same in every map, its shaders and textures shared); measured offline on 11 November. The
  transplanter is built, passes its offline test on every base map (T-31), and two plain props of other maps played
  in URB_Bar (EXP-37, quick build). Built since: pieces from other maps are in the editor's Add panel (the
  cross-map assets plan, EXP-37 to EXP-42, on main since 13 November).
- F-14 follow-ups: objects without glass have no way to start a fire yet. Our glass columns now log as damaged but
  never destroyed; check that broken windows still update line of sight.
- Fixed but still to confirm in game: F-05 (canisters and pods avoid our objects).
- EXP-07:
  - F-19 and F-20 (the hider skipped most of the bar) worked in run 2.
  - F-22 and F-23 are verified in run 3: the bar can be taken out of play completely, and a save and reload keeps
    it out.
  - F-25 (line of sight) and F-26 (a hidden door's "open door") are verified in run 4. Step 2, the hide test, passes.
  - F-27: the cutaway re-shows some of the switched-off bar's effects. It's caught by the hider's check, which now
    runs all mission.
  - F-21 (no roof and no way up once the bar's volumes are off): the likely cause is that the map-wide cursor volumes
    were taken out. The hider keeps them since step 3b; still to confirm.
  - F-24 (baked shadows left on the ground) is accepted for now.
  - F-28 (copied fractured walls render black) is fixed in run 4: the wall needs its own light environment.
  - F-29: copied walls let line of sight through wherever their tiles were empty in the map's baked data. The
    rebuild queues only tiles whose baked flags already have one of the low 12 bits (found in the native code).
    Verified in runs 11 and 12: patchtool seeds those bits in the lab's copy of the map at deploy.
  - F-30 (a moved ladder can't be climbed) is fixed in run 21: copies now take `bPathColliding`, so the copied
    roof is floor up to its edges, and the patch's hidden ladder gets its climb. F-33 (a door kicked twice) came
    back in run 20 from the hidden double door; run 21 moves hidden doors and ladders under the map (to confirm).
  - F-36 (a hider hid the copied doors) is verified in run 28 (the doors are in). F-37 (copied doors are
    must-destroy) is fixed in run 29, but they still couldn't be opened. F-38 (copies never enter `_Pristine`, so
    neither doors nor windows work) and F-40 (`bInteractive` not copied) are verified: doors in run 30, windows in
    run 31. F-41 (cars off the tile grid block their end tiles) is fixed in run 32, to confirm. F-39 (a ladder's mesh copy took its foot tile, so no climb) is verified in
    run 30.
  - EXP-08:
    - F-46 (a gap in the ground meshes still has floor in the tile data, so units path across it) is open, set aside.
    - F-47 (a copied second floor gets no floor tiles) is open, set aside: run 3b's fix (no ceiling
      beams) didn't help. It is a script copy's: a floor copy made in the map, as the editor's Build makes it, gets
      floor tiles at a new level (EXP-27 run 1, 9 November).
    - F-43 (pieces at the play area's edge stay when a box hides the play area) looks fixed in run 1: no edge pieces
      in the run's shot.
    - F-44 is withdrawn: the corpses come with the pods.
    - F-45 (no dropship intro on a renamed map: the landing prefab's pieces, then the map-name switches in
      `CIN_DropshipIntros`) is verified in run 1c.
  - F-31 (the new building's roof doesn't cut away) is open: pawns do register inside the new building (run 16), so
    the cause is further on. F-32: a small copied piece can be lit unlike its neighbour.
- F-100: a map grown as it is had no floor over the map's own scenery in the new area: the scenery outside a play
  area has its collision turned off (the intro+ build, 13 November). Fixed offline the same day (the Build
  turns it on for the low pieces in the new area); to confirm in the game.
- F-102: Temple Ship's arches can't be clicked: Firaxis set `bIgnoreFor3DCursorCollision` on them. Turned off with
  the editor's Mouse picks it and played (EXP-60, 16 November): the arches can be clicked and stood on. Open: whether
  the floor under an arch can still be clicked where the arch's top is in the same cursor storey.
- T-37: a full build of a map grown with nothing else stops in the relight (`--receivers-near needs an edit`); a
  quick build, or a grown grid with anything made in the map, builds (16 November). Fixed (28 November, KB-2 out): a
  grown grid takes the lighting-unchanged route, and the copy tool starts no relight that has no edit.
- F-114: the five piece flags (walking, cover, sight, floor, mouse) read from the game's scripts, its class defaults
  and every listed map (16 November); the editor's Flags edits them. Played: Mouse picks it on, on Temple Ship's
  arches (EXP-60); every flag off on a statue and its plinth, walked through and not picked (EXP-61); each flag alone
  on copies, a door, a ladder and a hedge (EXP-62). Blocks walking on a low piece stops no one: the editor says so
  (`flags-low`). Open: a prop's gate on a tall prop, a ladder's cover and a door after opening it are not played.
- F-115: the test squad's records follow the scripts (body from the armour, LWR's scanner and smoke charges in perk
  entries, units 7 and 8 behind the landing points). Verified in EXP-64 (16 November, LWR): the default six, two
  SHIVs, a MEC with both modules, the grapple, the four grenade kinds, flight, squadsight, eight units on a map and
  in a prefab test, and a save and load all passed. Plain Enemy Within's soldiers-only squad is not played.
- F-111: cover, step-outs, flanking and sight inside sight radius come from the tiles' data alone (read 15
  November, checked against baked data). Not compared with a battle yet: one short run of a soldier on a known
  tile would settle the sight walk.

## Map making

### F-407 · A stored high cover word lacks a lean predicted on readback

**Fixed** (formerly KB-97, [EXP-163](experiments/EXP-163-map-checks.md)). A pieces clear shared
one rebuild volume but omitted removed props from the startup tile selection. An old cover point on a
retained floor could survive until the battle rebuilt it. Startup checks now include those bounds and
old cover points within reach. The rebuilt site had no remaining lean disagreement.

### F-406 · Long War falls back to the original landing without its frame

**Verified** (15 December 2026, [EXP-161](experiments/EXP-161-landing-frame.md)). A deleted frame
prevented the landing mutator placing a requested zone. With zones set the compiler now keeps a held
frame and reports the override. An unheld landing can still be taken out whole. Rebuild older projects.

### F-401 · Two files can be different baselines at the same revision

**Fixed** (formerly KB-92, [EXP-158](experiments/EXP-158-mapmaker-review.md)). In
[project transfers](../tools/mapmaking/project_patch.py), `run_fetch` spots a change in the hash
and the baseline archive now keeps both files by hash. Carry and put compare that hash alongside the revision.

### F-402 · Project approval does not identify the reviewed copy

**Fixed** (formerly KB-93, [EXP-158](experiments/EXP-158-mapmaker-review.md)). Each invocation of
[`publish` or `put`](../tools/mapmaking/project_patch.py) reads the current workspace file.
The reference binds approval to the editor, project, baseline, proposed content, output names and picture.
The same module's prefab import already checks a proposal reference.

### F-403 · Two ways to move a piece disagree about an open workspace draft

**Fixed** (formerly KB-94, [EXP-158](experiments/EXP-158-mapmaker-review.md)).
[`patch apply`](../tools/mapmaking/project_edits.py) checks for a local draft.
[`run_patch`](../tools/mapmaking/project_patch.py) now checks for drafts too. Both require no drafts at save time.

### F-404 · Pooled starts hide a disconnected landing zone

**Fixed** (formerly KB-95, [EXP-158](experiments/EXP-158-mapmaker-review.md)).
[The play checker](../tools/mapmaking/play_checks_map.py) now separates the zones in both
`check_landing` and `Places`. The result gives reach per zone. A route can name one zone or require all of them.

### F-405 · The run listing drops coverage information

**Fixed** (formerly KB-96, [EXP-158](experiments/EXP-158-mapmaker-review.md)).
[Run records](../tools/mapmaking/map_runs.py) keep `complete` and finding counts in
`Run.note_check`. The listing now retains those details in JSON and labels incomplete checks in the human summary.

## Rendering

### F-417 · The opening page used to render deleted originals before reading the project

**Fixed** (17 December 2026, [EXP-171](experiments/EXP-171-saved-project-opening.md)).
The earlier page fetched the map's materials and compiled the full scene before asking for
the saved document. The updated page reads it with the layout. For a matching source,
unambiguous saved deletions can skip their drawing work in Neutral. Original geometry still
supplies exact placement and floor data. The Game look uses the original parts to calibrate
its light. On a schema 14 partial clear the median first open went from 5.33 to 4.26 seconds.
Projects dominated by made pieces also benefit from overlapping their geometry requests.

### F-414 · Movement and sight limits in Tactical Preview

**Verified** (15 December, [EXP-167](experiments/EXP-167-tactical-limits.md)). LWR showed
8.6 Mobility for internal mobility 13. The soldier's movement limits were 13 and 31.
All nine destination bands matched the preview, including an unreachable tile whose
integer path cost equalled the dash limit. Use the out-of-range flag as well as the band.
On a clear lane the target was available at 17 tiles and hidden at 18. Raising either
unit three levels cleared an obstruction, and an elevated target lost the ground cover
penalty. Occupying the predicted left step-out blocked the bridge shot until the other soldier left.

### F-413 · Cover for a shot and the shield at rest

**Verified** (15 December, [EXP-166](experiments/EXP-166-tactical-preview.md)).
With two facing sides of different heights on the same tile, changing the attacker changed the
shot breakdown between full and partial cover even while the shield icon stayed full. Read the
breakdown for the selected shot. The step-out log at selection can also differ from an earlier
flank check at placement. The preview keeps its native prediction apart from the live list.

### F-412 · Bone textures on discarded skinned copies

**Fixed** (15 December, [EXP-165](experiments/EXP-165-editor-performance-checks.md)).
The unexplained 28 textures per mixed Bar paste in EXP-164 belonged to cloned skeletons. Each
kept its own bone texture after removal. [Scene removal](../tools/viewer/web/scene_pieces.js)
releases just those allocations. Five paste and undo cycles reached the same renderer counts
and redo recreated all 28. The static copy issue in F-408 had a different owner.

### F-411 · Pack notes in a short window

**Fixed** (formerly KB-101, [EXP-164](experiments/EXP-164-editor-performance.md)).
At 800 × 600 the Project manager's side column needed 375 px in 356 after expanding the notes.
Only the top of the export button showed. The [short-window rules](../tools/viewer/web/style.css)
now let the selected projects scroll in the available space. The [browser check](../tools/viewer/tests/browser_documents.py)
verified the whole button and keyboard access with 60 projects, 59 notes and one skipped project
at 800 × 600, 1024 × 768 and 1280 × 800 with normal and enlarged text.

### F-410 · Stale height under a light

**Fixed** (formerly KB-100, [EXP-164](experiments/EXP-164-editor-performance.md)).
[Light guides](../tools/viewer/web/lights_wiring.js) now raycast against current geometry and
clipping instead of reusing a rounded position. In [EXP-165](experiments/EXP-165-editor-performance-checks.md)
all three guide tips followed the supports down and returned to their previous heights on undo.

### F-409 · Light guide resources

**Fixed** (formerly KB-99, [EXP-164](experiments/EXP-164-editor-performance.md)).
[Replacing a guide](../tools/viewer/web/lights_wiring.js) now [releases its lines and materials](../tools/viewer/web/lights_view.js)
and the reach outline. Sixty alternating point light picks added zero renderer geometries in
[EXP-165](experiments/EXP-165-editor-performance-checks.md), down from 180.

### F-408 · Discarded meshes after Game lighting

**Fixed** (formerly KB-98, [EXP-164](experiments/EXP-164-editor-performance.md)).
[Baked lighting](../tools/viewer/web/baked_light.js) now releases detached added parts and their
lighting buffers. In [EXP-165](experiments/EXP-165-editor-performance-checks.md) repeated undo
and collection held at 100 surviving copies, matching fresh Neutral, instead of reaching 800.
F-412 records the separate bone texture fix.

### F-01: A borrowed mesh renders flat grey
**Verified** (EXP-05, try 2 in game, 22:02).
- Cause: the mesh alone comes without the materials the map assigns.
- Fix: copy the materials from the source actor or archetype too (`SetMaterial` per slot).

### F-02: Spawned copies of destructibles render black
**Verified** (EXP-05 run 5, 23:04).
- Cause 1: a straight copy of the archetype keeps `bUsePrecomputedShadows=TRUE` (from `StaticMeshActor`) with no
  lightmap of its own. The flag is `const` in script, and the game's `ForceDLELighting` doesn't change it.
- Cause 2: level actors don't tick (`bTickIsDisabled`), and an actor that doesn't tick doesn't tick its components,
  so the light environment never computes any light.
- Fix: `XComMapEdDestructible` (in `XComMapEd`). Its defaults turn the precomputed shadows off and give it a dynamic
  light environment, and it ticks.

### F-03: Paint per object
**Verified** (EXP-05 run 5).
- Fix: set `TintColor` and call `UpdateTintColor()` on both the car and its glass.

### F-400 · The Quarry queued more than 42,000 tiles under its terraces
**Verified** (15 December 2026, [EXP-159](experiments/EXP-159-quarry-rebuild.md), formerly KB-91).
[The Build](../tools/bake/rebuild_ground.py) now keeps the stored data inside solid terrain
where the ground plates fill a column from the bottom. The two Quarry variants each shed over
31,000 startup tiles. In direct battles on both, time from intro end to control fell from about
10.4 to 6.1 seconds. The camera still waits for the remaining work. The landed battle also
resumed from a new tactical save. Rebuild old packages to get the change.

As found on 14 December ([EXP-157](experiments/EXP-157-quarry-intro-wait.md)).
Three direct Quarry Crash launches reached the HUD check about 8.4 to 8.6 seconds after the
intro and returned control in 9.9 to 10.2 seconds. The battle fades to black and waits for
remaining tile work. [The package reader](../tools/bake/native_copy.py) reproduced the
log's 80,645 tiles. Of those, 42,065 were occupied tiles below the ground plates with no
movement links. Both full builds that day had similar queues.

### F-399 · Kismet can still toggle a decal after clearing the level
**Verified** (14 December 2026, [EXP-155](experiments/EXP-155-frostbite-reload.md)
and [EXP-156](experiments/EXP-156-cleared-actor-audit.md), formerly KB-90).
In LWRExtended v4, Frostbite Cove's level actor list lacks 12 movable decals still targeted by
26 Kismet object variables. On two loads the faulting actor matched `DecalActorMovable_3` by
instance number and exact location. Its world pointer was null in `SetForcedInitialReplicatedProperty`.
Emptying only those variables restored the same turn twice with LWR 3.00.00 unchanged.
[The build](../tools/bake/native_copy.py) used to clean scripts before `clear_level` removed decals.
[Kismet cleanup](../tools/bake/kismet_cut.py) now compares the original and edited actor lists
after removals and checks the written package. All 13 rebuilt projects passed the reference scan.
The follow-up full builds of the 12 non-test maps also passed. The reported save resumed on the
final Frostbite Cove package. Older packages need rebuilding or a matching repair.

### F-398 · A landing zone was warned of as outside a grid that starts a hair over its ground
**Fixed** (14 December 2026; read from the compiler on a map an agent made, not played).
On a game map whose tile grid starts 0.00003 units over height 0, cleared to a smaller grid, the compile warned
`landing-outside` for every landing zone, the map's own too: the zone's frame stands at height 0, and the check held
each point of the zone to the grid's bottom exactly. The build's own reading reached all six landing tiles. The check
now takes a ground up to a unit under the grid's bottom as in it, the allowance the same check already gives a
floor under a level's start (`mission_edits.py`); a zone a storey under the grid is still warned of.

### F-397 · Eight more wall ends block the lean
**Fixed in the active projects** (14 December 2026, [EXP-153](experiments/EXP-153-corner-scan.md)
and [EXP-154](experiments/EXP-154-corner-fixes.md), formerly KB-88).
The forward check at offset 68 caught the ends of eight walls at Atrium Mall and Whiteout
Office Park. Trimming those ends by six or eight units restored the leans. Adjusting Scout
panels restored seven more in Forest Railway, its crash variant and landed Red Cut Quarry.
All 15 sides worked in the offline sight check. No other cover flags changed.

### F-396 · The Snow Outpost garage blocks the lean at both ends
**Fixed in the active projects** (14 December 2026, [EXP-152](experiments/EXP-152-snow-outpost-lean.md),
[EXP-153](experiments/EXP-153-corner-scan.md), formerly KB-87). The landed and crash projects
now give the garage both leans. The two Quick Builds also restored leans at the server hall,
guard booth and pump house. Earlier packages keep the old layout until rebuilt.
The two end tiles have full cover toward +Y but no step-out in six packages. The lateral checks
clear the wall and the next tile has a floor. The forward check passes through the corner where
the window wall meets the side wall. At the truck end it would clear just two units farther out.
Moving the joint inward by 8.95 units on copies restored the lean in both Quick Builds.

### F-395 · A prefab's measure boxes a made wall, floor or ground shape by its donor's mesh
**Fixed** (14 December 2026; it was KB-77). The measure boxes a made wall, floor or ground shape by its own numbers
(`prefab_bounds.made_box`: the compiler's `made_wall_along` and `stacked_heights`, `slab_heights`, `ground_box`),
placed as a made shape was already, where its donor's component stands at scale 1. Checked with the real library
on a workspace's server: the freight yard's two ground patches, each alone at the origin, measure 64 by 64 tiles
(6,144 units square) and 19 by 13 (1,824 by 1,160), their own numbers. As found:

`prefab_bounds.measure` (the editor's `POST /prefabs/size`, and the size a saved prefab is given) reads a made
shell's own box (`made_shell.local_box`) but sends every other piece with `generated` numbers down the plain copy's
branch: the donor component's mesh, placed as the piece is. A prefab of three copies, a made wall 6 tiles long and a
cover block, laid out from its corner on 6 by 4 tiles, measured 12 by 10 tiles with bounds from x -576: the wall's
donor is a long wall section whose mesh runs both ways from its pivot. The compiler boxes the same pieces by their
numbers (`compiler_tables.world_box` with `along`; `frac_slab.local_box`, `ground.local_box`), which is what the
measure should use. Not played: a size is an editor matter.

### F-394 · A tall grid can fail before the first soldier takes a turn
**Open** (13 December 2026, [EXP-150](experiments/EXP-150-quarry-heights.md), KB-76).
An 86 × 80 × 21 quarry failed twice with a landed Scout and once with a crashed Scout. All three
launches passed the spawn searches. On the landed layout changing only the height to 18 preserved the
extracted movement and cover data and reached player control. The exact limit and cause are unknown.
[EXP-160](experiments/EXP-160-startup-grid.md) on 15 December reproduced the crash at 21 and reached
control at 18 through 20. The editor warns from 21 levels. Other dimensions may behave differently.

### F-393 · A flat top on a level boundary can be absent from the initial floor data
**Fixed** (13 December 2026, [EXP-150](experiments/EXP-150-quarry-heights.md), KB-75).
On 15 December flat faces began including the level starting at their height.
[EXP-162](experiments/EXP-162-startup-readback.md) verified all six starts on the isolated plate.
The drawn box of a top-only plate at Z 832 on a grid starting at 192 gives `changed_tiles` a first
level of 10 and a last level of 9. The floor trace hit its solid under the landing, yet all six
starts lacked stored floors. At 832.5 the box includes level 10 and all six starts worked.

### F-392 · A kept floor can still link to a neighbour's old level
**Fixed** (13 December 2026, [EXP-148](experiments/EXP-148-river-scout-cover.md), KB-74).
On 15 December the initial pass began rechecking plain steps into a column whose floor changed levels.
The regression test checks the new route and the encoded bytes of every unrelated link.
[EXP-162](experiments/EXP-162-startup-readback.md) verified both directions on both rebuilt variants.
After a rock shelf moved up six units, the standing tile at (40,5) moved from level 0 to 1. The package
still lists a plain step from (40,4,1) to (40,5,0), which no longer has the floor flag. Its new neighbour
at (40,5,1) has the correct step back. The initial link pass (F-386) fills empty lists and keeps existing
lists on floors that stay in place. This matters for checks made before the battle rebuilds movement.

### F-391 · A floor bit without a height stopped builds on a grown grid
**Fixed** (13 December 2026, [EXP-148](experiments/EXP-148-river-scout-cover.md)).
The new strip of a grown `LSmallScout_River` inherited floor flags from the common tiles on each level.
Some had no floor record. The initial movement pass (F-386) tried to sweep a diagonal to one and failed
adding 24 to the missing height. The [link pass](../tools/bake/start_tiles.py) now masks those floor bits
in the predictor's copy after applying the edits. Both unchanged variants and both terrain tests built.

### F-390 · A riverbank can cost a Scout wall its cover or its step-out
**Verified in battle** (13 December 2026, [EXP-148](experiments/EXP-148-river-scout-cover.md)).
At the outer end of the wing the soldier had full cover but no step-out. The stored cover point lay
37 units below the ground to the side. Raising the rock shelf put the cover point at the surface and
restored the step-out. At the other wall a ramp less than a unit above the flat floor cost two tiles
all their cover (F-81). Extending the flat bank four units over the ramp restored it.

### F-590 · At its first break a fracturing piece draws every slot in its destroyed material, where it has one
**Read** (18 December 2026, offline: a copy of the game's executable, read-only, and the script packages' property
chains; the asset library plan's audit A5; [evidence](evidence/asset-library-a5-destroyed-materials-2026-12-18.md)).
- `DestroyedMaterials` is Enemy Within's addition to `Engine.FracturedBaseComponent` (an array of materials at the
  component's +0x334), switched on by its `bUsesDestroyedMaterials` (bit 8 of the dword at +0x300).
- The component's `GetMaterial(slot)` returns `DestroyedMaterials[slot]` when that flag is on, the slot is inside the
  list, its entry is set and any fragment is hidden (the mesh's fragment count differs from the visible count).
  Otherwise it returns `Materials[slot]`, else the mesh's material for the element. So the whole piece swaps at the
  first break, slot by slot, and a slot with no entry keeps its intact material.
- The list is made in the editor (one function makes `<material>_Destroyed`, an instance with the `Damaged` switch on,
  or takes the material itself where it has no such switch), not in the battle: in a cooked game that function only
  logs that it can't, and nothing in the executable reaches its one caller. No script reads or writes the list.
- **What follows:** a made piece given a material by name must write that slot's entry too, or a break shows the
  donor's look on it (F-592).

### F-591 · The game's destroyed materials are `_Destroyed` children with `Damaged` on, the material itself, or none
**Measured** (18 December 2026, offline: [`audit_destroyed.py`](../tools/upk/audit_destroyed.py) over the 152 Firaxis
packages; [evidence](evidence/asset-library-a5-destroyed-materials-2026-12-18.md)).
- Only `FracturedStaticMeshComponent`s save a list: 1,328 placed (828 deco pieces, 500 plain fracturing pieces), 123
  more take one from their archetype, 89 archetypes. `XComDecoFracLevelActor`'s class default switches it on (all 959
  placed deco pieces); plain `XComFracLevelActor`s save it on themselves where they use it (535 of 2,639).
- Of 9,605 slots: 4,209 have a twin (the intact's name with `_Destroyed`, an instance of it with `Damaged` on: 229
  distinct, all instances, mostly BLDG_Enterable, BLDG_Accessories and BLDG_Floors); 1,390 have the intact material
  itself (the inside faces' destruction material and PROP instances); 20 another; 3,986 none (glass, every ALIEN base,
  vehicles, and every piece with the flag off).
- A list is as long as its mesh's elements (1,415 components) or one short (122, the last element left out); never
  longer. 44 of the 152 maps hold one.

### F-592 · A made piece keeps its donor's destroyed materials, so a slot given another material would change at a break
**Read** (18 December 2026, offline: the Build's code, `native_copy.clone_assembly`, `frac_walls.add_walls`,
`wall_faces.materials_list`; F-590's rule; EXP-110's break agrees).
- A made wall, floor or roof is a clone of its donor and keeps its donor's `DestroyedMaterials` and flag: a wall in the
  donor's own look swaps to the donor's twins at a break, as the game's walls do. A face showing another look has that
  look's slots appended to `Materials` alone, past the list, and keeps its intact material after a break (EXP-110: both
  faces kept their look round the break).
- A slot given a material by name with the list left as it is would draw the named material until the first break and
  the donor's twin after it. **Rule for stage M2's Build:** write the slot's entry with the material's own twin where the
  game's maps give it one (the index's `twin`), else leave it empty (the intact material is kept, as the game's own
  "same" entries do); grow the list to the slot. EXP-193 builds both and the hazard side by side.

### F-593 · Stage M2's audit A5 tool and what it leaves unread
**Read** (18 December 2026, offline).
- [`tools/upk/audit_destroyed.py`](../tools/upk/audit_destroyed.py) (a research tool, not shipped) reads every
  donor map in about ten seconds and writes the counts of F-591 and the class defaults of the components' flags.
- Not read: whether the vertex colours the game paints round broken fragments (`bUseVertexColorDestruction`) confine a
  twin's `Damaged` look to the break's surroundings; plain Enemy Within's `XComGame.upk` default and executable (the
  same rule is expected: the Firaxis maps are the same and Long War Rebalance ships the same default).

### F-594 · A lit piece needs a material marked for static lighting; the fracturing mark is not checked
**Read and measured** (18 December 2026, offline: a copy of the game's executable, read-only; the material index over
the install; [evidence](evidence/asset-library-m2-fitness-2026-12-18.md)).
- In the cooked game the engine's check of a material's usage (`UMaterial::SetMaterialUsage`, at `0x008D1200` in the
  copy read) logs "Material %s missing %s=True!" and answers no where the flag is off, and the caller then draws the
  engine's default material (the editor sets the flag instead). The static lighting usage is asked by four functions
  of the renderer; the fracturing usage is asked by one function only, not on the fracturing mesh's drawing path
  that was read (inferred, medium).
- The maps agree: of 3,630 materials drawn on placed plain or fracturing meshes, 3,617 have roots with
  `bUsedWithStaticLighting`; the 13 without are effects and interface materials. Of 320 drawn on fracturing
  components, 204 have roots without `bUsedWithFracturedMeshes` (F-430 found it of the candidate bases).
- **What follows:** a made piece (lightmapped) is refused a material whose root lacks the static lighting usage (573
  of 5,025, effects and interface materials); the fracturing usage decides nothing. EXP-193 puts one such material on a
  wall to see it (the expected failure).

### F-595 · Of the game's 5,025 materials, 2,954 can be offered on any made piece
**Measured** (18 December 2026, offline: [`material_fit.py`](../tools/viewer/material_fit.py) over the material index,
version 2; [evidence](evidence/asset-library-m2-fitness-2026-12-18.md)).
- Offered on each use (a made shape, a ground shape, a made wall or floor) 2,954; refused 1,906 (a map's own instance
  1,333, no static lighting usage 573, no copy can be brought 1); unknown 165 (the root in no map read).
- Evidence: on a plain piece 236 played (PROP_Objects with no permutation, EXP-146, Long War Rebalance only), 1,894
  drawn so by the game's maps, 824 inferred; on a fracturing piece 308 drawn so, 2,646 inferred (one vertex factory
  draws both, F-430, F-594). 236 have a destroyed twin.
- Notes on the offered ones: cut-out 1,265, no repeat to tile by 931, unknown repeat 660, see-through 315, ambiguous
  repeat 318, painted 284, unlit 237, two-sided 209, a band 46.

### F-596 · Game materials by name build on made walls, a floor and a ground shape (EXP-193's trial, not played)
**Built offline** (18 December 2026; a private trial through the Build's `materialSlots` hook, quick and baked, on
URB_Bar's car park; nothing seen in the game yet: EXP-193 plays it).
- 22 made pieces: 18 walls in the outside wall's look (ComKit Wall_ExtCROWN_384A), two floors, two ground shapes, each
  case beside a twin with its look's own materials. Named on their slots: a ground material (ENV_Terrain) and a
  PROP_Objects instance on walls' faces, a BLDG_Enterable brick, a material F-594 refuses (the expected failure), a
  brick with its twin on the faces and a concrete on the inside faces under three `DestroyedMaterials` choices (A5's
  rule, none, the donor's left), the map's own inside wall material on an outside face, a tiling brick on a long wall
  and across a join, a dirt material on a floor's top, a stucco on a ground shape.
- `material_source` chose a holder for each of 13 paths (two the map's own), rejected none, and brought them from 10
  maps in one closure each: 106 objects, 197,440 bytes, 74 reused from the map; two of them brought their root masters
  (ENV_Terrain 34 objects, ENV_ForestGround 31). The baked map is 24.6 MB (17.6 MB quick).
- Read back, every piece's `Materials` and `DestroyedMaterials` are as asked slot by slot, the twins' as their donor's;
  a made wall has its look's six sections (slot 5 the inside faces), the floor two (top and edges, underside), the
  ground shape one with triangles (slot 2). The outside wall's donor saves no `bUsesDestroyedMaterials` (its class
  default, on); the floor's donor saves it on.

### F-463 · A material's world repeat belongs to its uses, not to it alone
**Measured** (18 December 2026, offline: the material index over the whole install, audit A2;
[evidence](evidence/asset-library-m1-index-2026-12-18.md)).
- Of the 3,692 materials with a path of their own, 1,000 tile with a repeat their uses agree on (within a factor of
  two between the 10th and 90th percentile), 943 lie within one repeat wherever they are drawn (unwrapped props,
  sheets of parts, atlases), 319 are ambiguous (the uses disagree, or some tile and some do not), 46 are trim bands
  and 1,384 are drawn by no placed mesh at all (particles, decals, skeletal meshes, the interface).
- The tiling ones: median 204 units a repeat, quartiles 191 and 384; 192 by 192 (two tiles) is the commonest, then
  96 by 192, 320 by 320, 96 by 96 and 288 by 288.
- One material's repeat strays between pieces: against the ground looks' own pieces, 70 of 109 tiling materials agree
  within 10% with the median over all their uses and 39 do not (the spread runs about 0.75 to 1.2), and a look's
  piece can stretch its material far from every other use (1,683 units a repeat along u where the rest have 192).
  Against the band catalogue the uses agree within 10% for 47 of its 68 materials.
- **Rule.** The index's repeat and tiling are a material's defaults for a made piece and a filter for a search; a
  made piece's own texture coordinates set its repeat, and a look taken from a catalogue keeps the catalogue's
  measure for its piece. `material_rows.repeat_of` takes the band catalogue's measure over the uses' where it has one.

### F-462 · 1,333 of the game's 5,025 materials are maps' own instances, made for one placed piece
**Measured** (18 December 2026, offline: the material index over the whole install).
- Paths under a map's level (`TheWorld.PersistentLevel.<actor>.<component>.<name>`), every one a
  `MaterialInstanceConstant` (mostly a tint of a prop's or a fracturing piece's material, whose parent draws with a
  permutation: 1,183 of the 1,192 instances that take a parent's permutation are these). They are counted among L0's
  5,025 and 4,256 and are no material to copy: a closure of one is refused (`not an asset of the donor`).
- **Fix.** The index lists them with the restriction `level` and its search never answers one; its counts give them
  (`levelOwn`). What a placed piece's own instance tints is the piece's to keep (the library's pieces copy it with
  the piece).

### F-461 · Every game material whose root a map holds has shaders with FLocalVertexFactory
**Measured** (18 December 2026, offline: the material index over the whole install, audit A1; F-430's question
asked of every material, not only the candidate bases).
- The install's shader cache has a shader map for all 4,860 materials whose root some map holds: 4,826 by the exact
  rule, 34 by values alone (`material_programs.match`), 867 maps in all, and every one of them has FLocalVertexFactory
  shaders. So on this install no material is confirmed incompatible with a plain or a fracturing made piece; what is
  not known is whether the game's other code paths (a fracturing piece's broken state, a permutation's switches)
  draw it right, which only a game run says.
- The 165 materials under the 41 roots no map holds (decal and effect masters: charred, blood, weapon scars) are
  `unknown`: their shaders can't be matched without the root's record. Unknown is never taken as incompatible.
- **Rule.** A material's support on a kind of piece is `played` or `failed` only from a game run of its base,
  permutation and kind (the support table, `material_rows.RUNS`, counted on the install kind it was played on),
  `measured` where its shaders are there and the game's own maps draw it on that kind of piece, `untested` where only
  its shaders are known, `incompatible` only where the cache lacks them.

### F-460 · The index of the game's materials matches L0 and takes half a minute
**Measured** (18 December 2026, offline: `viewer.py materials scan` into a scratch cache, ten workers).
- 156 donor maps (the install's 152 and 4 of the library of imported maps) read in 34 s cold and merged again in 5 to
  8 s warm; the records take 39.6 MB (about 250 KB a map) and the index 15.6 MB. Through a workspace's own test
  server with six workers and the shader cache decompressed for the first time it took 70 s.
- The counts are L0's: 5,025 materials held by the game's maps, 782 roots, 4,256 instances, 1,607 with a
  permutation of their own, 41 roots no map holds. 198 more are held only by the imported maps, kept apart.
- 86 paths are held in more than one version (vectors differ in 78); the index takes the version most game maps hold
  and never offers another as the source.
- A map's tables alone name its materials in about a tenth of a second (`material_scan.locate`), against a second to
  open it and about four to read its record whole: a caller that needs a few paths reads only the maps that hold them
  (a cold `resolve` of two paths held by 17 maps: 23.5 s, again 2.5 s).

### F-437 · EXP-146's split came from the shape's corner budget, not the 16-bit limit; the proof timed again
**Measured** (18 December 2026, offline on the asset library branch, the proof's private model and its staged
prefab test; [EXP-146](experiments/EXP-146-a-blender-model-in-the-game.md) corrected).
- **The split.** The model's 20,988 faces (21,020 triangles less 32 of no area) went into two meshes of 14,968 and
  6,020 faces. `made_shell_mesh` gives the model a cut every 2,500 triangles (`CUT_TRIANGLES`), and
  `made_shell._extent` budgets a face's corners and one more (a fanned face's centre) against `CUT_VERTICES` 60,000:
  six cuts budget 59,872 corners, a seventh would pass 60,000. The meshes have 44,906 and 18,060 vertices, 62,966 in
  all, under the 16-bit index limit of 65,535. EXP-146 said three vertices a triangle passed 65,535; they do not.
  Counted at three corners a face the whole model needs 62,964, still over `CUT_VERTICES` (which keeps room under
  65,535): it would split at the present budget either way.
- **Times on the merged branch** (median of three, one PC): making the shape (`made_shell.build_all`) 3.2 s, its
  check 0.1 s; the pictures read and sized 0.43 s; their DXT1 mips 2.25 s as `material_make.mip_chain` makes them,
  1.08 s through `dxt1.encode_mips` with a thread pool of 32 (the same bytes). The baked test's light stage, run
  again on its staged inputs: 14.6 to 14.9 s, of which the made meshes with their material 4.6 s, the relight 5.3 s
  and the copies 1.8 s (18.0 s on 13 December, by the server's log of the run).
- **Fix.** None needed for the record beyond EXP-146's note. For the feature: count three corners a triangle (or
  join corners) for a model and budget against the real limit (the plan's 6.3), and use `encode_mips` with a pool.

### F-436 · The control a model's material is copied from is found on every game copy read
**Read** (18 December 2026, [`material_control.py`](../tools/bake/material_control.py) on the four game copies of
one computer, all Long War Rebalance; no plain Enemy Within install was there).
- `resolve` finds URB_Bar among the install's maps as a donor is found, then
  `ArcadeMachine.Materials.ArcadeMachine` (an instance of `PROP_Objects` with no permutation of its own), its
  parent in the map, its three textures (all in `Textures.tfc`), EmsValue 3, its physical material
  `PhysicalMaterials.PM_Metal` (held by `XComGame.upk`, not `Startup.upk`) and, asked to, the shader cache's map of
  `PROP_Objects` with no switches. It took 5.5 s with the shader cache (the cache's own opening is most of it).
- The four copies hold the same 152 Firaxis packages byte for byte and the same shader cache: what holds on one
  holds on each.
- A missing or changed part raises `Missing` with a code and what to do (verify the game's files, or point the game
  setting at a complete install): `map-missing`, `map-unreadable`, `base-missing`, `base-changed`, `parent-missing`,
  `texture-missing`, `startup-missing`, `shaders-missing`. Tested on a made-up install with each part taken away.
- Not read: plain Enemy Within. Its URB_Bar and shader cache are Firaxis's as LWR's are (LWR does not cook the
  game's maps), but its `XComGame.upk` is not LWR's: whether it holds PM_Metal is to be read there (EXP-L3).

### F-435 · The install's meshes: 6,504 distinct, the largest 33,516 triangles; a map is up to 1.3 million
**Read** (18 December 2026, [`audit_bases.py`](../tools/upk/audit_bases.py) over the 152 Firaxis packages of the
install; [asset-library-meshes-2026-12-18.json](evidence/asset-library-meshes-2026-12-18.json); the asset library
plan's A8, after F-388's eight maps).
- **Meshes** (5,840 static, 664 fracturing; first level of detail): triangles 368 at the median, 1,784 at the 90th
  percentile, 4,924 at the 99th, 33,516 the most (the Skyranger's interior frame; then a cloud sphere of 15,777 and
  two bridge cables of 10,912). Fracturing meshes: 940, 2,869, 5,308, 8,814. Vertices about as many. Sections 1, 3,
  6, 9. Simple collision pieces 1, 4, 10, 50; 325 static meshes have none. 11 have a second level of detail, 6,244 a
  second UV set. By size: under a tile 168 triangles at the median and 1,888 at the 99th; 8 tiles or more 728 and
  7,168.
- **Lightmaps.** A mesh's own resolution 40 at the median, 448 at the 99th, 1,024 the most; a placed plain
  component's rectangle 30 texels on its longer side at the median, 254 at the 99th, 1,022 the most; a fracturing
  one's 62, 374, 574.
- **Maps.** A base map's placed mesh components (debris apart, hidden and backdrop counted, an instancer once): 27 to
  2,379, 1,110 at the median; triangles 10,476 to 1,338,566 (a battleship), 463,940 at the median; sections (draws)
  26 to 2,607, 1,296 at the median. URB_Bar: 970 components, 367,877 triangles. F-388's 217,000 and 505 for URB_Bar
  were by a rule its script did not record.
- **What follows for the plan's 6.7.** A 21,020-triangle model is under the game's largest mesh and a twentieth of a
  median map; one of 250,000 (the import limit) is half a median map in one piece. The notes' thresholds may be read
  from these percentiles by size; the draws (sections) stay the first measure (F-389).

### F-434 · What each candidate base samples, and where the page's slice falls back
**Read** (18 December 2026, [`audit_bases.py`](../tools/upk/audit_bases.py): each master's compiled programs as
`shader_slice` makes them, each output followed back to what it reads; the plan's A7;
[the summary](evidence/asset-library-l0-audits-2026-12-18.md)).
- `PROP_Objects` without switches: colour reads Diffuse rgb; the cut-out Spc_Ems_Mpc_Opc's alpha less a folded 1/3;
  the glow Diffuse rgb, the packed green, EmsValue and TintColor; the highlight Diffuse rgb, the packed red and
  SpcColor_SpcGloss (its alpha the power); the normal Normal rgb. The packed blue is read only with Reflect on, with
  the Reflect texture and RefValue. So the proof's packed texture (red shine, green glow) uses the right channels.
- `PROP_DifEms_Nrm` glows from Diffuse's alpha (EmsValue); `PROP_DifOpc_Nrm` cuts out by Diffuse's alpha;
  `ALIEN_Base` glows by EmsColor_EmsValue (its instances' EmsValue is read by nothing); `ALIEN_Exterior` reads a
  fixed texture by its place in its compiled list, which a copy must bring; `VEH_Objects` reads its normal's green
  and alpha (a DXT5 normal) and has no highlight but its reflection; the BLDG masters read their base pair
  (Diffuse_Base, Normal_Base) unless DualDiffuse or Damaged switch more in, `BLDG_Floors` cutting out by
  Damage_Diffuse's alpha and vertex colour.
- **Controls that stay controls**: the parameters above (EmsValue, TintColor, SpcColor_SpcGloss, RefValue,
  SpcContrast, Tile, TileXY, ColorMod, EmsColor). **Folded**: every cut-out's threshold (1/3, the masters'
  OpacityMaskClipValue unsaved) and the masters' own constants.
- **The page falls back** for the highlight of `PROP_Objects` with Reflect on (an engine light term), the normal of
  `PROP_Glass` and of `BLDG_Enterable` with Disable_Normals on; it slices every other output of every map an
  instance uses. `PROP_Glass`'s opacity comes out a constant (0.1 at the defaults).

### F-486 · A model of filled boxes, joined corners and charts by shared edges loads clean and draws whole
**Verified** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md): the baked
URB_Bar build of the L1c trial, F-533's, one hidden run on the LWR v3 lab copy).
- **Loads.** The battle reaches turn 1 with both placements. The log names the two meshes only in the convex cooking
  note every piece logs, and in F-484's `ZELC` lines (the street lamp inside the second placement, and a Sectoid pod
  the game placed against the first at the start). No line about a default material, a missing texture or shader
  map, a body setup, PhysX or kDOP for them; every other `Failed` line is in EXP-190's log at the same count.
- **The joined mesh** (F-532: about 30,800 vertices a placement where L1b had 62,966): from above, from the play
  camera and close, every face is solid and lit from outside; no holes, no black or inverted faces, no hard shading
  breaks or seams that EXP-190's pictures lack.
- **Its light charts**: the baked light sits on both as on the ground round them (the second lit grey under the street
  lamp, the first dark blue-grey in the car park), with no smeared, swapped or blotchy patches; the overhead of the
  second matches EXP-190's.

### F-487 · In the game a model's glow keeps its hue
**Verified** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md), close shots
read with PIL).
- F-531's Diffuse under the glow draws cyan where EXP-190's drew near white. Bright glow pixels average
  (56, 195, 248) on the second placement's gun windows and (53, 152, 243) on the first's tubes in the dark car park
  (single tube pixels about (50, 177, 255)); the file's glow is about (71, 205, 254) in the written Diffuse. The same
  measure on EXP-190's close shot of the tubes gave (240, 251, 254).
- The tubes are cyan throughout with a narrow lighter band where the light strikes them, at `EmsValue` 1; nothing of
  the glow spills onto the armour.

### F-488 · The game keeps the tiles the Build stored round a model of filled boxes
**Verified** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md); the
soldiers' `m_bInCover`, `m_iCurrentCoverValue` and `CurrentCoverPointFlags`, read by the bake's direction table:
0x1/0x10 +Y cover/low, 0x2/0x20 -Y, 0x4/0x40 -X, 0x8/0x80 +X).
- The game's tile middles are the Build's (x -1873, -1777, ... and y -1105, -1009, ...; the trial notes' -624 row
  is -625).
- **Filled.** The game will not put its cursor on the first placement's filled tile (-1777, -1009) (it takes the
  tile beside it); on the second's (-1681, -337) the cursor rests at ground height with no path, and the soldier does
  not move.
- **Cover as stored.** (-1873, -1105): high +X, low +Y, high -Y (flags 0x20101B, value 50). (-1873, -913): low -Y
  (0x400222, value 30). (-1969, -337): high +X (8, value 50); a Sectoid on (-1969, -433): high +X (0x808, 50).
- **The forecast's cover gap.** A soldier stands on (-1873, -625), past the second placement's filled corner tile,
  with no cover (flags 0), as the compiler's `cover-gap` warning said.
- **Seen with it, not followed.** Under the second placement's gun rail, which overhangs the tiles y -337 and -241 out
  to about x -1343, a teleport to (-1393, -337) left the soldier where he was with no log line, and a soldier who
  walked onto (-1489, -241) stood 16 units above the street; the Build stored both tiles free. Soldiers on
  (-1873, -1105) stand 37 to 46 above the street.

### F-489 · A walk goes round a model of filled boxes
**Verified** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md),
`DebugPaths original 1 | DebugPaths final 1` and a shot of the path before the click).
- A move ordered from the second placement's +X side to its -X side, the straight line across its middle: the drawn
  tile path runs down the pavement and round its end, and the soldier stopped on the tile row north of it, part way
  round (the target was past his reach). An earlier move the other way, across its north rows, ended on its target
  with a path that left the model's side first. Neither stood inside the footprint.
- His body touched the model's boxes along the way: F-484's `ZELC` line named the soldier's pawn 31 times during
  the walk, as it does for actors that stand against a model.

### F-490 · The game holds a joined placed mesh at about 1.39 MB, a little over the Build's mesh row
**Read** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md),
`obj list class=StaticMesh` and `ListTextures`).
- The two meshes: 1,389,004 and 1,389,484 bytes each (1,356 KB of resource). `assetWeight` puts each mesh at 1,329,576
  and 1,330,056, 4.5 % under the game's count, and its body setup at 72,338 more (mesh and body setup 0.9 % over).
  The joined corners take the mesh from L1b's 2.36 MB (its manifest) to under 1.4 MB.
- The textures read as in F-482: 682 + 682 + 170 KB, whole and not streamed, against `assetWeight`'s 1,574,731 bytes.
- The Build's mesh row is a fair guide; which of the game's mesh figures takes the body setup is not known (the
  StaticMesh listing does not say).

### F-491 · A mirrored placement of a left-right symmetric model can't be told from a turned one
**Open** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md), two pictures
from above whose camera yaws undo the quarter turn, and the model's file read offline).
- From above, the second placement in the yaw that undoes its quarter turn shows the first's layout (tubes and gun
  the same way); whether it is a mirror image can't be seen. The model is mirror-symmetric across its own x in shape
  (each vertex mirrored lies on another, mean 0.7 mm) and in its colour texture (a vertex and its mirror partner read
  the same colour, the few that differ split evenly between the sides).
- Both placements are right side out (F-481), so the mirror's faces are turned the right way. Settling the mirror
  needs a model with a feature on one side only, or the built mesh's vertices read back offline.

### F-492 · Hidden runs: `aim --floor` stays, a teleport can do nothing, a camera change in `aim` moves the path
**Verified** (18 December 2026, [EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md); the
game-test skill).
- `aim --floor 1` leaves the cursor's floor at 1 for later aims without `--floor`: a teleport then put a soldier on
  a truck's roof. Give `--floor 0` on every aim after an upper floor's.
- `TeleportToCursor` onto a tile the game won't take leaves the soldier where he was with no line in the log, or moves
  him to a neighbour with `Debugged invalid location for <name>`: read his place after every teleport.
- A camera change among `aim`'s own steps (a wider view for the path's shot) moves the cursor too, so the drawn path
  is to another place; a shot of a path is taken from `aim`'s own camera.

### F-530 · A model's collision by its mode, and its tiles forecast before a build
**Built offline** (18 December 2026, the asset library's stage L1c; a private trial on the real model of F-480, 20,992
triangles in three parts, about 316 by 404 by 145 units at its own size; not played).
- **Filled boxes** (an import's default when the file gives no helpers): at a cell of 24 units 98 boxes in 0.5 s, five
  closed spaces reported; at 12, 357 boxes in 0.9 s, two closed; at 48, 46 boxes in 0.14 s, one closed. No leaks.
- **A true hull a part** (qhull, built up to 32 corners where a part needs more): three hulls in 0.19 s, against
  L1b's 32-direction hulls, which lay inside the true hull (each corner a vertex extreme in one of 32 directions) and so
  moved where cover began.
- **The forecast**, one placement at its pivot on a tile corner over flat ground, by the Build's tile emulation: every
  mode fills 12 tiles. Filled boxes give 10 tiles cover (8 sides low, 6 high, at 24 units); hulls give 6 tiles high
  cover and no low cover, the low parts swallowed by their part's hull. Every mode leaves 2 tiles beside a filled one
  without cover from it (a side 32 to 56 units into its tile, F-318).
- **Fix** (code): [model_collision.py](../tools/bake/model_collision.py), [model_tiles.py](../tools/bake/model_tiles.py);
  the compiler warns `cover-gap` on a placed model from its forecast, `mapmaker asset show`/`check` and `check
  project`'s `models` part report it. The game's own tiles for a model of filled boxes played in EXP-191: as stored,
  the forecast's gap included (F-488), and a walk goes round it (F-489).

### F-531 · A model's glow keeps its hue when the Diffuse carries it where the mask is lit
**Verified** (18 December 2026, the asset library's stage L1c; the model of F-480 and F-483; played in
[EXP-191](experiments/EXP-191-model-collision-and-glow-in-the-game.md), F-487).
- F-483's model glowed near white at `EmsValue` 1 because the Diffuse under its glow was the brighter of its pale
  base colour and its cyan emission. The Diffuse now carries the emission's hue at full value wherever the glow mask
  is 0.25 or more (blended with the base colour below that), so Diffuse times mask is the file's emission.
- On that model the texels whose mask is over a half read sRGB (71, 205, 254) in the written Diffuse (about 10 % of
  its 1,024-square texture), against its emissive picture's (64, 199, 243); the old rule gave about (144, 212, 243)
  there. Its slot's notes say the share that glows and the colour change, and that its metal and its double-sided
  faces are drawn as the game's older one-sided surfaces are.
- **Fix** (code): [model_slots.py](../tools/bake/model_slots.py) `glow_colour`,
  [material_make.py](../tools/bake/material_make.py) `slot_textures` (`WRITER_VERSION` 2); a slot's `glow` sets its
  `EmsValue`. In the game (EXP-191) the glow reads cyan, about (56, 195, 248) on the gun windows (F-487).

### F-532 · Joining a model's identical corners halves its vertices; its light charts by shared edges
**Built offline** (18 December 2026, the asset library's stage L1c; the model of F-480, 20,988 triangles in its
file after 32 of no area, not played).
- **Vertices.** Written a face's corners at a time it is 62,964 vertices; joined where everything the mesh stores is
  the same (position, packed tangent, normal and sign, colour, both texture channels as half floats after packing,
  within a section) it is 30,816 at its own size and 30,831 at 1.5 times mirrored: 51 % fewer, smooth tangents
  letting the corners of curved faces join. Still one mesh a placement.
- **Light charts.** The file has no second texture coordinates, so its first set's islands serve: 3,844 joined
  through shared edges (the same count as the proof's single-corner joining gave on this model), 9 of which overlap
  themselves and are split by direction, 4,270 charts in all. Packed at 0.2 texels a unit: 132 by 848 texels at its
  own size and 252 by 768 at 1.5 times (L1b's 136 by 780 and 256 by 736). Read again as half floats: none outside
  and none overlapping; 1,643 slivers (501 at 1.5 times) have no area left after the rounding and are lit along
  their line.
- **Made in about two seconds** (layout 0.7 s, mesh 1.3 s) for a variant.
- **Fix** (code): [model_mesh.py](../tools/bake/model_mesh.py), [model_charts.py](../tools/bake/model_charts.py),
  [made_model.py](../tools/bake/made_model.py). In the game (EXP-191) the joined mesh draws whole and its light sits
  as on the ground round it (F-486); the game holds each mesh at about 1.39 MB (F-490).

### F-533 · The two-placement model trial with filled boxes: what the Build stores round each
**Built offline** (18 December 2026, the asset library's stage L1c; the model of F-480 placed twice on an urban map as
in F-481, now with its import's default collision, filled boxes of 24 units; built quick and baked, not played).
- **Each mode beside L1b's**, the two placements forecast where they stand (the first unturned at its own size, the
  second a quarter turn, mirrored and 1.5 times larger) on flat ground: filled boxes of 24 fill 10 and 45 tiles, give
  14 and 11 tiles cover (12 and 4 low sides) and leave 0 and 2 cover gaps; boxes of 12 fill 10 and 45, cover 8 and 13;
  boxes of 48 fill 12 and 56, cover 14 and 12; true hulls fill 10 and 46, cover 8 and 11 with no low side on the first;
  L1b's inner hulls filled 10 and 41 and covered 6 and 13, none of the first's low.
- **The Build's stored tiles** (its emulation of the battle's rebuild, read back from the package and compared with
  the map's own tiles there): the model's footprint is filled on its levels 0 and 1, the tiles along its sides are
  partly filled with high cover, and its low parts give low cover beside the corners. The second placement's
  forecast agreed with the stored tiles on 20 of its 22 filled tiles (the other two stored as partly filled, with high
  cover) and on 8 of its 11 covered ones; the first stands partly over the map's own van, whose tiles the forecast on
  flat ground does not see. The second's two cover gaps are stored as the forecast said: two tiles filled past its
  side and the tiles beyond them without cover.
- Package weight: 2.66 MB on disk and 4.85 MB in the game's memory baked (2.38 and 4.19 quick); quick build 16.5 s,
  baked 45.2 s (L1b's baked: 32.6 s).
- **Fix** (code): F-530's. Played in EXP-191: the tiles and cover tried beside both placements are as stored
  (F-488).

### F-570 · A placed model is lit on the page by its Build's lightmaps, mesh by mesh, only while it is as built
**Built offline** (18 December 2026, the asset library's stage L3a; the model of F-480 placed twice on an urban map as
in F-533, and beside it a copy of the model at a light density of 1.0 that the Build cuts into two meshes; three
baked builds, opened on a test server, not played).
- **What matches.** A baked Build names each placement's meshes in cut order, and for each the light key of its variant
  and a digest of its triangles and lightmap coordinates (the manifest's `modelLight`, `build-light.json`'s `models`).
  The editor's server lays out the same variant with the Build's own functions for the page (each triangle's mesh,
  each corner's coordinates). The page lights a placement by the Build's lightmaps only where its record as built, its
  asset's content, the key, every mesh's digest and every mesh's lightmap match; otherwise live, saying why.
- **Seen.** Every placement of the two builds with models was drawn baked, the cut one by both its meshes; side by
  side with the same views drawn live, the baked ones take the street lamps' warm light on their top faces and the
  lamp post's shadow, with no step where the two meshes meet.
- **Cuts.** At its own size the model fits one mesh up to a density of about 0.8 texels a unit; at 1.0 it is two meshes
  (852 by 1,020 and 940 by 908 texels, 4,698 and 16,290 triangles), at 1.2 four, at 1.6 eight; at the import's 0.2
  it fits one mesh up to about 3.5 times its size.
- **Cost on the page.** A variant's layout is made in about half a second and kept by its content and scale: 26 bytes
  a triangle (546 KB for this model), read once however many placements share it, and their geometry is one. Each
  placement drawn baked adds its own lightmap coordinates and scales, 44 bytes a vertex (2.8 MB for this model's
  62,964), as each lightmapped piece of a map does.
- **Fix** (code): [made_model.py](../tools/bake/made_model.py) `light_key`, `light_digest`;
  [build.py](../tools/editor/build.py) `model_light`; [build_light.py](../tools/viewer/build_light.py);
  [model_light.py](../tools/viewer/model_light.py); [model_light.js](../tools/viewer/web/model_light.js),
  [model_light_rules.js](../tools/viewer/web/model_light_rules.js), [baked_light.js](../tools/viewer/web/baked_light.js).
  Left: whether the game draws those lightmaps on the same faces (a game run).

### F-571 · An added record naming another component than its template's opens changed since its Build
**Seen** (18 December 2026, the asset library's stage L3a trial; written by a script, not by the editor).
- A project written by hand gave its placed models the template actor's `StaticMeshComponent_0`; the map's own
  component is another. The page names the template's own component as it opens a project, so every such piece's
  record differed from the record as built and the page lit it live, saying it changed since the last Build. The
  packages built from either were the same bytes.
- **Fix**: none needed in the editor, which writes the template's own component. A generator or script that writes
  added records names each template's component as the map's export has it (its scene's `component`).

### F-572 · A model copied from a piece with no texture lightmap had no baked light; the donor rule now prefers one
**Fixed offline** (18 December 2026, the asset library's stage L3a; found by the `models` browser check's real baked
Build on an urban map; not played).
- A baked Build gives a made piece, a model among them, a lightmap of its own only where the piece it is copied from
  (its donor) has a texture lightmap at its first detail level (`frac_walls.own_light`); otherwise its light stays "as
  its donor's" and the relight skips it ("has no LOD-0 texture lightmap"), so it has the sun's shadow alone. The donor
  rule (asset library plan 7.1) did not look at the lightmap, and on that map its first choice, the lightest
  XComLevelActor, is one of the 15 of its 451 plain pieces without one: every model placed there without a hint got no
  baked light. The trials (F-481, F-533, F-570) used a hint with a lightmap and never met it.
- **Fix** (code): [model_donor.py](../tools/viewer/model_donor.py) and its twin
  [model_donor.js](../tools/viewer/web/model_donor.js): a piece with a texture lightmap (the export's `lightmap`)
  first, and a hint without one replaced where a piece with one lends; three cases in
  [model_donor_cases.json](../tools/viewer/tests/model_donor_cases.json). The page says of a model built before it
  "Live light: the last Build baked no lightmap on it" until it is built again. Left: what the game drew for a model
  built on such a donor (not seen).

### F-481 · Placed models play: their materials group loads, they draw, light, block, give cover and survive a load
**Verified** (18 December 2026, [EXP-190](experiments/EXP-190-placed-models-in-the-game.md): F-480's baked URB_Bar
build, a model of about 21,000 triangles placed twice, one hidden run on the LWR v3 lab copy with saving).
- **Loads and draws.** The instance and three textures in `XComMapEdGeo.Materials`, the editor's own group, load with
  the map: both placements are drawn in the model's own colours and detail, and the log has no line about a missing
  shader map, a default material or any of the four objects.
- **The roles as written** (F-433's fix): the packed mask stored as sRGB and the normal as `TC_Normalmap`
  in `TEXTUREGROUP_WorldNormalMap` draw rightly: shine soft and on the armour, glow only where the mask puts it.
- **Size and mirror in the mesh.** The placement at scale (-1.5, 1.5, 1.5), turned a quarter, with its actor and
  component at scale one, is drawn half again as large, turned, and right side out (every face solid and lit from
  outside).
- **One mesh of 62,966 vertices** draws whole; the baked lighting sits on both like the ground round them.
- **Collision.** A tile wholly inside the footprint gets no path (the cursor rests on the model's top); a soldier on
  the tile beside a side that stops 8 units short of the tile edge reads cover 50, flags 8194, a half shield.
- **Save and reload.** After a quicksave and its load both are drawn the same, the soldier still reads cover 50 and the
  footprint still gets no path.

### F-482 · The game holds a placed model's textures whole, at the size the Build's estimate gives
**Verified** (18 December 2026, [EXP-190](experiments/EXP-190-placed-models-in-the-game.md), the console's
`ListTextures`, which writes one row a texture to the log: sizes, `Max Size` and `Current Size` in KB, LOD group,
name, `Streaming`, usage count).
- The three textures are held at their full authored size, not streamed (`NO`), each used twice (by the two
  placements' meshes): colour and normal 1,024 by 1,024 at 682 KB each, the mask 512 by 512 at 170 KB; 1,534 KB in all.
- The Build's `assetWeight` puts them at 1,574,731 bytes, 0.25 % above the game's count: the estimate can be shown
  to the user as what the textures cost in memory. For scale, the whole battle held 196,137 KB of textures
  (`Total size: Current= 196137`), so these are 0.8 % of it.
- The game's own textures of the same sizes (URB_Bar's arcade machine) stream and sat at 128 a side in the same table:
  a placed model's textures cost their full size for the whole battle, the game's own only what the camera asks.
- **Left.** The meshes' memory was not read in the game.

### F-483 · At the glow strength 1 a pale glowing part still reads near white
**Seen** (18 December 2026, [EXP-190](experiments/EXP-190-placed-models-in-the-game.md), a close shot).
- The model's glow colour is cyan (its emissive texture's glowing texels about (64, 199, 243)) and the colour under
  them a pale cyan (about 144, 212, 225). At the instance's `EmsValue` 1 its tubes are near white in their middle with
  pale blue at their sides and shading across them; the small slots and windows read light blue. At 3 (EXP-146) the
  tubes were burnt out to white.
- The glow adds onto the colour texture, which carries the glow colour where the model glows (EXP-146): a part whose
  colour is already pale reaches white at a lower strength than a dark one. A model that should glow in a saturated
  colour needs a darker or more saturated colour under the glow, or a lower strength.
- **Fixed** by F-531 (the Diffuse carries the glow's hue where the mask is lit) and seen in the game in EXP-191: the
  same model's tubes and windows read cyan at `EmsValue` 1 (F-487).

### F-484 · Actors inside or against a placed model's collision log `ZELC ... returned normal with incorrect length`
**Accepted** (18 December 2026, [EXP-190](experiments/EXP-190-placed-models-in-the-game.md), the game's log).
- Lines `ZELC: Component '<the model's mesh>' with Owner '<the same>' returned normal with incorrect length
  (0.000000).  ChkActor: <actor>`: for the second placement with the map's street lamp standing inside its footprint
  (its emitter, 5, and a physics asset, 18), and for two Sectoids that stood against the models' sides (99 and 6) and
  the trace manager (4). The log has the same line for the game's own pieces (a warehouse kit wall, a research outpost
  wall) in other runs; nothing else went wrong with those actors.
- One of the Sectoids stood on a tile the model's bounds cover 61 of 96 units of, pushed 29 units off the tile's
  middle against the model. Which tiles a placed model closes is the game's to decide from its hulls (F-318); not
  followed further.
- **Seen with it.** The trial's places put a street lamp inside the second placement and the first one's gun rail
  inside a truck's open box; the build kept both as placed and said nothing about the overlap.

### F-485 · A load in a hidden run on lab3: the console goes off again, and Load Game opens on another game's tab
**Verified** (18 December 2026, [EXP-190](experiments/EXP-190-placed-models-in-the-game.md); the game-test skill's
load steps).
- **The console.** Long War's `LWRSET console off` is logged again as the loaded battle starts (T-54), so console and
  `shot` steps after a load are typed into the game as hotkeys: here they opened the shot view on a Sectoid (nothing
  fired; `key ESCAPE` closed it). Send `key 0x91` after the load's wait, before any console step.
- **The save list.** Load Game opened on the tab of an older Ironman game of the profile (its save first), not on
  the run's quicksave; `key Q` moved to the tab with the quicksave (the tabs are game numbers, shown in the list's
  header). Take the shot of the list the skill asks for before the first `key RETURN`, and change tabs if needed.
- **After a pod reveal.** A teleport that revealed a pod left the camera on the pod: the next `goto` failed with "The
  cursor lands on ..., not on ...". `key TAB` round to the soldier again put the camera back and the aim worked.

### F-480 · A placed model of the user's assets built offline, quick and baked, map and stage
**Built offline; the baked map build played in [EXP-190](experiments/EXP-190-placed-models-in-the-game.md)**
(18 December 2026, the asset library's stage L1b: a private trial of a real model of
21,020 triangles in the file, 20,992 built, one material and four pictures, imported into a scratch assets folder and
placed twice, once turned a quarter and mirrored on x at 1.5 times, in a scratch URB_Bar project and on the blank
test stage, then built quick and baked into scratch folders and read back).
- **One mesh a placement where the limits allow.** Each placement's mesh holds 62,966 corners (three a triangle, under
  65,535) with one section and three hulls; equal placements would share it, the two here are two variants. Its first
  quick build cut the model at its own size into two meshes: the lightmap packer took the smallest rectangle by area,
  a thin one past 1,022 texels, where a squarer one fitted. A placed model's charts now pack within the limit
  (`made_mesh.pack_rect` `limit`): 136 by 780 and 256 by 736 texels of their own when baked. The proof (F-437) had cut
  every 2,500 triangles.
- **What it writes.** Its slot's instance (a copy of the control, parent `PROP_Objects`) and three textures in
  `XComMapEdGeo.Materials`, written once for both placements: colour and normal 1,024 with 11 mips, the mask 512 with
  10; the normal map saves SRGB off, `TC_Normalmap`, `TEXTUREGROUP_WorldNormalMap` and UnpackMin -1, the others none,
  as the game's own (F-433). Actors and components at scale one, the copies in the level's actor list, each
  `XComLevelActor` with a structure's flags (Floor off). On the blank stage the control is brought from URB_Bar.
- **What it weighs** (`assetWeight`): 3.32 MB on disk and 7.02 MB in memory baked (two meshes 2.36 MB each, textures
  1.57 MB, the two placements' lightmaps 1.05 MB), 3.02 MB and 6.02 MB quick.
- **Times.** URB_Bar quick 9.5 s, baked 32.6 s; the stage quick 8.0 s, baked 13.1 s; the stage's preparation 0.6 s.
- **Played** (EXP-190, the baked URB_Bar build on the LWR v3 lab copy): the game loaded the group
  `XComMapEdGeo.Materials` (its net indices following URB_Bar's ArcadeMachine), drew the sRGB mask and each texture's
  role properties as the game's own, the glow at `EmsValue` 1 lit where the mask puts it (pale parts near white, F-483), the mirrored placement right
  side out, and kept it all through a save and load (F-481); the textures' memory matched `assetWeight` (F-482).
- **Played again** (EXP-191, L1c's baked trial: filled boxes, the glow's hue, joined corners): F-486 to F-490.
- **Open.** The quick build and the stage's builds not played. The page drew a model as its hint piece until the page learnt the kind (KB-105, fixed since); an older queue stops once after the upgrade (KB-106). Plain Enemy
  Within not read (no plain install here).

### F-433 · The game's textures by role: packed masks are sRGB, normals grouped and unpacked
**Read; fixed in the writer by L1b, F-480** (18 December 2026, [`audit_bases.py`](../tools/upk/audit_bases.py) over the textures
the candidates' instances name, by parameter; the plan's A4; [the summary](evidence/asset-library-l0-audits-2026-12-18.md)).
- **Colour:** DXT1, DXT5 where alpha is read (52 of 580 for PROP_Objects; 114 of 131 BLDG_Enterable Diffuse_Base),
  sRGB, `TC_Default`, `TEXTUREGROUP_World`. **Normal:** DXT1, linear, `TC_Normalmap`, `TEXTUREGROUP_WorldNormalMap`,
  UnpackMin -1 on its first three (vehicles' DXT5, `TC_NormalmapAlpha`, all four). **Packed masks**
  (Spc_Ems_Mpc_Opc, Spc_Ems_Ref_Opc, Spc_Ems_Mod_Ref): DXT1 mostly, **sRGB** (514 of 516 for PROP_Objects),
  `TC_Default`, World or WorldSpecular. Sides mostly 1024 and 512, every chain to 1 by 1, the large mips in
  `Textures.tfc`.
- A texture whole in its package (`NeverStream`), as the proof's are, is mostly a UI picture of one mip (1,204 of
  1,247); 37 are world textures with full chains. None saves `FirstResourceMemMip`, which streamed ones do. No
  texture saves a `LightingGuid`.
- **Fixed** (18 December 2026, stage L1b: `material_make.py` writes each role as the game's; F-480 read the built
  textures back). Was open: the proof's writer (`material_make.texture_data`) saved its packed mask linear where the game's are
  sRGB, so its shine and glow masks read brighter than the same picture would in a game texture; and it writes no
  `LODGroup` or `CompressionSettings`, which the game drew without. Fix in L1b: write each role as the game's
  (SRGB on for packed masks, `TC_Normalmap` and `TEXTUREGROUP_WorldNormalMap` for normals), and convert a mask
  picture to sRGB values.

### F-432 · What a game material instance saves: the control's recipe
**Read** (18 December 2026, [`audit_bases.py`](../tools/upk/audit_bases.py)'s recipes; the plan's A3;
[the summary](evidence/asset-library-l0-audits-2026-12-18.md)).
- The control (URB_Bar's ArcadeMachine, 760 bytes) saves ScalarParameterValues (EmsValue 3; the master's default is
  1), TextureParameterValues (Diffuse, Spc_Ems_Mpc_Opc, Normal), PhysMaterial (PM_Metal), Parent (PROP_Objects),
  ReferencedTextureGuids (three, zero), ParentLightingGuid, LightingGuid. It sets no vector: SpcColor_SpcGloss
  (1, 1, 1, 10), TintColor (white) and SelectionColor are the master's.
- Over the install: `ReferencedTextureGuids` is zero in every material, an instance saving as many as its parent
  (3,579 of 4,102); a parameter's `ExpressionGUID` is the root master's expression's (11,611 of 11,654); 863 rows
  name a parameter the master lacks, which nothing reads.
- **What follows:** an instance can be written from names and values: Parent, a texture row per texture the program
  samples (name, texture, the master's expression GUID), the scalars and vectors to change, the base's physical
  material, the parent's count of zero GUIDs, a new LightingGuid and the parent's ParentLightingGuid. The master must
  be in the map (no candidate is in a package the game always loads), and so must any fixed texture of its compiled
  list. A permutation instance carries a compiled resource of its own and is copied, not written.

### F-431 · The candidate masters and the material survey, over the whole install
**Read** (18 December 2026, [`audit_bases.py`](../tools/upk/audit_bases.py), 152 packages;
[asset-library-bases-2026-12-18.json](evidence/asset-library-bases-2026-12-18.json) and its
[summary](evidence/asset-library-l0-audits-2026-12-18.md); the plan's 2.1 table, which had no record).
- 5,025 materials (4,256 instances) under 782 roots; 511 roots have one material, 515 no texture parameter; 1,607
  instances have a permutation of their own and 1,651 are instances of instances; the median instance is 392 bytes
  without a permutation and 1,065 with one.
- The candidates, instances (own permutation): PROP_Objects 815 (402), PROP_DifEms_Nrm 356 (2), PROP_DifOpc_Nrm 104
  (1), PROP_Glass 44 (37), VEH_Objects 1,084 (75, and every other one an instance of those), ALIEN_Base 101 (99),
  ALIEN_Exterior 9 (0), BLDG_Enterable 249 (238), BLDG_Accessories 203 (187), BLDG_Floors 130 (130). Each master is
  an export of every map that uses it (50 to 95 maps), the same in each.
- The plan's table was wrong in places: PROP_Objects has 413 instances drawing without a permutation (not 76 of
  186); PROP_DifEms_Nrm two with one; PROP_Glass 37 of 44 with one; Reflect is a switch of PROP_Objects as well as a
  texture; ALIEN_Base reads EmsColor_EmsValue, not EmsValue.
- Best to copy, with no permutation and every sampled texture set: GraveyardStone_A's MINST_GraveyardStoneLarge for
  PROP_Objects (the control ArcadeMachine qualifies too), LumberPile's for PROP_DifEms_Nrm, CountryRoad_Rubble for
  PROP_DifOpc_Nrm; for a fracturing base, BLDG_Enterable's 11 such instances (Brick_Brown, ConcreteBroken), or its
  permutation with every switch off (ComKitPubBaseAFull, 44 fracturing uses). VEH_Objects and BLDG_Floors have no
  instance without a permutation.

### F-430 · One vertex factory draws the candidate bases on plain and fracturing meshes
**Read** (18 December 2026, [`audit_bases.py`](../tools/upk/audit_bases.py) against the install's shader cache; the
plan's A1).
- Every candidate master's shader maps hold `FLocalVertexFactory` (35 shaders for an opaque master, 50 for glass, 62
  for a masked one), with `FGPUSkinVertexFactory` and, for the three PROP masters with `bUsedWithInstancedMeshes`,
  `FInstancedStaticMeshVertexFactory`. No vertex factory of the cache is a fracturing mesh's own: `BLDG_Enterable`,
  the one master with `bUsedWithFracturedMeshes`, holds `FLocalVertexFactory` alone.
- The game's own maps put the candidates on fracturing components without that flag: PROP_DifEms_Nrm 448 sections,
  ALIEN_Base 272, PROP_Objects 247, BLDG_Floors 361 (BLDG_Enterable 2,693, BLDG_Accessories 1,320).
- A permutation adds no factory or shader type: each of a master's maps covers the same factories with the same
  count; it changes the program. 5 of PROP_Objects' 8 maps, 8 of BLDG_Enterable's 11 and 14 of BLDG_Floors' 21 are
  drawn by an instance.
- **What follows:** on a fracturing mesh a base needs its shader map, not a usage flag; which base draws right on a
  made wall is still a game question (EXP-M2), the support table records it
  ([asset-library-support.md](evidence/asset-library-support.md)).

### F-389: 24 copies of a 21,000-triangle model cost the game under a tenth of a map's own frame
**Measured** (13 December 2026, [EXP-147](experiments/EXP-147-many-copies-of-a-heavy-model.md): two hidden runs on
the LWR v3 lab copy, `stat unit` read off the game's pictures; one PC, a quick build.)
- **Seen.** With all 24 in view (504,000 triangles, 48 actors, one material) the render thread's Draw read 0.92 to
  1.09 ms and the graphics card 0.41 to 0.48 ms, against 0.69 to 0.75 and 0.20 to 0.22 ms with nothing in view.
  URB_Bar pulled back read 3.48 to 3.60 and 2.42 to 2.44 ms. The game thread read 5 to 6 ms on both.
- **Memory and loading.** The block's game held 1,031 MB of private memory, URB_Bar's 1,212 MB. Bringing the level
  up took 0.47 and 0.52 s. The log has one "Cooking Convex" line a mesh, not one an actor.
- **What follows.** Triangles in few meshes are cheap; the game's own maps pay for their hundreds of pieces. A
  heavy model warrants a note for its file size and for weak graphics cards, not a refusal. Not read: turn
  processing, a baked build, a weaker PC.

### F-388: The game's own meshes are under 9,000 triangles, and it shows no world texture above 1,024
**Read** (13 December 2026: eight install maps and the LWR v3 copy's settings, by a throwaway script; not played.
A first read for the asset library plan; its audit A8 redoes the meshes over the whole install.)
- **Meshes.** URB_Bar, URB_CommercialAlley, CSmallScout_Roadhouse, LAbductor_FarmOutskirts, EWI_HQAssault,
  AlienBase01, URB_PierA and CLrgScout_DeepWoods hold 1,832 distinct static and fracturing meshes:
  - triangles: median 312, nine in ten under 1,505, 99 in 100 under 4,539, the most 8,814
    (`HQAsltWall9x1_DoorGroupA_FRC`); the Skyranger on the ground 8,674, the background mountains 8,704;
  - vertices about as many as triangles (the most 8,707); every index buffer is 16-bit; eight meshes have more
    than one level of detail;
  - a map's placed mesh components come to 217,000 triangles (URB_Bar, 505 components) to 655,000
    (LAbductor_FarmOutskirts, 936), hidden and backdrop pieces counted.
- **Textures.** `DefaultEngine.ini` gives `TEXTUREGROUP_World`, `WorldNormalMap` and `WorldSpecular`
  `MaxLODSize=1024` (`WorldHIGH` 2048), so a world texture's mips above 1,024 are never shown (EU-5 met the same
  rule). Streaming is on (`bUseTextureStreaming`, `UseTextureFileCache`).
- **The program.** `XComEW.exe` is 32-bit and large-address-aware. EXP-86 read its private memory in a battle at
  1.23 to 1.39 GB and all textures at 256 to 320 MB.
- **What follows.** EXP-146's model (21,020 triangles) is more than twice the game's largest mesh and a tenth of
  URB_Bar's whole. A texture of a model's own larger than 1,024 a side is weight only.

### F-387: The game draws a material instance and textures the Build wrote, on a mesh read from a Blender file
**Verified** (13 December 2026, [EXP-146](experiments/EXP-146-a-blender-model-in-the-game.md): one hidden run on the
LWR v3 lab copy of a baked prefab test build; a proof of concept on a branch, not in a release.)
- **Asked.** Whether a material and textures written by our tools, not the game's cook, are drawn (the material
  library plan's first game run), and whether a model made outside the game can stand in a map as a piece.
- **Built.** A model of 21,020 triangles read from a `.glb` (glTF 2.0, Blender's export) as a made shape's part of
  kind `mesh`; three new `Texture2D` exports with every mip in the map (DXT1, `NeverStream`, laid out as the game's
  own of each role, but for their texture group, compression setting and the packed mask's colour space: F-433,
  corrected 18 December 2026); a new `MaterialInstanceConstant`, a copy of a game instance of `PROP_Objects` that has no
  shader permutation of its own, its texture parameters pointed at the new textures; all top-level objects of the
  map.
- **Seen.** The model is drawn in its own textures, glows where its emission is, is lit by the bake, stays clean
  far off, blocks walking and sight, gives cover 50 to a soldier against it, and is whole after a blast. The log has
  no line about a missing or incomplete shader map.
- **What follows.**
  - A new material is an instance of a game material: the game's shader cache already has the parent's shaders, and
    an instance without a permutation needs nothing compiled (EU-3 says what a material without them draws as).
  - Textures need no texture cache: every mip inside the map is enough, as F-140's lightmaps are.
  - glTF's frame is (x, y up, z) in metres, right-handed; the game's is the file's (x, z, y) times 64. The change
    mirrors, so each face is wound by its normal again. A normal map's green channel is turned round.
  - On `PROP_Objects` the glow showed with the emission's colour written into the colour texture and its mask into
    the packed texture's green channel (how the shader joins them was not read). At the arcade machine's `EmsValue`
    of 3 a bright emission burns out to white.
- **Not tried.** Instances with a permutation of their own as the base, other master materials, alpha, save and
  load, plain Enemy Within.

### F-386: New floors had no movement links when Long War picked spawn locations
**Fixed and played** (13 December 2026, [EXP-145](experiments/EXP-145-starting-links.md)).
- **Seen.** On a cleared map, Long War Rebalance rejected the first eight candidates for a route to XCOM
  and switched off the walk test. The soldiers could use the routes by turn one.
- **Cause.** The spawn picker uses the stored movement links before the battle rebuilds them. The starting
  tiles had floors, blocking and cover but no links on the new ground.
- **Fix.** After a piece clear, fill empty link lists on the newly written floors against the complete set
  of changes. All 24 positions rejected across two mission types had walking routes in the new package.

### F-385: Clearing the poles left the original wires across a new map
**Fixed and played** (13 December 2026, [EXP-144](experiments/EXP-144-cleared-cables.md)).
- **Seen.** Three black wires crossed an entrance in a rebuilt Trainyard. The editor showed none. Both the
  built level and the running battle retained 18 `XComCable` and 30 `XComCablePoint` actors.
- **Cause.** The wires have their own level slots. Deleting the poles leaves those slots live. The cable
  names its ends through `PointA` and `PointB`. A point can serve several wires and its owner can differ.
- **Fix.** A clear of the pieces takes the wires too. With outside scenery kept, the whole span must miss
  the play area to stay. A check of the pivot or both ends alone misses a crossing.

### F-384: The Build's start tiles count Act1_IntroLevel's sky dome as filling every tile, and write them with no floor
**Fixed and played** (13 December 2026, [EXP-142](experiments/EXP-142-pack-landings-and-air-spawns.md) runs B to E,
LWR v3; the built maps' tile data read offline; the fix played in
[EXP-143](experiments/EXP-143-landing-tags-and-intro-sky-fixed.md) run B). KB-73, out with the fix.
- **Seen.** A pack's intro variant (a project on Act1_IntroLevel grown to 62 by 35 tiles, 589 copies, 522 hidden
  pieces, 42 cover blocks): every alien, the Meld canister, the bomb and its power nodes started in the air, at the
  middle level of the world (z 415) or stacked over it. The log has 712 (abduction) and 1,622 (council bomb)
  `FindClosestValidLocation FAILED! Returning original location.` lines, then `XComSpawnMutator: Failed to find
  random location, using section center!` for every section of the Meld, pod and bomb mutators.
- **Cause.** The built map stores no tile with the floor flag: 24,692 of its 26,040 tiles are occupied (`0x8000`),
  seeded, with no floor. The Build's start tiles ([start_tiles.py](../tools/bake/start_tiles.py), F-157) wrote them:
  `tiles: 24686 near the changes written as the battle's rebuild will leave them`. Its tile model
  ([tile_world.py](../tools/bake/tile_world.py)) counts the map's sky dome `XComLevelActor_127`
  (`Skybox.Meshes.SkyDome`, one simple collision element 128,000 units across) as occupying, because the dome keeps
  Blocks walking on (`bAlwaysConsiderForCover` true) and the occupancy step reads no collision switch (F-270), so
  every tile it works out is inside a piece and finds no floor. Long War's mutators place everything at
  `PostLevelLoaded`, before the battle's rebuild works those tiles out again (logged after them: `Restarting work
  queue (was 28, now 24693 tiles)`), so they meet no floor anywhere.
- **The game does not count it.** The stock map's own tile data has 1,232 floor tiles under that dome, and the same
  mutators found every spot on its floors at z 31 (run D). A project that only grows the map (run E, no change to
  write tiles near) found them too. Why the game's tile build passes the dome is not read: it collides with nothing
  (`bCollideActors` false), but F-270's corn, which collided with nothing too, filled its tiles.
- **Which maps.** Act1_IntroLevel's two domes (`XComLevelActor_127`, `_168`) are the only ones found with Blocks
  walking on; URB_Bar, URB_TrainStation, URB_FastFood, URB_PierA, DLC1_1_LowFriends, TempleShip, CSmallScout_DirtRoad,
  LSupplyShip_ForestGrove, EWI_ChryssalidHive and URB_StreetHurricane switch it off on theirs. GroundPlaneBlack
  pieces on URB_CommercialStreet and URB_OfficePaper_EWI keep it on (not looked at further). On Act1_IntroLevel every
  Build that changes something writes the tiles round its changes with no floor until the battle's rebuild; the
  game itself places the terror civilians and pods' other aliens from the stored tiles too (F-157).
- **The bakes say so.** Over the stock bakes of the three maps whose sky pieces keep Blocks walking on: Act1_IntroLevel's
  dome holds every one of the map's 14,136 stored tiles in the occupancy step's box, and 11,360 of them are stored
  not occupied; its second dome (`XComLevelActor_168`, under the map) and the black ground planes of
  URB_CommercialStreet and URB_OfficePaper_EWI reach no tile.
- **Fix.** [tile_world.py](../tools/bake/tile_world.py) leaves the sky's backdrop (a piece whose every mesh is one of
  the Skybox package's: native_copy.sky_dome) out of the occupancy step, and
  [native_copy.py](../tools/bake/native_copy.py) `touches_tiles` counts it as touching no tile, so a copy or delete
  of one seeds or rebuilds none. The game's own reason is still not read. Tests: test_start_tiles.py `IntroSkyDome`
  (on the install's Act1_IntroLevel: the dome fills no tile; 40 of its stored floors, worked out again, stay floors;
  all 40 lost them with the rule off). The report's project, built again, stores 1,841 floor tiles (none before);
  played, Long War placed every pod and Meld spot at z 31 with no failed search (EXP-143 run B).

### F-383: A mission level that removes `deleteme` takes the variant's own landing when an EXALT kind is added
**Fixed and played** (13 December 2026, [EXP-142](experiments/EXP-142-pack-landings-and-air-spawns.md) runs A and
A1, LWR v3; the install's mission levels read offline; the fix played in
[EXP-143](experiments/EXP-143-landing-tags-and-intro-sky-fixed.md) runs A and A2). KB-72, out with the fix.
- **Seen.** A Slaughterhouse variant keeping its abduction and council bomb and adding a data recovery: the bomb
  mission put all six soldiers on one tile inside the slaughterhouse, beside two active Sectoids, with
  `XComLZMutator: Error! Can't find LZ objects!`, `XComSpawnMutator: Error! No player spawn points found!` and
  `XGPlayer.LoadSquad`'s `Accessed None 'kSpawn'` (F-90's fallback). Its abduction landed normally.
- **Cause.** With an added data recovery or covert extraction the Build tags the map's own landings `deleteme` in the
  variant ([stream_edits.py](../tools/editor/stream_edits.py) `donors`, the spec's `retag`), for every EXALT level
  removes that tag as it loads (F-328). The tag is in the map, so every mission of the variant has it. The 20 other
  mission levels of the install with a `SeqAct_RemoveActor` remove `deleteme` on `LevelLoaded` as well:
  `URB_Slaughterhouse_Stream` (the bomb on Slaughterhouse, Boulevard, Fast Food and Street Hurricane),
  `URB_CemeteryGrand_Bomb`, `URB_HighwayBomb_Stream`, `URB_TrainStation_Stream`, `URB_Trainyard_Stream`,
  `URB_CemeteryGrand_Stream`, `URB_IndustrialOffice_Stream`, `URB_StreetOverpass_Stream`, `URB_Truckstop_Stream`,
  `URB_HighwayFallen_Stream`, `URB_StreetHurricane_Stream`, `URB_CommercialAlley_Stream`, `URB_PierA_Stream`,
  `URB_PierA_StreamB`, `URB_ResearchOutpost_Rescue`, `URB_ResearchOutpost_Stream`, `DLC1_1_LowFriends_Stream`,
  `DLC2_1_Portent_Stream`, `EWI_HQAssault_Stream` and `EWI_ChryssalidHive_Stream`. Six bring a landing of their own
  (Commercial Alley's, the Pier's two, Research Outpost's two, Low Friends'), which the removal leaves; the others
  bring none (EWI_HQAssault_Stream's 24 points are loot points; Portent's, Street Hurricane's and Train Station's
  levels place one soldier-type point each, not a landing), so on them the squad has no landing to start at. Long War's landing mutator, run for a bomb while its bomb mutator is active,
  finds no landing actors once the level has removed them; had it found them, it spawns the new ones with their tag.
- **The compiler said nothing** (before the fix): its `mission-donor-landing` warning covered a kept EXALT mission alone.
- **Fix.** Not `FogPod`, which the game's levels remove for their own reasons and the EXALT cleanup reads as fog
  pods: a tag no level of the game removes, one for each landing, and a removal of it in the one level that is to
  take the landing.
  - [stream_edits.py](../tools/editor/stream_edits.py) `donors` tags each of the map's own landings and its grounded
    Skyranger `<group>_MapWorkshopLanding` (`landing_tag`: its soldier points' tag first, so the game keys the landings
    apart and in the same order, F-96, beside a landing a mission level brings, which is tagged `Group0` or
    `XComSpawnPoint`); a landing the map tags `deleteme` or `EXT_deleteme` keeps its tag. The spec's `retag` gives
    each actor its tag, and `streamRemoves` the tags each added kind's level removes.
  - [landing_removals.py](../tools/bake/landing_removals.py), run by [stream_copy.py](../tools/bake/stream_copy.py)
    `--removes`, adds to the variant's copy of the donor level a Remove Actor for each tag: a clone of the level's own
    removal of `deleteme`, chained behind it on the level's load, read back.
  - The compiler's warning for a kept EXALT mission whose level brings no landing is gone: the map's landing stays
    for it, as in the game. Two landings, one of the map and one a kept level brings, that the game keyed as one
    group by a shared tag are two groups now (a variant of an EXALT base map that keeps its EXALT mission and adds
    the other kind); either is a landing.
  - Tests: test_stream_edits.py `LandingTag` (the order beside every tag the install's maps and levels give their
    landings) and `AddedExalt`; test_stream_copy.py `LandingRemovals` (both donor levels; a level that removes
    nothing as it loads is refused). Played: the report's variant built again landed its council bomb at Long War's
    line and its data recovery at the level's own landing, the map's removed (EXP-143 runs A and A2).

### F-382: The cover step's floor under its location meets a box element the line starts inside
**Fixed, read offline** (12 December 2026; [floor-under-check.py](evidence/floor-under-check.py) over the LWR v3
lab copy's base maps, the record in [floor-under-check-2026-12-12.json](evidence/floor-under-check-2026-12-12.json)).
- **What**: the cover step's floor under its location (step 6 of [cover-build.md](native/cover-build.md) section 4:
  a line from the location at the tile's centre height down 36) on a map whose tile centres stand inside a floor's
  collision box. URB_PoliceStation's road is one box element (KBoxElem) from 21 under its top to its top, and the
  map's tile centres stand 17 under the road's top, so the line starts inside it. The tile build let a line pass
  through a box element it starts in (F-152's reading for the floor search), found no floor and gave the tile no
  cover; the map's bake has the cover, its location at the tile's centre height, where a hit at the line's start
  puts it.
- **Seen**: every candidate tile of 91 base maps (295,132 tiles; Act2_Pier, DEMO_SonOfFacemelt, DLC2_2_Deluge,
  EWI_HQAssault_MP and URB_Trainyard passed the check's memory limit, Command1 has no level volume), the bake's own
  flags and floors as the inputs. With step 6's line meeting such a box element at once, 915 more tiles have the
  bake's straight cover flags bit for bit (292,850 to 293,765) and 1,060 more its location too; none that had them
  lost them. 28 maps gain, most of them the city maps: URB_LiquorStore 181 tiles, the Commercial Alley and Street
  maps 77 to 101 each, URB_PoliceStation 59.
- **Cause of KB-71** (F-377): the Build's start tiles ([start_tiles.py](../tools/bake/start_tiles.py)) worked out
  the road tiles round the police station's flipped sedan with that rule and wrote them with no cover. Any Build's
  start tiles near a change on such a map lost their cover the same way.
- **Fix**: [tile_rule.py](../tools/bake/tile_rule.py)'s step 6 asks the line check to meet a box element it starts
  inside (`FLOOR_UNDER_BOX`, [tile_world.py](../tools/bake/tile_world.py) `trace(..., inside_box)`); the floor
  search keeps F-152's reading. Tests: test_tile_rule.py `FloorUnderTheLocation`, a line in `Sweeps`, and
  test_start_tiles.py `PoliceStationRoad` (the eight road tiles left as baked).
- **Not read**: the exe. Why the floor search's line (a MultiLineCheck) passes through a box element it starts in on
  most maps while this one (a SingleLineCheck) meets it is not known.

### F-381. Both EXALT missions remove the pods and vapour on a shared Fast Food build and respect individual choices
**Verified** (11 December 2026, [EXP-140](experiments/EXP-140-exalt-cleanup.md), LWR v3).
The original EXALT actions (F-380) took the map's three fog pods and shut down their vapour in both
mission kinds. Abduction kept all three. Nearby steam and a protected body and webbing stayed. A data
recovery save loaded with the same result. On a second Build, Keep on one pod kept its vapour too.
The operative walked onto the tile of another pod that the mission had taken out.
Older projects with added EXALT missions open on Keep dressing to preserve F-343 and F-373.

### F-380. The original EXALT removal actions can match both a pod and its vapour on one shared map
**Read offline** (11 December 2026, [EXP-139](experiments/EXP-139-original-exalt-cleanup.md)).
Enemy Within's `SeqAct_RemoveActor.Activated` matches the LWR 2.x and v3 copies byte for byte. A level's
`FogPod` action also shuts down emitters carrying that tag. The separate battle-start pass only looks
for level actors. Fast Food's vapour carries `Emitter`. With the original tags allowed through the Build
and its three vapour emitters tagged `FogPod`, the unmodified removal actions selected the pods, vapour,
other tagged dressing and the map's landing for both EXALT missions. Abduction selected none. Actual
play, including cover on the vacated tiles, remains untested.

### F-379. A mission level can select six actors by tag in a shared map's files while leaving the map's stored tiles unchanged
**Read offline** (11 December 2026, [EXP-138](experiments/EXP-138-mission-map-edits.md), quick Builds on the
LWR v3 lab copy). On URB_FastFood a private tag given to the three fog pods, their three vapour emitters and
the copied data recovery level's `FogPod` removal action matched those six actors for data recovery alone.
Both EXALT levels kept their `deleteme` action (F-328). The map's tile container stayed the same. An ordinary
Build with those six actors deleted and the same three missions changed 44 tiles' static flags, even ignoring
the seed bit, and gained two floor entries. The battle can place units before it rebuilds the tiles (F-157).
The tag edit was made by hand on copies. Its effect on play and on loading a save is untested.

### F-378: What `patch_hide_randomized_objects` does in a battle, and what a map is without it
**Verified** (11 December 2026, [EXP-137](experiments/EXP-137-patch-levels-editor-builds.md): URB_Bar with the
level's script off, URB_Trainyard with the level off, the game's own URB_Bar as the control).
- **As shipped:** Long War streams the level into many maps' abduction records. It holds 26 DynamicVolumes, 26
  SquadVisiblePoints and 10 rework areas, and a script the reader takes as one change (it waits for the battle and
  branches on a Second Wave option). At load the script moves all of them to (0, 0, -1000); once the battle runs it
  hides each meld container and puts one volume, one point and one area on it, which show the container when a
  soldier sees the point. On the control 25 of 26 volumes, 25 of 26 points and 9 of 10 areas read (0, 0, -1000),
  one of each stood on the map's one container, and the container read hidden. The container still read
  `bBlockUnitVisibility=True`.
- **Its script off** (the Patches view's script tick): every volume, point and area stays where the level saves
  it (the points on the map's ground, the volumes and areas north of the grid), and the meld containers are not
  hidden and block sight as their class does. No script warning came of it in the run.
- **The level off:** none of it is loaded (`getall` does not know the classes), and the containers stand as the
  game makes them.

### F-377: A low cover block adds its cover at its base storey; over a piece that fills that storey it adds nothing
**Verified for one block** (11 December 2026, [EXP-137](experiments/EXP-137-patch-levels-editor-builds.md), variant
c). `patch_policestation`'s `XComLevelActor_2`, a low block (96 tall) over a flipped sedan, was deleted. The map's
saved tiles fill the sedan's front columns at two storeys and its rear columns at the lower one only; the block
alone fills the rear at the storey above. With the block gone, soldiers east of the rear, south of the rear and
south of the front all read low cover toward the sedan (value 30; the east one's flags as the map saves them),
and moves onto the front and the rear tiles were refused.
- **For the view** (`patch_rules.js` `partAdds`, rule 8): a tile is 64 tall and a low block 96, so a low block
  always reaches into the storey above its base. Counting those upper tiles made the view say the block adds
  cover on 4 of its 8 tiles. A low block's columns are counted by their lowest tile under the block.
- **The Build's start tiles were wrong there** ([start_tiles.py](../tools/bake/start_tiles.py), `coverTaken 8`):
  its tile build took the cover off eight road tiles round the sedan once the block was out, where the battle
  keeps it. The tiles are seeded, so the battle's rework writes them again as it starts; until then the built
  map's tiles had no cover there (KNOWN-BUGS.md KB-71). Traced and fixed (F-382): the cover step's floor under its
  location starts inside the road's collision box, and the tile build let that line pass through; the sedan was
  never the cause.

### F-376: A change that names a deleted part keeps running for the parts kept (rule 1 as played)
**Verified** (12 December 2026, [EXP-141](experiments/EXP-141-rule-1-kept-change.md), on the LWR v3 lab copy; the
cut it replaced, 11 December 2026, [EXP-137](experiments/EXP-137-patch-levels-editor-builds.md), variant a).
`patch_bar`'s dumpster change gives each of two dumpsters a destroy action for its hidden cover block.
- **Cut whole (rule 1 as first built, EXP-137):** with one block deleted the compiler cut the change; no destroy
  action existed in the battle, and the other dumpster destroyed left its block: the soldier beside it kept high
  cover (flags 8194, value 50), the tile could not be entered, and the block read hidden and attached.
- **Kept (EXP-141):** with `XComLevelActor_3` deleted and the change left in, both dumpsters had their destroy
  action, `_62`'s still naming the copy's `XComLevelActor_3`, which the copy keeps as an object but places in no
  level. The kept block's dumpster (`_61`) destroyed, its action's target read None (the block destroyed); after a
  round the soldier north of it read no cover (flags 0, value 0) and walked onto the dumpster's tile. The deleted
  block's dumpster (`_62`) destroyed, its action's target read None too, with no script warning of it; nothing
  crashed or hung, and the game played on. The only script warnings after load were the blast's own (`Accessed None
  'EventInstigator'` in `ApplyDamageToMe`, a blast with no instigator).
- **In the editor:** a change whose losses are all parts the project deletes, and that names others it keeps, now
  keeps running for them ([patch_edits.py](../tools/editor/patch_edits.py) `needs`, the page's
  [patch_rules.js](../tools/viewer/web/patch_rules.js) `runsFor`): the compile notes it (`patch-needs-kept`, a note),
  and the Patches view's row, panels and Delete hint say it runs for the kept parts and does nothing for the deleted
  ones. A change with every part it names deleted is still cut (a note `patch-needs`), and one cut by a deleted area
  it chooses by still warns of the parts kept (`patch-needs-kept`, a warning).
- **Played for one kind of change only:** a destroy action (`destroy-with`). The rule takes every change the same way;
  a change that hides or attaches its parts with one of them gone is not played.

### F-375: The editor's own Build of a patch level's script edits plays as the editor says
**Verified** (11 December 2026, [EXP-137](experiments/EXP-137-patch-levels-editor-builds.md), variants a and b, on
the LWR v3 lab copy). It verifies F-374 in the game.
- **A change off, and two changes cut by one edit** (`patch_bar`: the fences' change switched off, the dumpster
  change cut with a deleted block; one link written None, the second link of an output whose first still runs):
  the fences block sight again, no destroy action exists, the ladders' change on the other link ran, and no log
  line names a sequence op.
- **A change before a fork off** (`patch_trainyard`: the link into it led to the first op after it, two links
  added after the output's own): the change did not run, and each of the three ops after it did (Set Cover in two
  areas, the vehicle ladders), with the box stacks' change on the same output unchanged. The ops start in another
  order than as shipped; nothing of theirs is shared, so the order shows in nothing.
- **A script off and a level off:** F-378.
- **An area sized by the Build** (`stream_copy.py --areas`, the volume's proportions kept): the copy's volume
  reads the centre and scale written, a diagonal cover mark outside the new cube kept its cover (flags 65540,
  value 50), and the ladder inside it still climbed.

### F-374: A patch level's script switched off, or a change of it cut out, in the variant's copy reads back as asked for every change the install's levels hold
**Read offline, then played** (11 December 2026, the census `tools/upk/audit_patches.py --cut` over the LWR v3 lab
copy's 90 patch levels, the Build's own copies of `patch_bar` left out; the patch levels plan, Part E). Played for
one change of each kind in EXP-137 (F-375).
- **How it is cut** ([kismet_skip.py](../tools/bake/kismet_skip.py)): each link into the change is led to where the
  change leads out. A change that ends its branch has the link's LinkedOp written None, its InputLinkIdx kept (the
  engine passes over a None link, F-368); a change with one next has the link pointed at it in place; a change before
  a fork has its first link pointed on and a link more on the same output for each other next. A script off is its
  enabled events switched off. No op is `bDisabled` and no object list link is emptied.
- **The census:** 80 scripts off, nothing reached from their events; 206 changes cut alone (169 ending their branch,
  21 with one next, 16 before a fork), each copy read back (what the events reach: every op of the change gone,
  every op the source reached otherwise still reached, the same events, every other op and property unchanged) and
  its script read again without error. Of the 21 changes listed under the five scripts read as one, 20 cut alone read
  back too (they are not switched one by one: the plan's rule 4) and one has no single way in.
- **Two changes in a row are one cut:** cut one after the other, the later change's way in is a link of an op the
  first cut leaves unreached, and the read back refuses it (the copy still reaches the later change). The compiler
  folds them into one edit, the head's ways in led to the last one's next.
- **Played since** (F-375): a change cut, two cut by one edit, a change before a fork (every op after it ran; the
  order of their start differs from the source's and showed in nothing), a script off and a level off.

### F-373: An added EXALT kind's level still removed a copied fog pod or piece of terror dressing, and left the effects copied beside it
**Fixed** (11 December 2026). Reported of variants of the converted Enemy Unknown maps with an EXALT mission added:
their fog pods were gone and some of their effects stood where they had been. Read offline from such a project, a
variant of EU_Museum_Euro with a data recovery added; the map's own pods and dressing are kept on those maps as on
the game's (84 actors of EU_GasStation retagged by a quick build).
- **Cause.** F-343's fix tags anew the actors of the map's own level that the EXALT level would remove, read from the
  map as it was before the edit (`native_spawns.kept`). The project's copies are new actors of the variant, and a copy
  has its source's tag: the one its bytes save, or its archetype's (URB_Bar's five fog pods save none and take
  `FogPod` from `FogPod.Archetypes.ARC_FogPod`). This project copies the map's two fog pods (`XComLevelActor_30`,
  `_32`, both `FogPod`) with 28 of its emitters, which are tagged `Emitter`, and a body (a KAsset tagged `deleteme`):
  the level's `SeqAct_RemoveActor` (F-328) took the pods and the body and left the emitters. Any map does this, the
  game's own too, for a fog pod or piece of terror dressing copied, placed from a prefab or carried as an effect.
- **Fix.** The Build tags those copies `MapWorkshopKept` too, after every copy is made: each new actor's tag read from
  its own bytes, else its archetype's ([native_spawns.py](../tools/bake/native_spawns.py) `kept_added`,
  `grown_tag`; called beside `kept` in [native_copy.py](../tools/bake/native_copy.py) `edits_in_place`); the record's
  `retagged` lists them with `added`. The compile's note (mission-donor-kept) names the copies.
- **Checked** offline: the bake suite's `test_a_copy_an_exalt_level_would_remove_is_kept` (copies of URB_Bar's fog
  pod and a dressing emitter tagged anew, a copied lamp post not); the project quick-built again, three copies kept
  (the two pods and the body), and no actor of the built map tagged `FogPod`, nor `deleteme` but the map's own
  landing. Not yet seen in the game.

### F-371: A patch level's blocks, ladders and rework areas moved, sized or deleted in the variant's copy play as placed
**Verified** (10 December 2026, [EXP-136](experiments/EXP-136-patch-level-edits.md), URB_Bar with a copy of
`patch_bar` edited through the Build's own stream stages).
- **A hidden cover block moved** to open ground gives high cover at its new tiles (soldiers beside it read cover
  value 50 toward it; a move onto its tile is refused), with the base map's tiles seeded and rebuilt there as for a
  moved mission object.
- **A block deleted** (its slot emptied) is out of the level: its component reads not attached. Nothing warns.
- **Where a block stands inside tiles its map piece already fills** (this map's vans and dumpsters), moving it away
  or deleting it changes nothing a soldier can see: the piece's own baked tiles give the same cover and refuse the
  same moves.
- **A hidden ladder moved one tile** along a wall with floor at both ends is climbed at its new place for the roof
  tile at its top; the map's own ladder climbs without the hidden one beside it.
- **A rework area moved, or sized down by a uniform scale,** no longer reworks the tiles it left: diagonal cover
  marks there keep the flags the Build wrote, while a mark in an area left alone loses them (KB-22's cause, and
  the way round it).
- **A light moved** reads at its new place in the game and changes nothing that can be seen (F-372).

### F-372: A patch level's point light lights nothing in the game: a static light in a level with no baked lighting
**Seen for one light** (10 December 2026, [EXP-136](experiments/EXP-136-patch-level-edits.md), `patch_bar`'s
`PointLight_4` on URB_Bar; the rest told from the files).
- With the light at its shipped place in one variant and 480 away in the other (radius 1024, brightness 1,
  enabled in both), three pairs of pictures taken with the same cameras and the fog lifted are the same but for
  an animated glow and a lamp's flicker: no surface is brighter near the light in either.
- The light is a `PointLight` (the static class) with default values, baked into no piece and with no shadow map
  (`bakedInto` and `shadowMapped` empty in the export), in a level built without lighting. `patch_bar`'s three
  stand by the two ladders and a van the patch works on: they read as the author's working lights.
- The 90 patch levels hold 240 actors of that class and no other light class. That none of them lights anything
  is told from the class and the levels' lack of baked lighting, not seen; whether one lights a unit standing by
  it was not looked at.
- For the editor: a patch level's lights are not parts to move or delete; the Patches view can name them as
  working lights or leave them out.

### F-370: Plain Enemy Within streams no patch level; every `patch_*` is Long War's
**Read, not played** (10 December 2026: Long War's installer keeps the game's own `DefaultMaps.ini` beside its files,
`<install>/XEW/Long War Files/(LW Backup) DefaultMaps.ini`, the same bytes in every copy looked at; that it is the
plain file is told from where it lies and what it holds, no plain install was run).
- It has 134 records and 45 stream names, none starting `patch_`.
- All 90 `patch_*.upk` of an LWR install are version 845, licensee 0 (UDK builds); the game's own packages are
  licensee 64.
- So a view of patch levels is Long War's alone, and has no row on a plain install.

### F-369: A patch script's volume choosers are reproduced by the volume's brush box, not by the cube the battle reworks
**Read, not played** (10 December 2026: the two known cases and a sweep of 40 volume choosers over the cached
exports, against the patch packages' brushes; the natives of `IsOverlapping` and `Encompasses` not read).
- **The two cases.** On URB_Bar, `patch_bar`'s two choosers (ARC_Dumpster_A touching rebuild volumes 0 and 11) give
  `XComDestructibleActor_62` and `_61`, 2 of the map's 6 dumpsters; on CSmallScout_Farm, `patch_farm`'s chooser of
  an `XComInteractiveLevelActor` in volume 0 gives `XComInteractiveLevelActor_0` alone. A piece's box (its
  components' boxes united) against the brush's world box (`scene_metadata.volume_bounds`) gives exactly these.
- **The cube is too large.** The cube centre ± radius of `rebuildSpheres` (what the battle reworks, F-150) holds
  the brush box and took more pieces in 20 of the 34 choosers that could be compared: on URB_Trainyard 231 pieces
  against 72.
- **`Encompasses` tests a point.** The engine's script declares it as the actor's centre being inside the volume;
  three choosers of that kind give other sets by box overlap than by the actor's location (10 against 1, 12 against
  7, 3 against 1).
- **What boxes can't tell.** A class filter takes subclasses; a tag filter needs the pieces' tags (six choosers in
  four levels, and the map's pieces often carry a tag that is not their class); a piece that collides with nothing
  is probably not taken by the game though its box overlaps; a chooser read through Access Object List at First
  takes one actor of those found, the first in the world's order (`patch_bar`'s two).

### F-368: A Kismet link whose `LinkedOp` is None is passed over by the game; an output's `bDisabled` is no cut
**Verified** (10 December 2026: read in the game's exe, [research/native/kismet-links.md](native/kismet-links.md),
then played in [EXP-136](experiments/EXP-136-patch-level-edits.md)).
- `USequence::ExecuteActiveOps` (0xABF030) skips an output whose `Links` array is empty and tests each link's
  `LinkedOp` before anything else: a link removed from the array and a link kept with `LinkedOp` None both do
  nothing. The second is four bytes written in place.
- An output's `bDisabled` is read only where an impulse is set through `ActivateOutputLink` and the automatic
  outputs; four engine actions patch levels use (`SeqAct_AddInt`, `SeqAct_AddFloat`, the two vector helpers) and
  some game actions set the impulse themselves, past it. It also switches off every link of that output.
- An `InputLinkIdx` past the linked op's inputs hits the engine's array assertion; index 0 into an op with no
  inputs reads through a null pointer. A re-pointed link must name an op of the same sequence with a valid input.
- None of the engine's own actions that patch levels use reads through a None target; `SeqAct_AccessObjectList`
  reads its Object List link's first variable with no count check, so that link must never be left empty.
- **Played.** In a copy of `patch_bar` with one link re-pointed past a change, the changes before and after it
  ran and the skipped one did not (no destroy-actor action on the dumpsters; ladders rescaled; fences let sight
  through). In a copy with the link into the last change written None, the game loaded without a crash or a
  warning, the earlier changes ran and the cut one did not (the fences block sight as built).

### F-367: What Long War's patch scripts' actions do, read from their sources; some do not do what their name says
**Read, not played** (10 December 2026: the 50 `Seq*.uc` of the patch author's XComUDK and XComMapCleaner
packages, the game's own `SeqAct_RemoveActor` and `SeqAct_WaitForBattleRunning`, and the 14 engine classes the
patches use; tabled in [patch_actions.json](../tools/viewer/patch_actions.json): 66 classes, 34 actions, 13 flow,
9 choosers, 4 latent, 3 conditions, 3 events).
- `SeqAct_SetLOSBlocking` sets `bBlockUnitVisibility` to its own member, false where the op saves none; on a
  fracturing actor it also clears always-consider and ignore-for-cover.
- `SeqAct_SetCover` writes `bCanClimbOver` only under its test of `bCanClimbOnto`.
- `SeqAct_ClearDestructibleActorEvents` switches events off, it does not remove them, and never tests its
  `DamageOverTime` member though 6 ops save it.
- `SeqAct_AddDestructibleActorEvent`: 37 of the 122 ops save no trigger and so add to the damaged events (the
  default); four of its event types make no action (none is used).
- `SeqAct_RemoveActor` with no target removes every actor of its `Tag`; a chooser that found nothing hands it none.
- `SeqAct_GetActorByName` and `SeqAct_GetActorByArchetype` stop at the first match over every level loaded and keep
  their last result when nothing matches.
- `SeqAct_SetLocation` sets the rotation too unless the op saves `bSetRotation` false: 4 of the 17 ops turn their
  target to zero (told from the class's defaults; the native not read).
- A filter by class takes subclasses (`IsA`), by archetype the archetype's name, by layer or tag an exact name.

### F-366: Long War's patch scripts taken apart: 75 of 80 split into changes, by a rule that allows forks
**Read, not played** (10 December 2026: `tools/upk/audit_patches.py` over the 90 `patch_*.upk` of an LWR install,
`patch_bar`, `patch_farm`, `patch_truckstop_door`, `patch_clean_overseer_barrens` and
`patch_hide_randomized_objects` checked by hand against `kismet_links.py`).
- **The levels.** 80 have a script, 10 hold pieces and volumes only. An LWR install's records stream 87 of the 90
  (322 references in 171 of 187 records, 0 to 4 a record); `patch_hide_randomized_objects` is in 118 records. LWR
  3's files are byte for byte LWR 2's. The other streams are Firaxis's: 47 mission levels and 7 cinematics.
- **The flow is a tree.** Every script that runs has one Level Loaded event whose three outputs link one op.
  Choosers fill object lists; a For Loop over an action ends its branch; an action's output often forks.
- **A change** is one action (or a loop over one, with every action of its body) and the choosers that write what
  it reads. By a rule that lets a change have one op after it, 59 scripts come apart (342 changes) and 21 stay
  whole (flow 16, latent 4, events 1). With a change allowed several ops after it, the like branches of one fork
  taken as one change, and a loop's change taking the actions on its way back, 75 come apart into 227 changes
  (189 end their branch, 38 have something after) and 5 stay whole: `patch_abductor_farm` (its Level Loaded links
  nothing; it runs from a remote event) and the four with `SeqAct_WaitForBattleRunning` (`patch_deepwoods`,
  `patch_forest_trench`, `patch_marshlands`, `patch_hide_randomized_objects`, which also branches on a Second Wave
  option).
- **What the changes name.** 13 name one of the level's own actors (a block the script destroys with a dumpster);
  42 choose by one of the level's own volumes. Choosers: by archetype 155, by name 116, by class or archetype in a
  volume 49, by class 9, by tag 4, by layer 2.
- **Scripts that do less than they look.** Four levels' events link nothing, so their scripts never run; 11
  volume choosers name no volume and choose nothing; 5 loops never lead back, so their action runs for the first
  actor found; `SeqAct_MultiLevelStreaming`, `SeqAct_CommitMapChange` and `SeqCond_CompareBool` are reached by
  nothing. On `patch_bar` each dumpster area is read at First: one dumpster an area gets its block's event.
- **`patch_bar`**: three changes. The ladders (Set Scale 3D (1, 1, 1.001) on two ladder kinds, ending its branch);
  the two dumpster blocks (a destroyed dumpster destroys the level's own block; the fences come after it); the
  fences (Set LOS Blocking off on three fence kinds, ending the other branch).

### F-365: A stretched hold area's border is drawn at the stretch times its size and off its box: the border takes the volume's DrawScale3D again
**Verified** (9 December 2026; read from the decompiled `XComCapturePointVolume`, worked out offline on a tester's
project; played in [EXP-135](experiments/EXP-135-stretched-hold-area-border.md): a hold area stretched from 7 by 6
tiles to 9 by 4 drew its border on the box less 16 and counted the units on its new tiles, not on the old ones).
- **Reported.** A data recovery added to the converted Enemy Unknown museum, both of Police Station's hold areas resized
  by whole tiles (one to 8 by 21 tiles, the other to 14 by 4). In the game the active area's border ran far past the
  box the editor showed, along the building and deep into it. An earlier report (F-362's) had a border that stuck out.
- **Why.** `InitVisualizationComponent` takes `BrushComponent.Bounds` (the brush in the world, the volume's stretch
  in it), less 16 on each side, and gives the border effect `m_kVisualizerEffect` that size (its `Size` parameter) and
  the bounds' middle less the component's own as its translation (F-334). The effect is a component of the volume's
  actor, so it is placed and scaled with the actor: its size and its offset are multiplied by the actor's DrawScale3D.
  The game's own hold areas are unscaled, so that is right for them. The Build stretched a resized area by its actor's
  DrawScale3D (`stream_copy.box_volume`), so the border took the stretch twice, about the actor's place (which stands
  off the box's middle where the brush is off the actor's origin: Police Station's second brush by 448 along y). On the
  reported boxes the stretches were 2 by 3.5 and 2 by 0.67: the first area's border would run along y from -1936 to
  5008 for a box from -1152 to 864, the second's along x from -192 to 2432 for 480 to 1824. The count was right
  (EXP-125 point 5): touching goes through the brush as stretched.
- **Fix.** A capture volume's stretch goes on its brush component's `Scale3D`, its actor left unscaled
  (`native_copy.stretch_brush`): the brush's bounds and collision take a component's scale as they take the actor's
  (the component's LocalToWorld), and the border's component no longer takes it. A trigger volume and a no-spawn
  volume keep the stretch on DrawScale3D (they draw nothing). The readers of a volume's box take the component's scale
  too (`native_copy.volume_scale`, `scene_metadata.volume_bounds`). The test models the game's code
  (`test_stream_copy.game_border`): the border is the box less 16. Maps built before need building again.
- **Also.** EXP-135's project, a data recovery whose only edit is a hold area's box, failed to build: the map's own
  edit there is the Skyranger hidden after the landing, which the copy tool's "nothing to do" check left out
  (`native_copy.BuildState.has_edit` takes it now).

### F-364: A capture point's mesh fills the tile beside its place; a radar array's mesh comes from a content package
**Fixed** (8 December 2026; read from the export's meshes and the decompiled `XComRadarArrayActor`; reported from a
tester's play, not played since the fix). First committed as F-363 (1045affb and its ledger entry), a number the
finding on a piece that closes its tile already held.
- **Reported.** The editor drew a data recovery's encoder and transmitter at a tile corner where the game shows them
  in the middle of a tile.
- **Why.** Their meshes (`InfiltratorGear.Meshes.InfiltratorEncoder`, `InfiltratorTransmitter`, through the
  archetypes `ARC_Encoder_CapturePoint` and `ARC_Transmitter_CapturePoint`) have their origin at a corner: the
  encoder's spans 6 to 89 by 1 to 90 units from its place, the transmitter's 2 to 94 both ways (159 high). The
  levels put that place on a tile corner (Police Station's both), so the model fills the tile beside it. The editor's
  marker stood at the place.
- **The array.** `XComRadarArrayActor` saves no mesh: `PostBeginPlay` sets its collision component's mesh to
  `ExaltTriArray.Meshes.ExaltTriArray` from the content manager (RadarArrayResources, loaded by `?RadarArrays=1`,
  F-342), with no offset of its own. The mesh is centred on the array's place, about 139 by 120 across and 224 high.
- **Fix.** The EXALT parts are drawn as their models (`exalt_models.js`): a capture point of the map's own level is
  its stream's piece, one of an added mission's is the donor's piece from the library, an array is the content mesh
  (`library.content_model`, GET /library/model.json). The marker, gizmo and box select stand at the model's middle, a
  click on the model picks it, and a capture point's move keeps its model inside its hold area. Both move in the Snap
  setting's steps (the game reads them where they stand). The compiler's mission-capture-outside allows the place 16
  units outside the box (`CAPTURE_SLACK`).

### F-362: A hold area counts a unit whose tile's middle is up to 14 units outside its box; the editor counted middles inside only
**Fixed** (8 December 2026; the rule read from the decompiled `XComUnitPawn` and `XComCapturePointVolume`, the
counts taken offline on a tester's project; not played since the fix).
- **Reported.** A data recovery added to URB_SmallCemetery, its first hold area placed with Snap off and its sides
  stretched by hand (box x -1678.05 to -1110.45, y 1494.36 to 2150.82, z 128 to 384) round a tomb on a platform
  at 128. The editor filled 30 floor tiles (5 by 6, the platform). In the game the area's border ran over the steps
  and the walk below the platform, and a unit a tile out on each side still counted.
- **Why.** The area counts the pawns touching its brush (F-334). A pawn's collision cylinder is 14 round
  (`UnitCollisionCylinder`, `CollisionRadius` 14) and 64 half high, its middle 64 over the unit's floor (the mesh set
  down by `CollisionHeight`; `XGUnit` puts a unit's location `CollisionHeight` over the tile's floor), so it reaches
  from the floor to 128 over it. A face 14 units or less outside a tile's middle takes in the units on that tile, and
  a floor less than 128 under the box's bottom reaches up into it. That box's faces stood 2 to 9 units short of the
  next tiles' middles all round, so the game counted 56 tiles: the platform's 30, the walk at 64 and the steps at 106
  and 107. The border the game draws is the box less 16 on each side, so it ran over that ring too.
- **Also.** The ground's floor surface at 64 under the platform's top at 128 is a saved floor tile with no room for
  a unit; the page's filter of such tiles (KB-57's) left out only those less than one level under another and so
  counted 18 of them (48 shown before the fix).
- **Fix.** The page's count (`stream_records.js holdTiles`) takes a tile whose middle is within 14 of the box across
  and whose floor is under its top and less than 128 under its bottom, and leaves out a tile with another of its
  column less than 128 over it (`standingTiles`); the compiler's empty-area warning (`mission_edits.mission_objects`)
  uses the same reach by levels. The panel says how many counted tiles lie outside the border the game draws, and
  that sides on tile lines make the two agree. On the tester's project the page now fills the 56.
- **Also (KB-69, fixed the same day).** The list's Place put the hold area by the Snap setting and moved its group by
  the box's shift, while the group's arrows go by whole tiles: placed with Snap off, the capture point and camera point
  stood off the tile grid for good (the reported encoder 3.5 units off a tile line one way and 41 the other, where
  Police Station has it on a tile corner), and the capture point couldn't be moved apart from its area. Now a hold
  area is placed, moved and sized by whole tiles only (the game draws no border by halves), placed with its group as
  its level has it, so its capture point lands on its tile corner; and its capture point, with its camera point, moves
  by itself within the area by whole tiles (`stream_records.js holdFace`, `heldMove`; the compiler's group check
  leaves the volume out, `compiler.stream_groups`). On the tester's project, Off the map and Place again with Snap off
  gave a 7 by 6 box on the tile lines and the encoder on a tile corner.

### F-361: A burst off the end of a fracturing wall breaks only the columns its narrowed box meets
**Explained** (8 December 2026: EXP-133, runs d and e, on a made wall 768 long lent to URB_Bar; the rule read from
the decompiled `XComFracLevelActor.RecordDamageEvent` and the game's damage code).
- **Seen.** `ExplodeIt 200 100 1000` 49 units before the wall's start and 95 to its side: the log shows the wall
  taking the 1000, a tile rebuild of 35 tiles follows, and the wall loses its first tile only. The same burst beside
  the wall's middle opens a hole of about three and a half tiles (a rebuild of 71, then 109 tiles).
- **Why.** The game tests a fracturing piece's columns against the blast's box drawn in by 96 on each side (a burst
  of radius 200 has a box of 208), not against the radius. Columns inside the radius and outside that box are
  left, and once any column was damaged the second pass that would reach them is not run.
- **For checks.** Aim a test burst beside the middle of a wall, not at its end, and take the pictures before and
  after from one camera set by hand (`SetOverheadCameraParameters`, `SetCameraYaw`, `ViewLocation`): `aim` leaves
  the camera turned, and a one-tile break is easily missed between two views.
- **Also seen there.** A backdrop car whose collision is off (`bCollideActors` off, its component's rigid body
  disabled), lent from a converted Enemy Unknown map, behaves as F-270 says: its tiles are closed to a move
  (`PathActionEmpty: True`), and it gives no cover.

### F-360: A piece of a converted Enemy Unknown map saves one list Enemy Within's classes lack: its floor component's
**Verified** (8 December 2026: the import map lending plan's L2, the three converted maps' closures read offline;
played in EXP-133, runs d and e: four pieces of the converted Gas Station lent to URB_Bar draw, break and are
destroyed with a clean log).
- **Seen.** Every closure of a piece of the converted Gas Station and the two Museums that holds a floor component
  (246, 146 and 164 recipes) saves `XComFloorComponent.OwnerMeshComponents`, which Enemy Within's script no longer
  declares; nothing else any closure saves is missing from Enemy Within's classes, and no class is.
- **Why it is harmless.** Enemy Within's loader skips a property its class doesn't declare. Its own default level
  piece saves this one (research/native/building-cutaway.md), and the converted maps save it on every floor and play
  with a clean log (research/eu-maps-log.md, EU-10).
- **Fix.** `transplant.undeclared` finds what a closure of Enemy Unknown's cook saves that Enemy Within's classes
  lack, and the library lists such a piece as one that can't be placed; this list (and the floor volume's
  `m_aCachedActors`) is let through as `SKIPPED_AT_LOAD`. A built map with lent pieces reads back whole with Enemy
  Within's schema, the floor components' list untyped, as it is in the converted maps.

### F-359 · A thin strip of road paint could lose every bounce sample in a baked Build
**Fixed** (KB-67, seen 8 December 2026, traced and checked offline 13 December in
[EXP-149](experiments/EXP-149-road-paint-relight.md)).
- **Seen.** Moving `StaticMeshActor_0` 96 units east on URB_FastFood and its imported copy also removed the
  grounded Skyranger. Removing the ship alone reproduces the failure on `StaticMeshActor_134.StaticMeshComponent_607`.
  The atrium mall on URB_OfficePaper_EWI hit it on `XComMergedLevelActor_21.StaticMeshComponent_381`.
- **Cause.** The edit reached texels on one strip while the sampling grid landed on other strips. Filtering out
  distant samples left `bounce.smooth` asking SciPy for zero neighbours. NumPy raised a zero-size maximum error.
  F-292 concerns a copy covering no texel at all, which remains an exclusion.
- **Fix.** When the smoothing margin contains no samples, `relight.gather_indices` samples each reached texel
  before and after the edit. Both recorded edits fell below the write threshold. A test light over the paint
  changed all six reached texels in the written Fast Food map.

### F-252: A grown grid reached into the map's camera blocking volumes, and the camera turned straight down in them
**Verified** (28 November 2026, a report on Act1_IntroLevel: the battle's camera often turned to look straight down,
as if inside a wall, on a map whose grid was grown; read offline from the decompiled game scripts and the install's
packages; fixed the same day; played in [EXP-104](experiments/EXP-104-grown-grid-camera.md): straight down over the
new strip before the fix, the usual angle after).
- **The camera's rule.** `XGCameraView.PitchCameraToAvoidObstacles`, run while a view keeps its target in sight
  (`m_bKeepTargetInView`): when the target is hidden from the camera (`Helpers.isVisibilityBlocked`) or the camera
  stands inside any `GameCameraBlockingVolume` (`EncompassesPoint`; the list is gathered once, in `PostBeginPlay`), it
  turns the pitch down by 1/32 of a turn at a time, until neither holds or it is straight down, and eases there.
- **What the maps hold.** A cooked camera blocking volume saves no brush model; its shape is its BrushComponent's
  convex hull (`BrushAggGeom`, each `KConvexElem`'s `ElemBox` in the volume's space). Act1_IntroLevel (grid x -5377 to
  575, y -1248 to 576) has four, standing just outside its grid and 1,360 to 2,064 units high: x -2541 to 547, y 819
  to 2547; x 531 to 2179, y 1107 to 2835; and two to the south (y -3693 to -1197 and -1389). Of the 41 maps with an
  export in the cache read, 23 have such volumes; most stand outside their grid, some inside (HQ assault, Temple
  Ship, the supply ship).
- **The report's project.** It grows Act1_IntroLevel from 62 by 19 tiles to 62 by 35, from the map's corner: the new
  area is y 576 to 2112, which the first two volumes reach into, and its plain EW landing zone (286, 1007) stands in
  the first. A camera looking at a tile there stands about 900 units back and 900 up, inside the volume, so it turns
  straight down. The Build's grid growth (`shell.py --grid`) lays ground and tiles over the new area and leaves the
  volumes; only a clear of the pieces takes them out (`native_copy.CLEAR_PARTS`).
- **Only the camera reads them.** `GameCameraBlockingVolume` ignores every collision but a camera's (its class's own
  words), and the camera rule's sight test traces volumes only: units, shots, sight and paths go through them, and a
  cleared map has taken all of them out since the Clear map plan.
- **Fixed.** When the grid grows, the Build's shell stage (`shell.camera_volumes_out`) takes out of the level's actor
  list each camera blocking volume that stands outside the map's own grid and reaches into the grown one (its box
  from its brush, else from its saved hull: `native_copy.hull_box`); one that reaches into the map's own grid is the
  designer's and stays. The build's manifest names them (`shell.grid.cameraVolumesOut`). On Act1_IntroLevel grown
  to 62 by 35, `GameCameraBlockingVolume_0` and `_9` go and the two to the south stay.

### F-251: A cover blocker's +X face on a tile line leaves the next column's tiles marked occupied
**Open** (28 November 2026, [EXP-103](experiments/EXP-103-long-blocker-and-hiding-gable.md): read with
`tools/lab/save_tiles.py` from quicksaves of two maps with a 64-tile blocker; not looked into).
- **Seen.** A blocker (no cover) filling tile column x 40 of URB_Bar (world x 1056 to 1152) across the whole map,
  on the map as it is and on a cleared one: column 40 has no floor and is occupied, as it should; column 41's tiles
  keep their floor but carry the occupied bit on every row read, the build's own tiles too; column 39's do not.
- **What comes of it.** Nothing seen: soldiers walked onto column 41 from either side, and moves across the
  blocker were refused at every row. Whether the bit changes cover or a large unit's paths was not checked.
- **Likely cause.** The tile writer's occupancy test for the block takes its +X face, which lies on the tile line,
  as inside the next tile. Older cover blocks would do the same: the size bound raised by the fixes batch plan's D2
  does not touch the tiles' writer.

### F-356: The landing intro can tell where Long War landed the squad by the evac volume its mutator spawns
**Verified** (6 December 2026, [EXP-131](experiments/EXP-131-intro-volume-read.md) runs a to d on the LWR v3 lab copy;
LWR v3 beta 22's `XComLZMutator.u` and `XComGame.upk`, decompiled). Stage 2 of the Skyranger place plan is built on it.
- **Long War's landing.** `XComLZMutator.PostLevelLoaded` picks one of the map's lines at random and lays the landing
  out there: it finds the landing prefab's actors by archetype (`FindLZObjectsByArchetype`, every duplicate destroyed),
  spawns each anew from its old one as template at the line's place (`RespawnLZObjects`, `CalcLocations`) and destroys
  the old. The dropship volume (`SoldierSpawns_DrpshipVol_Arc0`, an `XComBuildingVolume` with `IsDropShip`) goes to
  `StartLoc + (0, -47, 32)` turned by `StartDir`, as spawns.py `place()` has it; a no-evac line (`ESL_NoEvacZone`)
  spawns none, a default line (`ESL_Default`) moves nothing. It stops for the two EXALT kinds and council types 3 and 4
  (F-336) and lays Hold the Line's out near the map's middle.
- **The intro's group number is not Long War's.** The intro's event gets `GroupNumber` = `XGBattle.GetSpawnGroup()`:
  the URL's `SpawnGroup` where one is forced, else `GetSpawnGroupIndex(m_kDesc.m_iPlayCount)` (native), the map's play
  count; Long War's line is picked apart from it. A test play's count is 0 (group 0, as F-97 and F-287 saw); in a
  campaign the group follows the play count, so a map of several landings can play another group's flight wherever
  Long War lands the squad.
- **The read.** XCOM's `SeqAct_GetExtractionVolume` walks every `XComBuildingVolume` and returns the first with
  `IsDropShip`, found at run time: the one Long War spawned (the game itself takes the last for its own uses,
  `XGLevel.InitFloorVolumes`, and the first for a covert extraction's AI). EXP-131: Kismet nodes in front of the atrium
  mall's case (Get Extraction Volume, Get Location and Rotation, Get Vector Components, Compare Floats against zone 2's
  box, log nodes) read `XComBuildingVolume_0` at (-1393, -2208), zone 2's line (-1393, -2161, 64) facing north, took
  zone 2's branch, and the flight landed at zone 2's flight place: the soldier whose point holds a piece (F-352) was
  left at (-2379, -3699, 190), as in EXP-130's run H, where the Skyranger place stood there. Group number 0.
- **As the Build writes it** (EXP-131 runs c and d, the project built in full): with the line lifted (Z 64.5) and the
  chain's six compares, the intro's rig stood exactly at flight 02's place behind zone 2 with the end taken out (run
  d), and with the end, the Skyranger kept, exactly at the Skyranger place (run c: F3 works). The soldier left where
  the ship landed rides with the rig, so with the end he stands in the air at the Skyranger place.
- **Plain EW.** No mutator: every landing's own volume stays until the intro's end (F-337), and which comes first in
  the actor list is the map's (landing 1's on 7 of the 20 maps with several landings read). So the chain tells only a
  volume Long War spawned: the Build writes each such line half a unit higher than its zone (spawns.py `LINE_LIFT`),
  and the box is a quarter of a unit up and down round where that line's volume stands. A landing the Build moves for
  plain EW gets its volume at `place()`'s for its zone (unlifted), and the map's own volumes stand 1.12 below `place()`
  for their own zones (57 of the 60 landings in the viewer cache; the other three 9 and 14 units off): every one misses.
- **What it gives.** The chain (tools/bake/intro_chain.py): a zone Long War lands at by a line with an evac plays its
  own flight behind it, zone 1 the Skyranger place's; a volume in no box falls through to the case as stage 1 has it
  (plain EW, a mission's own landing, a no-evac or default zone, Hold the Line). Corrects F-97's "under LWR the intro
  always uses group 0's place" for campaigns; F-350's "not tried" is answered another way.
- **The box's size** (the branch's second Codex review): the mutator puts the volume exactly where the line lays it out
  (EXP-131 read it to the unit), so the box is two units across, not half a tile: zones a little apart are told apart.
  A zone whose box still holds another zone's line volume, or a volume plain EW keeps (every landing where the map has
  it when no zone holds one), is left out; a line kept for an EXALT kind alone gets no entry (no mutator, F-336); an
  alternate zone's flight lands behind its squad's own place (AltSpawnLoc), its evac and box staying at the zone's.

### F-355: A kept Skyranger's engine sound stays off in a plain EW battle at a map's second or third landing
**Open** (6 December 2026, read in the Skyranger branch's Codex review, its finding 13; not played). KB-60.
- **Read.** On CLrgScout_TheBarrens each group's end of the intro shows its own object list (F-337) and switches off
  the other groups' Skyranger sounds. The Build adds the one kept Skyranger and its dust to every group's list
  (native_spawns.share_skyranger), but the toggles stay: group 1's end still switches off group 0's sound, the kept
  ship's. Long War plays group 0 every time (F-97), so only plain EW meets it.

### F-354: A map's grounded Skyranger can stand by no landing
**Fixed** (6 December 2026, the Skyranger branch's Codex review, its finding 3; read from the install's maps).
- **Seen.** landing_metadata pairs a grounded Skyranger with the landing whose frame is within 2,500 of it; on
  DLC1_1_LowFriends (PrefabInstance_8) and DEMO_SonOfFacemelt (PrefabInstance_9) none is, so the hidden Skyranger
  (the default since stage 1) left them in the map.
- **Fix.** Export 58 lists every grounded Skyranger (`skyrangers`: scene_metadata.skyranger_metadata, its dust with
  it); the compiler takes those by no landing out with the others, the Build finds their dust by the same list
  (native_spawns.unheld_actors), and the page hides them.

### F-353: The intro's Compare Int can send two groups to one flight place
**Fixed** (6 December 2026, the Skyranger branch's Codex review, its finding 1; read from `CIN_DropshipIntros`).
- **Seen.** CSmallScout_Roadhouse sends groups 1 and 2 to one Set Location (`A == B` and `A > B`), and
  CLrgScout_TheBarrens groups 0 and 2 to another (`A < B` and `A > B`). Since stage 1 (F-348's reading) the place
  took the first output's group only: Roadhouse's read as group 2, so a move of its landing 1 found no flight place
  and the intro flew to the old one; the Barrens' group 0 had none.
- **Fix.** A place's group is the lowest any output sends there (kismet_links.intro_anchors); export 58 carries the
  groups read so.

### F-352: A soldier point on a piece the soldier can't stand on leaves that soldier in the air at the intro's Skyranger
**Accepted** (6 December 2026, [EXP-130](experiments/EXP-130-intro-chain.md) runs A, B, D, E, G and H on the LWR v3
lab copy; the compiler's `landing-blocked` warning names the piece). A case of F-06.
- **Seen.** The squad landed at a zone placed for the experiment in the atrium mall, whose soldier point 5
  (-1585, -1777) falls on a trash can the project copied there (URB_TrainStation's `ARC_Trashcan_D`, at
  (-1584, -1776)). In every start at that zone five soldiers stood on points 1 to 4 and 6; the fifth unit
  (`XGUnit_6`, the order of the units is the order of the points) stayed at the height of the dropship's cabin
  (z 190) where the landing intro had set the squad down, its pawn's `Base` None: over the street at the Skyranger
  place in runs A to G, beside flight 02's place behind the zone in run H. Kept or hidden Skyranger, the intro's
  level left loaded or unloaded, near or far from the zone: always the same. Starts at the other zone (points on
  bare street) put all six on their points.
- **Cause.** The mutator lays the six points without looking at the tiles (F-06); after the intro the script puts each
  unit back at the place it noted, its point (`RestoreIntroPawns`, read in
  [skyranger-place-reads.md](skyranger-place-reads.md)), and where that tile holds a piece it can't stand on, the unit
  stays where the intro had it. A car roof (F-06) is a piece it stands on.
- **What the editor does.** The compile notes already warn of the piece on the point (`landing-blocked`, F-06); the
  warning now says what happens to that soldier. The user's own project's zones are clear of it.

### F-351: A Skyranger place west of the origin stopped the Build at the intro copy
**Fixed** (6 December 2026, found by a full build of the atrium mall project for EXP-130; checked offline).
- **Seen.** The Build's intro stage failed with `intro_copy.py: error: argument --place: expected one argument` for a
  place set by hand at (-517, 3815, -4.6): build.py passed `--place` and the value as two words, and argparse takes a
  word that starts with a minus for an option.
- **Fix.** The place goes as one word (`--place=<x,y,z,yaw>`); test_build's Skyranger case and test_skyranger's
  command line use a place west of the origin. Never in a release (the Skyranger place plan's stage 1, the same
  branch).

### F-350: At the landing intro's event the squad's pawns are already in the dropship's cabin
**Accepted** (6 December 2026, [EXP-130](experiments/EXP-130-intro-chain.md) runs A, B and D on the LWR v3 lab copy;
corrects F-346). The Skyranger place plan's stage 2 stops at stage 1 on it.
- **Seen.** Kismet nodes written into the atrium mall's intro copy in front of its case (Get Location and Rotation of
  the named variables `Soldier1`..`Soldier6`, `Mec1`, `Mec2`, Get Vector Components, Compare Floats against a zone's
  box) ran at the event, about 0.8 s after the intro's level streamed in, and read the first soldier at
  (-0.001, 339.2): the dropship's cabin at the rig's place in the intro's level, not the spawn point at zone 2 where
  Long War had put the squad (the log's `Spawn Point 1 Location: -1201.00,-1777.00,48.00`) and where the same pawn
  stood after the intro (-1393, -1681). Logged by log nodes cloned from the intro's own `SeqAct_Log_1`. So the flight
  fell through to the Skyranger place in every run; the zone's own nodes never ran.
- **What it gives.** No variable the intro's level holds tells where the squad landed: the slots hold pawns already
  attached to the cabin, the event's own variables are the group and the map's name, and the spawn points and player
  starts are the map's actors, which a streamed level's Kismet cannot name. The nodes themselves worked: the three
  Engine classes imported anew, the cloned log nodes, the reads and the compares ran with nothing in the log against
  them. The attempt is kept on the branch `skyranger-place-chain` (tools/bake/intro_chain.py, kismet_links
  `intro_chains`), not merged.
- **Not tried:** reading the squad's place in the map's own Kismet (its spawn points, after Long War's mutator has
  moved them) and handing it to the intro by remote events, which cross levels. Answered another way: the evac volume
  Long War spawns at its line tells the zone (F-356).
- Seen on the way: the slots as the event filled them for the default six: `Soldier1`..`Soldier3`, `Soldier5`,
  `Soldier6` and `Mec1` hold soldiers' pawns, `Soldier4` and `Mec2` none.

### F-349: A console event of the landing intro can play a flight in battle while the intro's level is loaded
**Read, not tried** (6 December 2026, the Skyranger place plan's read 5; Engine's PlayerController and the intro's
Kismet, [skyranger-place-reads.md](skyranger-place-reads.md)).
- `ce DS1` to `ce DS8` and `ce DS_Highway1` (`exec CE`, `exec CauseEvent`) fire the intro's "Play preview" console
  events, each of which plays its flight at the rig's place with the preview stand-ins.
- On the game's maps the level is gone when the intro ends; on a built map before F-344's fix it stayed; with the
  copy's unload named it goes, but where the Skyranger stays on the map (the unload left).
- Inferred: the real pawns, still in the named slots, are pulled into the cabin and not put back, and the preview's
  end runs the intro's end again (`CIN_IntroFinished*`, the unload). For checks: a preview right after the landing,
  before any move, judged by its look only.

### F-348: The intro reader took a two-landing map's second flight place for landing 1's
**Fixed** (6 December 2026, found in the Skyranger place plan's read 5; read from the intro and the code; checked
offline).
- **Seen in the read.** The five two-landing maps (CAbductor_Cliffside, CSupplyShip_OverlookA,
  LAbductor_FarmOutskirts, LSupplyShip_ForestGrove, LSupplyShip_RockyGorge) send group 1 by the Compare Int's
  'A == B' and groups 1 and 2 by its 'A >= B' to one Set Location. `kismet_links.intro_anchors` knew only 'A < B',
  'A == B' and 'A > B', and listed that Set Location a second time with no group, which `intro_copy.move_anchors`
  takes for landing 1's (group 0).
- **What came of it.** A project that moved landing 1 of such a map moved landing 2's flight place by landing 1's move
  too (written twice when both moved, the later write staying). Under Long War only group 0's flight plays, so it
  showed under plain Enemy Within only.
- **Fix.** Each output's test is read against the node's `ValueB`; its group is the first of 0 to 2 the test takes,
  and a place two outputs lead to is listed once ([kismet_links.py](../tools/upk/kismet_links.py) `intro_anchors`,
  `COMPARE`). The bake suite's `test_a_two_landing_maps_groups_are_each_read_once`: the five maps read groups 0 and 1,
  and a move of CAbductor_Cliffside's landing 1 moves group 0's place alone.

### F-347: The landing intro's flight is the Skyranger's Hover bone in its animations; nine matinees, eight flights
**Read** (6 December 2026, the Skyranger place plan's read 5; [intro_flights.py](../tools/upk/intro_flights.py),
[skyranger-intro-flights.json](evidence/skyranger-intro-flights.json), [skyranger-place-reads.md](skyranger-place-reads.md);
not played).
- Each `CIN_PlayDS_<n>` plays one `SeqAct_Interp`; the dropship and its Calibrator hold one key or a few relative to
  their bases, and the path is `Hover_bindjoint`'s translation in the played sequences (VariableKeyLerp; the root bone
  still), turned by the mesh's RotOrigin (yaw 180).
- In the rig's frame the landed ship's nose points to −y, its ramp to +y; the paths reach 339 (01) to 24,527 (04)
  units, the cameras 900 to 2,400 (5,972 for 05).
- `CIN_PlayDS_Highway1` is flight 04 with rain effects and a longer opening (one place, URB_Highway1); 06 is 02's path
  from a rear camera; 07 and 08 are the ends of the street and highway landings. Flight 05 ends with the ship about
  233 units over its landed height (the matinee ends mid-sequence).
- 117 Set Locations each lead to their own Activate Remote Event, `EventName` its first property at +28; the nine
  flight names are all in the name table (419 to 427), so a place's flight is a same-size write
  (`intro_copy.set_flights`).
- The flights need nothing of a map but what each map's own Kismet hides for the intro (F-337; "Needs Hiden" on
  CSmallScout_DirtRoad's flight 01, whose map hides five pine trees).
- The editor's copy of the eight flights' names, lines and paths: [dropship_flights.json](../tools/viewer/dropship_flights.json).

### F-346: The pawns stand at their spawn points when the landing intro's event fires
**Wrong** (6 December 2026, the Skyranger place plan's read 2; LWR v3's XGBattle and pawn classes, decompiled;
[skyranger-place-reads.md](skyranger-place-reads.md)). Played in EXP-130: at the event the pawns are already in the
cabin at the rig's place (F-350); the reading below of what the code calls stays as read.
- `PlayCinTacticalIntro` records each pawn's `Location`, then attaches it to the dropship's `Cabin` socket (`SetBase`,
  which keeps its world place) and calls `SetupForMatinee` without a base (physics interpolating, collision and foot
  IK off, no move); the event then fires with the pawns as `Soldier1` to `Soldier6`, `Mec1`, `Mec2` (slots counted
  apart: `CollapseSlots`; the Volunteer in `Soldier1`; the covert operative left out).
- Nothing before the rig's Set Location moves the dropship. So a Kismet read of the first filled slot's location
  before the Set Location gives the squad's landing (the plan's stage 2). Open: the plan's run F4 shows it.

### F-345: A loaded save streams no landing intro, on any map
**Verified** (6 December 2026: read in the exe and the scripts, the Skyranger place plan's read 3; seen in
[EXP-129](experiments/EXP-129-intro-end-and-load.md)'s looks 2 and 3).
- **Read.** Both load paths, `AddStreamingMapsFromURL(URL, false)` (`XComTacticalGame`, body `0x4C5740`) and
  `AddStreamingMaps(name, false)` (`XGLevel`), skip every stream whose name contains `CIN_DropshipIntros` or
  `CIN_FastropeIntros` (a substring test, so a variant's copy too), and a save records no streamed level. So
  `CIN_DS_OnLoadedSaveGame` (fired by `XGLevel`) finds no listener and the intros' Level Visibility on it never runs.
- **Seen.** On a built map whose intro had stayed loaded (look 2: its ship parked after the landing), the load line
  names the copy with `?LoadingSave` but no `AddStreamingMap` of it follows, and no actor of it is there after the
  load.
- **What comes of it.** A Skyranger kept on the map under Long War (which removes the grounded one) is the intro's
  ship, and goes at a load. Corrects the Skyranger plan's reading that the intro's level comes back after a load.

### F-344: A built map's landing intro never left at its end: the copy's end named the game's intro
**Verified** (6 December 2026, [EXP-129](experiments/EXP-129-intro-end-and-load.md): the atrium mall project built with
and without the fix, hidden runs on the LWR v3 lab copy).
- **Seen.** On the game's map the intro's level unloads at the end of the landing (`ActivateLevel CIN_DropshipIntros
  0 0 1` in the log) and its ship goes. On a built map it stayed loaded: its ship stood parked where the flight left
  it, as F-106 and F-287's runs saw, until a load (F-345).
- **Cause** (read in the exe, the Skyranger place plan's read 3). `XComMapManager::AddStreamingMap` (`0x78B170`)
  makes a `LevelStreamingKismet` per stream, its `PackageName` the record's `MapName` as a name (split). The intro's
  "Unload!" (`SeqAct_MultiLevelStreaming`) and load hide (`SeqAct_LevelVisibility`) save only a `LevelName`, resolved
  by `0x10842F0`, which takes the first `StreamingLevels` entry whose `PackageName` index and number equal it. The
  copy, streamed as `CIN_DropshipIntros_<variant>`, was reached by neither while they named `CIN_DropshipIntros`.
  The values: `SeqAct_MultiLevelStreaming_1` at +56 and `SeqAct_LevelVisibility_3` at +28 in CIN_DropshipIntros;
  `SeqAct_MultiLevelStreaming_0` at +56 and `SeqAct_LevelVisibility_3` at +28 in CIN_FastropeIntros.
- **Fix.** Every intro copy's level actions name the copy, split as the engine makes the streaming level's name
  ([intro_copy.py](../tools/bake/intro_copy.py) `name_levels`, `split_name`), the map pack's shared copy its own
  name; where the project keeps its Skyranger on the map (the plan's S10) the unload is left as it was, so the landed
  ship stays. Look 3 of EXP-129: the copy's level unloads at the end of the landing (`ActivateLevel
  CIN_DropshipIntros_Atrium_mall 0 0 1`) and the ship is gone, after a load too.

### F-343: An added EXALT kind's level removes the map's terror dressing and fog pods, and leaves their smoke
**Fixed** (6 December 2026). Seen in a play of a data recovery added to URB_FastFood (from Police Station's level),
LWR v3: the map's fog pods were gone and their green smoke still rose where they stood.
- **Cause.** Every EXALT level's script removes, as it loads, every actor of the world tagged `deleteme` or `FogPod`
  (F-328). The Build relies on that for the map's own landings, which it tags `deleteme` so the donor's landing plays.
  But the map's other actors so tagged go too. URB_FastFood tags 70 actors `deleteme` (30 decals, 20 emitters, 20
  KAssets: its terror dressing) and its 3 fog pods `FogPod`. The pods' smoke emitters are tagged `Emitter`, so they
  stay and smoke over nothing. URB_Bar has 50 and 5.
- **Fix.** Where an EXALT kind is added, the Build tags those actors `MapWorkshopKept` in the variant, the map's
  landings apart, so they stand as the map has them and as the editor shows them (the spec's `retag.keep`:
  [stream_edits.py](../tools/editor/stream_edits.py) `donors`, [native_spawns.py](../tools/bake/native_spawns.py)
  `kept`; a note, `mission-donor-kept`). A kept EXALT mission of the same variant then keeps them too, where its own
  map would remove them.
- **Checked** offline: Bar's 55 retagged and its landing left `deleteme` (the bake suite's
  `test_what_an_exalt_level_would_remove_is_kept`). Not yet seen in the game.
- **Copies** of such pieces kept their tag and still went: F-373.

### F-342: A battle started by Play in game loaded no content of its mission kind: no hold area border, no array mesh, no Meld canister
**Fixed** (6 December 2026). Seen in a play of a data recovery added to URB_FastFood, LWR v3: the hold areas had no
border, and none of the radar arrays showed.
- **Seen in the log.** `Failed to find object 'ParticleSystem FX_Zone_Marker.P_Zone_Marker'` once for each hold area,
  and `GetGameContent missed cache trying to find ExaltTriArray.Meshes.ExaltTriArray` (with the array's effects,
  materials and sound) for each array. The same lines are in EXP-128's three runs, the stock level's too. The lab
  runs' abduction plays logged `Failed to load 'XComMeldContainerActor MeldCanister_MOD.MeldCanister_ARC'` 250 times.
- **Cause.** The content is in packages that the map's loader adds only for the URL options the campaign's travel
  line carries (XComContent.ini's `[Content.MapContent]`: `$CAPTUREPOINTS` loads CapturePointResources, `$RADARARRAYS`
  RadarArrayResources, `$MELD` MeldResources). Read from those packages: `FX_Zone_Marker.P_Zone_Marker` is in
  CapturePointResources, `ExaltTriArray.Meshes.ExaltTriArray` and `FX_Radar_Array.*` in RadarArrayResources,
  `MeldCanister_MOD.MeldCanister_ARC` in MeldResources. The volume asks for its border with `DynamicLoadObject` and
  the array for its mesh from the content manager's cache, and neither loads a package. Play in game's `open` line
  went without the options (missions.py `LINES['options']`, untried since EXP-53), on the belief that the content
  loads when first needed. The shell's own starts in the lab runs carry them: 28 with `?Meld=1`, 4 with
  `?CapturePoints=1?RadarArrays=1` (EXP-55's data recovery), 2 with `?RadarArrays=1` (EXP-124's covert extraction).
- **Fix.** Play in game's `open` line carries the kind's options always: `?Meld=1` for abductions and UFOs,
  `?CapturePoints=1?RadarArrays=1` for a data recovery, `?RadarArrays=1` for a covert extraction
  ([missions.py](../tools/viewer/missions.py)). EXP-53 runs 2, 3 and 5 played with them: the packages loaded and the
  battles started.
- **Not affected** (inferred): a campaign's battle, whose travel line the game builds with them, as the shell's starts
  above have them.

### F-341: Police Station's data recovery starts its second reinforcement stage only if EXALT takes hold area 1 before the first stage's turn-4 wave
**Accepted** (5 December 2026). Seen in [EXP-128](experiments/EXP-128-exalt-stages.md)'s added data recovery and in a
run of Police Station's own, both on the LWR v3 lab copy at difficulty 1 (Classic). The cause was read from the level
by a Codex review of the branch and checked against the package.
- **Seen.**
  - The first wave set came as the level gives it, on turns 2, 4 and 6: 3, 4 and 3 units on the stock level, two a
    wave on EXP-128's two points.
  - Long War's hacker took hold area 1 ("Hack Complete", "Encoder Lost", "Protect the backup capture area") in
    EXALT's turn 7 on the stock level and turn 8 in EXP-128.
  - No wave of the second set came in the turns after, though `killaliens 1` left a single EXALT unit and room under
    the cap. The second set is started by TransmitterCaptured and runs until DataRelayCaptured: at once and two turns
    later.
  - The stock log has ten SpawnWave traces, all of the first set. Long War's own line read `LWRMISSION ... waves=3/5
    owed=0 ... kismetAllWaves=1` from turn 5 to the end.
  - On the stock level the last EXALT unit then took hold area 2 in EXALT's turn 11, and the mission was lost ("Get to
    the EVAC zone").
- **Cause: the level's own script.** In `URB_PoliceStation_CNH`:
  - The first set's turn-4 wave has one group whose `m_strOnGroupSpawned` is `AllWavesSpawned`. The game sends a
    group's spawned event through each unit it spawns (XComWaveSystem.SpawnGroup, XGAISpawnMethod), so it fires when
    that wave lands.
  - The level's `AllWavesSpawned` listener sets a flag, which Long War's line shows as `kismetAllWaves`.
  - When EXALT takes hold area 1, `SeqCond_CompareBool_4` fires the `TransmitterCaptured` action only on its False
    output, and the wave system starts the second set on that action.
  - So the second set comes only if hold area 1 falls before the turn-4 wave lands. With 3 turns to take it, that
    means a hacker in it from the first turns.
  - The same script plays in plain Enemy Within. The copy keeps it byte for byte: the gate, the setter, the listener
    and the action.
  - The second set's last wave sends `AllWavesSpawned` from its third group: a group the Build leaves with no point
    (fewer points than groups) sends nothing. The Build therefore gives a stage's points first to the groups that
    send an event when they spawn.
- **For the editor.** The EXALT list's tip on a data recovery's later stage says it comes only after an early
  capture. The Build still asks a point of it.

### F-340: How a wave's drop-in points are used, and Long War's own clock for a covert extraction's sets
**Read** (5 December 2026: `XComWaveSystem`, `XGAISpawnMethod`, `_DropIn` and `_WalkIn`, decompiled from Long War v3
beta 22's `XComGame.upk` and compared with the stock game's and LWR 2.x's; each level's wave groups read from the LWR v3
lab copy; the timing matches [EXP-126](experiments/EXP-126-covert-extraction-combined.md)).
- **Which points.** A group spawns as many units as its count or its destinations allow, whichever is fewer. Each unit
  takes one of the group's destinations at random, none twice, with the origin of the same index (the last origin
  where there are fewer). Long War leaves the points alone (F-85): its `SpawnedReinforcementUnit` hook only counts the
  unit as revealed and announces a leader. Units were seen at moved points in EXP-72 run 5 and EXP-126 (set 1).
- **Drop-in** (the default method): the unit starts `DropHeight` up (768 by default, 192 for some of Police Station's
  data recovery groups) and a tile (96 units) behind where its origin faces (the destination itself where the group
  has no origins), then drops onto the destination facing that way. The turn changes only where the drop starts and
  which way the unit lands facing; nothing in the game's rules reads a unit's facing.
- **Walk-in:** the unit appears at its origin and walks to its destination (to the nearest valid place where that is
  blocked). Facing is not read.
- **In the levels read:** Liquor Store's covert extraction drops its by-turns set in and walks its four array sets in
  from origins; Research Outpost's covert extraction and Police Station's data recovery drop every group in.
- **Long War's clock on a covert extraction** (mission type 5; not in the stock game, the same in LWR 2.x and v3). Set
  `i` (0 the by-turns set, 1 to 4 the arrays') is switched on at turn `20 - 3i - difficulty`, whatever starts it. Its
  waves come only on that turn and every third turn after it, up to turn 24, and only while fewer than 10 plus a roll
  of 0 to 6 enemies are active. They are never marked done, so they come again each time. An array's proximity event
  changes nothing of when its set comes. EXP-126, on difficulty 1 (which LWR v3 calls Classic: its difficulties are Easy,
  Classic, Brutal, Impossible and Pain, 0 to 4), saw sets 4, 3 and 1 at the ends of turns
  6, 9 and 15. EXP-128's log says when: "Set Activated: 4", "CurrTurn: 6", "Difficulty: 1" in EXALT's turn 6, and set
  3 in its turn 9, so a set comes in EXALT's turn `19 - 3i - difficulty`, after XCOM's turn of that number: a turn
  before the formula above reads. A data recovery's sets keep the level's own events and turns.
- **For the editor.** The panel turns every drop-in point. The turn does something only for the points of a drop-in
  group. The array sets' words ("Array N's reinforcements") fit plain Enemy Within; under Long War a covert
  extraction's sets come by the clock above.

### F-339: A data recovery's two hold areas put in the other order lose the mission when EXALT takes the first
**Accepted** (5 December 2026, [EXP-125](experiments/EXP-125-data-recovery-combined.md): Police Station's data recovery
with its hold areas' `m_iCaptureSequenceIndex` swapped, a hidden run on the LWR v3 lab copy).
- **Seen.** The game opens the area whose index is 0 first (the data relay, outside), and the objectives name the
  areas by that order ("Encoder" first, "Transmitter" second). When EXALT took it, both "Protect" objectives were
  failed and the objective became "Get to the EVAC zone": the mission's lost path. Wave set 1, which
  `TransmitterCaptured` starts and `DataRelayCaptured` stops, never came.
- **Cause** (from what was seen; the script not read for it): the level's script ties its events to each area (its
  `enteredEvent` and the capture each area fires: `TransmitterViolated`, `DataRelayCaptured` and the like), not to
  the order, so the area opened first fired the data relay's capture, which the script takes as the second area lost.
- **For the editor.** The EXALT view no longer offers the order; the panel says it in words. A project that sets it
  (one saved before) is warned (`mission-hold-order`, stream_edits.py) and built as it says. Putting the areas in the
  other order would also take swapping their event names, and whatever else the script names them by: not tried.
  Moving the two areas gives any layout.

### F-338: A covert extraction plays to the win on both Long Wars; an array is hacked by a click, its reinforcements come on the script's turns
**Verified** (5 December 2026, [EXP-123](experiments/EXP-123-covert-extraction-played.md): URB_LiquorStore's covert
extraction played to the end in hidden runs on the LWR 2.x and the LWR v3 beta 22 lab copies).
- **The landing.** "XComLZMutator: Disabled for MissionType eMission_CovertOpsExtraction" on both (F-336, A-R7): the
  squad lands at the map's one landing, the evac is the map's dropship volume, the operative starts on his roof.
- **The arrays.** Long War switches three of the four on (F-331); the hack is no ability on the bar: the operative
  clicks the array (`ClickInterativeLevelActor`, then `PerformInteract`), which uses his turn ("Hack in progress"),
  and the result comes at the next XCOM turn: "Data Acquired", or "No Data Found" on one of the three. Two acquired
  open "Escort the operative to the EVAC zone".
- **The reinforcements.** An array's `Array<N>Proximity` starts set `SpawnArray<N>Reinforcements` (F-329), but its
  waves come on the script's turns (seen from turn 9 on) and only while a roll on the aliens left allows (14 active
  held set 2 back at turn 12); with the aliens killed, the end of turn 15 brought all four sets, each at its own
  points, 5 to 7 tiles from its array. An array switched off has its set come all the same.
- **The end.** The operative into the evac volume is off the battlefield; the five soldiers in, End Turn asks to
  extract, and the battle ends Mission Completed (16 turns, rated Excellent) on both copies.
- **For the editor.** Covert extraction is set "works" (missions.py KINDS). The game-test skill holds the click and the
  late waves.

### F-337: A map of several landings shows only the played group's Skyranger and removes the other evac volumes
**Read** (5 December 2026, the Skyranger place plan's Part A read 1 and the EXALT missions plan's A-R2;
[audit_missions.py](../tools/upk/audit_missions.py) `--intro` over the 105 maps with a landing that the LWR v3 lab
copy's records play, [exalt-missions-census-intro.json](evidence/exalt-missions-census-intro.json); not played).
- **One landing** (72 maps): the map's own Kismet hides its landing and grounded Skyranger on `CIN_HideForIntro` (by
  the prefab instances, or the frame, mesh and emitter) and shows them on `CIN_IntroFinished`; 90 maps hide a
  Skyranger so, some a lamp post or trees with it.
- **Several landings** (33 maps, every one): every landing and Skyranger is hidden for the intro; the intro's
  `CIN_IntroFinished`, `CIN_IntroFinished1` or `CIN_IntroFinished2` (its group 0, 1, 2) shows only that group's landing
  and Skyranger, destroys the other groups' evac volumes and turns their Skyranger sounds off. The other Skyrangers
  stay hidden through the battle. This answers F-98's open question (CsmallScout_Farm's three Skyrangers are reached
  through the prefab instances in its `Group0` to `Group2` lists).
- **Hiding a prefab instance.** The game's `PrefabInstance` declares a native `SetHidden` of its own (Engine,
  decompiled; the 2011 UDK's has none), which `SeqAct_ToggleHidden` reaches through `Actor.OnToggleHidden`; so hiding a
  landing's or Skyranger's prefab instance is how the maps hide its pieces. What the native does is not read.
- **For the plans.** On a built map the played landing's evac volume is the only one left after the intro, whichever
  group plays; a project's zones that keep several of the map's landings keep this script (the Skyranger plan's S7,
  D1; the EXALT plan's B3).

### F-336: Long War v3's side of the two EXALT kinds: no landing mutator, the operative's start, pods, its AI
**Read** (5 December 2026, the EXALT missions plan's A-R7; Long War Rebalance v3 beta 22's `XComLZMutator.u`,
`XComGame.upk` and `LWRebalance.u`, decompiled from copies of the lab3 copy's packages; not played).
- **Landing.** `XComLZMutator.PostLevelLoaded` adds the map packs' landing lines, then stops for mission type 5 or 6
  (and council types 3 and 4) with "Disabled for MissionType", as 2.x does: no Long War line, a map pack's included,
  plays on these kinds; `HideDropShip` and the Hold the Line landing do not run.
- **The operative's start** (`XComSpawnMutator.InitOpStartLoc`): the points of unit type 10; only when there is exactly
  one does Long War keep pods 2,048 units from it (`OP_PROXIMITY` 32 in steps of 64). Two or more switch the check off.
- **Pods and hold areas** (`IsInsideCaptureVolume`, type 6, `AVOID_CAPTURE_ZONES = true`): a pod place inside a capture
  volume by `EncompassesPoint` is refused; v3 also refuses a place with no walking route to XCOM's landing
  (`CanWalkToXCOM`).
- **Arrays:** three switched on (F-331); `XGBattle_SPCovertOpsExtraction` is the 2.x class byte for byte.
- **Its EXALT AI** (`LWR_AlienMoves`): EXALT's units are held within 12 tiles across the floor of the active hold
  area's `Location` (data recovery) or of every switched-on array (covert extraction) (`LeashAnchors`, `LeashCheck`);
  "the hacker" heads into the active hold area, tested by `EncompassesPoint` at its feet and 96 units up
  (`InHackZone`). So where the objectives stand shapes how EXALT moves.
- **Display names.** Nothing matches "(Covert Extraction)" or "(Capture and Hold)" but a settings text;
  `IsExaltMission` is mission types 5, 6, 13 or a scavenger operation.

### F-335: A data recovery's hold areas have a camera and reveal point each, which a moved hold area leaves behind
**Fixed** (5 December 2026, branch `exalt-missions`, export 54: the hold area's group takes the `PointInSpace` its
script holds by `pisTransmitter` or `pisDataRelay` nearest its captured actor, role `camera`, so a move of the group
takes it along and the compiler's group check warns when it is left. Not played.) Found (5 December 2026, the EXALT
missions plan's A-R4; read from the ten data recovery levels' Kismet and the export's grouping; not played).
- **What the script holds.** `pisTransmitter` and `pisDataRelay`, `PointInSpace`s 58 to 83 units from the first and
  second hold area's captured actor in all ten levels, are what its camera looks at ("Show the transmitter", "Show the
  data relay") and the actors of its `SeqAct_AddVisibilityMapViewer` ("Reveal transmitter", "Reveal data relay"): the
  fog is lifted round them.
- **What a move does.** `mission_metadata.mission_objects` groups a capture volume with its captured actor, the capture
  actors in it and the nearest rebuild volume, not the point. A moved hold area (EXP-55's capture point 1) keeps the
  camera and the reveal at the old place; the game's own arrow follows the captured actor (`UpdateIndicatorArrow`).
- **Fix to make.** The capture group takes its point (the variable whose `PointInSpace` stands nearest its captured
  actor), as the bomb's group takes its helper (F-124).

### F-334: A hold area counts the units touching it and draws its border from its brush's bounds
**Read** (5 December 2026, the EXALT missions plan's A-R8; `XComCapturePointVolume`, the same in the stock game, LWR
2.x and v3; not played).
- **Counting.** `UpdateCaptureState` counts the living units whose pawns touch the volume (`TouchingActors` of
  `XComUnitPawn`), aliens and XCOM apart, battle scanners left out; `Touch` and `UnTouch` call it again. The hack
  advances at the alien turn's start while aliens and no XCOM are in it.
- **The border.** `InitVisualizationComponent` sizes the zone effect by `BrushComponent.Bounds`, an axis-aligned box,
  less 16 units on each side. The arrow points at the captured actor, 192 units up. The effect is a component of the
  actor, so a stretch on the actor's DrawScale3D stretches it again (F-365).
- **Long War** tests the volume by `EncompassesPoint` (its pod check and its AI, F-336).
- **Stretched volumes.** Each of these goes through the brush as the actor holds it, and the game reads and touches a
  volume stretched by `DrawScale3D` at its stretched size (F-125, F-170). Nothing counts tile by tile; which tiles'
  units count depends on where a face falls within the tiles (the pawn's reach, 14 across and 128 up from its floor,
  read since: F-362). The game's own hold areas
  are plain boxes with no saved turn or scale, 3 to 14 tiles a side, some by halves.
- **For the plan** (D7, Part C): a hold area's faces can follow the Snap setting, and a stretched scale is enough.
- **Seen** ([EXP-55](experiments/EXP-55-moved-capture-point.md), LWR 2.x, a hold area moved): EXALT takes a hold area
  by standing in it with no XCOM unit there; a soldier in it blocks the hack ("Hack Blocked"), and the hack advanced
  one turn at each alien turn with a Sectoid alone inside (3 turns, then "Encoder Lost" and the second area active).
  The objectives call Police Station's first hold area "Encoder" and its second "Transmitter", where its script's
  events and camera points call the first the transmitter and the second the data relay. A unit put in or out by
  TeleportToCursor does not change the count; one that walks does.
- **Seen stretched** ([EXP-125](experiments/EXP-125-data-recovery-combined.md), LWR v3): a hold area stretched from 7
  by 6 tiles to 9 by 4 counts by its new box. Units walked by `goto`: a Sectoid on a tile of the stretched box only
  put it in danger and a soldier walked onto one held it ("Hack Blocked"); a unit on a tile of the old box only
  counted for nothing.

### F-333: The ten levels of each EXALT kind share one script; what differs is listed
**Read** (5 December 2026, the EXALT missions plan's A-R5; [audit_missions.py](../tools/upk/audit_missions.py)
`--exalt`, each level's ops and links against the level nearest all the others,
[exalt-missions-census.json](evidence/exalt-missions-census.json) `graphs`).
- **Covert extraction:** five levels the same graph. The three with a landing of their own add a hide and show of it
  round the intro and a camera turn; Portent removes `EXT_deleteme` and turns the camera; Liquor Store adds a
  `pisCovertOperative` variable that nothing uses and lacks the declaration of `bFirstWave`, so its "first wave" line
  never plays.
- **Data recovery:** four levels the same. The six with a landing add the same hide, show and turn; Police Station one
  more fog reveal; Truck Stop a remote event telling the fast-rope intro it is the data recovery; Gas Station a
  `CNH_HideDropship` event, the removal of tag `XComAlienPod_Abduction`, an added battle-start listener and its own
  evac objective text, where the other nine use the covert extraction's.
- **Names.** No level names a map but Truck Stop's event. The risk "the script may hold more than was read" is closed.

### F-332: The evac of a covert extraction: three helpers, every trigger volume of the level, and any dropship volume
**Read** (5 December 2026, the EXALT missions plan's A-R4; the twenty levels' Kismet and actors).
- **By reference.** Each level declares in its own Kismet `pisEvac` (a `PointInSpace` 80 to 320 units over the floor
  marker: the camera's and the arrow's target), `pisEvacWaypoint` (the marker, `ARC_largeWaypoint_Floor`) and
  `pisEvacWaypointIcon` (a hidden emitter over it), shown at the evac objective; a covert extraction's two touch
  events hold their trigger volumes ("Reinforcements volume", "Reminder volume"). Every named variable resolves in its
  own level.
- **Where they stand.** The marker stands within 0.5 to 48 units of the evac volume of the landing that plays (the
  map's on ten levels, the level's own on ten, F-328).
- **Trigger volumes.** 29 over the ten covert levels, none in data recovery: a reminder, a reinforcements volume and
  in nine levels a third of the evac volume's size on it, named by nothing. 28 hold the marker; Portent's
  reinforcements volume, 1,795 units off, does not, so the plan's "whose box holds the marker" misses it: every
  trigger volume of a covert level is the evac's.
- **The dropship volume is a class.** `XComUnitPawn.Touch` takes the covert operative out of the battle at any
  `XComBuildingVolume` with `IsDropShip` and fires `SeqEvent_OnUnitTouchedDropshipVolume`, which the script hears.
  So any landing's evac volume left in the map is an evac.

### F-331: Covert extraction switches on two arrays in the stock game and three under Long War; its script counts two
**Read** (5 December 2026, the EXALT missions plan's A-R3; `XGBattle_SPCovertOpsExtraction.InitRadarArrays` decompiled
from the stock `XComGame.upk` (Long War's own backup in the install), the LWR 2.x lab copy's and the lab3 copy's).
- **The stock game:** with at least two arrays placed, two at random are switched on as objectives.
- **LWR 2.x and v3:** a third pick in the same place: three of four. With exactly two placed the third pick reads an
  empty list (two on, an "Accessed None" in the log); with fewer than two none is on and the mission cannot be won.
- **Data recovery:** every array switched on with no objective look, in all three.
- **The script** asks `SeqAct_GetRadarArrayActors` for two and counts two hacks, so under Long War the player picks two
  of three.

### F-330: A clear of the triggers stops every covert extraction array's reinforcements
**Verified** (5 December 2026, branch `exalt-missions`: the talk rule counts a fired remote event that a wave set of any
loaded level starts or stops by as doing more than speak; on Liquor Store's level the clear now switches off 3 events
instead of 7, the four `Array<N>Proximity` listeners staying; the census in `research/evidence` was read before the
fix. Played in [EXP-126](experiments/EXP-126-covert-extraction-combined.md), LWR v3, the triggers cleared: the arrays'
proximity fired sets 4, 3 and 1, which came on turns 6, 9 and 15, set 1 at its moved points.) Found (5 December 2026, the EXALT missions plan's A-R6; read from the ten covert levels with the talk rule
([kismet_talk.py](../tools/viewer/kismet_talk.py)) as the Build runs it, and `XComWaveSystem`; not played).
- **What the clear does.** On each covert extraction level it switches off seven events, among them the four
  `Array<N>Proximity` listeners, whose chains fire the Activate Remote Event `SpawnArray<N>Reinforcements` and say
  the operative's "near the relay" line.
- **Why that matters.** A wave set starts when the Activate Remote Event action named by its `EventName` has run
  (`ActivateCount` over 0, `XComWaveSystem.UpdateSetEventLinks`). With the listeners off those actions never run, so
  the four array sets never come: a cleared covert extraction (a kept one today, with the Triggers part of Clear map)
  has no array reinforcements. The time-based set (`StartWaveSpawner`) stays.
- **Cause.** The talk rule follows a fired remote event to its listeners, and no listener hears those names; the
  wave system watches the action itself.
- **Fix to make.** The rule to count an Activate Remote Event whose name is a wave set's `EventName` or
  `DisableEvent`, in any level loaded with the map, as doing more than speak. Data recovery's sets are untouched.

### F-329: How far a covert extraction's arrays stand from their reinforcements
**Read** (5 December 2026, the EXALT missions plan's A-R6 for D5; [exalt-missions-census.json](evidence/exalt-missions-census.json)).
- **Which set.** Each covert array's `Array<N>Proximity` (fired when the operative first stands where it could hack
  it) leads to `SpawnArray<N>Reinforcements`, its set: all 40 arrays of the ten levels map so.
- **How far,** across the floor from each array to the nearest destination of its set: 0.92 to 21.18 tiles; 34 of 40
  within 8.6, 38 within 14; Portent's array 1 at 19.78 and Highway Construction's array 4 at 21.18. The farthest
  destination of a set is 5.9 to 23.4 tiles off.
- **For D5:** 20 tiles flags one of the game's arrays, 22 none.

### F-328: An EXALT level's script removes everything tagged `deleteme` as it loads, which decides the landing
**Read** (5 December 2026, the EXALT missions plan's A-R1; the twenty levels and their maps read with
[audit_missions.py](../tools/upk/audit_missions.py) `--exalt`; seen in EXP-72's Police Station plays).
- **The removal.** Each of the 20 levels' script, on `LevelLoaded`, runs `SeqAct_RemoveActor` with a tag and no
  target: every actor of the world tagged `deleteme` (Portent's level: `EXT_deleteme`) and then `FogPod` is hidden and
  destroyed. On the 18 maps that covers the terror dressing (dead civilians, decals, blood, terror and abduction pods)
  and, on 10 maps, the whole landing and its grounded Skyranger.
- **The level's own landing.** The ten levels that bring one (six data recovery, four covert extraction) are those
  ten maps'; their landings' soldier points carry the archetype's tag `XComSpawnPoint`, have no grounded Skyranger and
  are flown to by `CIN_FastropeIntros`, whose place for those maps stands at the level's landing. With the map's
  landing gone there is one group, at any play count. The native pick would otherwise take both (F-96: it walks every
  loaded level's prefab instances), tags sorting as text with their case.
- **Seen.** Police Station's data recovery (EXP-72, three plays): the squad on the level's six points
  `XComSpawnPoint_19` to `_24`, not the map's.
- **`ForcedSpawnGroupIndex`** (`XComTacticalGame.InitGame`): from `?SpawnGroup=<tag>`, the number after "Group" in
  it, else -1; `GetSpawnGroup` uses it before the play count.
- **What follows.** On those ten maps a project's zone holding the map's own landing moves a landing the mission
  removes. Every EXALT donor removes whatever another map tags `deleteme`: on the 14 maps whose one landing is tagged
  so (F-99; DLC1_1_LowFriends, URB_CommercialAlley, URB_PierA and URB_ResearchOutpost besides the EXALT maps), a donor
  with no landing of its own leaves the squad none. Inferred, not read in the native: that the pick skips destroyed
  actors (F-96, medium).
- **Seen with a donor** ([EXP-127](experiments/EXP-127-exalt-kinds-added.md), LWR v3): a generated map whose own
  landing the Build tagged `deleteme`, with Police Station's data recovery and Research Outpost's covert extraction
  added. Each level held only its donor's soldier points and the squad landed there. The map's drop-ship intro still
  plays for the added kinds, and its own Skyranger stays where its flight ends (F-287), at the map's landing.

### F-247: What makes a battle on EXALT HQ an EXALT battle
**Read** (28 November 2026; the decompiled game scripts and Long War Rebalance's `RebalanceMutator` of beta 17 and
beta 19; not played). The voice lines were F-245's.
- **By the battle's mission type.** Long War knows an EXALT battle by `m_kDesc.m_iMissionType` 5, 6 or 13 (covert
  extraction, data recovery, EXALT raid: `RebalanceMutator.IsExaltMission`), never by its map; in a play that number is
  the installed record's `MissionType`. Up to beta 17 it saves every such battle as it starts and loads the save
  (`ReloadExaltMission`, F-109); beta 18 took that out (beta 19's mutator has no such name). An added abduction's
  record is type 2, so neither a play nor a campaign reloads it. The editor's "Enable saving: always on" for EXALT
  kinds is left as it is: harmless where the reload is gone.
- **By the record's display name.** In a campaign the game keeps EXALT HQ's buildings revealed when the battle's map
  name is the record's whole display name, `EWI_ExaltHQAssault (Exalt Headquarters Assault)` (`XComBuildingVolume`); a
  variant's record never matches it (a play leaves the name empty). Long War's `SetAlienLeaderLevel` gives EXALT's
  leaders the raid's levels when the display name holds the words "Exalt Headquarters Assault": a variant's added kind
  kept them ("<variant> (Exalt Headquarters Assault, Abduction)"). Fixed: an added kind made from a record of another
  mission takes none of its words ("<variant> (Abduction)"), which changes the display names of added kinds on the
  eight maps with no abduction record only; a kept raid record keeps them, as it should.
- **Not EXALT's.** The fast-rope intro, `CIN_FastropeIntros`, is the map's landing, shared with 14 other maps, and is
  kept. `CIN_Exalt` (a GlamCamMaps entry) is the EXALT units' pod-reveal and death cameras, tied to the units.
  Nothing else found keys on the map in a way a variant keeps.
- **The save that never ends (a report): not explained.** By the reading above the start-up reload does not run on an
  abduction. One other road saves on any map: when the alien turn hangs, the game asks Long War (`AIIsHanging`),
  whose `ResolveHang` resets the AI by a save and a load, which never finishes in a battle with saving off (F-89).
  Which one the report met needs its `Launch.log` ("LWR SAVE: Exalt first-load" or "AI reset") or its project file.
  Nothing is changed for it; no saving by map.

### F-246: A clear of the triggers reached only the map's own level; the missions' levels hold most voice lines
**Verified** (28 November 2026; read offline from the install, LWR 3.00.00 beta 19, with
[kismet_talk.py](../tools/viewer/kismet_talk.py); every copy written and read back; played in
[EXP-102](experiments/EXP-102-clear-talk-and-exalt-abduction.md): a council assault and a bomb kept, their copies load,
the bomb still found, saves load).
- **What the missions' levels hold.** No abduction, terror or UFO record streams a mission's level; a council, EXALT,
  DLC or story mission's record does (47 levels). 46 of them hold narration: 627 narration actions. A clear of the
  triggers worked on the map's own level alone, so a cleared map keeping its council assault or its bomb kept every
  line of the mission's level: the opening line, the victory line, the turn's chatter, the proximity lines.
- **What the rule takes** (F-245's rule, over the map and every level loaded with it). Of the 47 levels: 274 events
  switched off, which silence 217 lines; 9 sight points out (32 stay: what they start does more than speak, as the
  sight point that finds the bomb, `FoundBomb`); 65 touch triggers out (the bomb maps' tutorial lines by the power
  nodes, a covert extraction's proximity line). 385 lines stay: they sit in chains that also run the mission, and on
  some the script waits for the line to end, so silencing them would stop the script there. Two levels hold nothing
  but talk (F-245). Every copy reads back with each event the rule leaves byte for byte as it was.
- **Fix.** With the triggers cleared, the compiler lists every mission's level the variant streams (its kept records',
  an added kind's template's that stays, the added bomb's donor) in which the clear takes something (`streamClears`,
  from export 51's counts); the Build copies each (`stream_copy.py --clear-talk`: the events off by
  `native_copy.switch_off`, the sight points and touch triggers out of the level's list) and the records stream the
  copy. The compiler notes what goes and what stays in each. The window's Triggers and scripts row counts the map's own
  voice lines (`triggerCounts.talk`) and its tooltip says the missions' levels are cleared too.
- **Seen in the game** (EXP-102): a cleared URB_IndustrialOffice keeping its council assault and a cleared
  Slaughterhouse keeping its bomb load their copies, the bomb's objective advances when the bomb is seen, no taken line
  plays, and a quicksave loads.

### F-245: An added kind on EXALT HQ streamed the raid's level of voice lines; what of a script only speaks
**Verified** (28 November 2026; read offline from the install, LWR 3.00.00 beta 19: every base map's records, their 238
packages, with [kismet_talk.py](../tools/viewer/kismet_talk.py); played in
[EXP-102](experiments/EXP-102-clear-talk-and-exalt-abduction.md): the abduction loads no raid level and plays no raid line).
- **Why the abduction spoke.** EXALT HQ has one live record, the EXALT raid's. A cleared map's missions default to an
  added Abduction, and an added kind's record is the base map's template record (its abduction, else its first that is
  no council mission) with its mission, council and ship types set. So the variant's abduction streamed the raid's
  `EWI_ExaltHQAssault_Stream`. That level lists its WorldInfo, one trigger volume no event names, three points the
  camera looks at and four sight points, and its script is the raid's talk alone: nine narrations, started by six
  events (the battle's start, `XGBattle_Running_BeginBlockFinished`; the player's turn's end, counted to turns 1, 4, 6
  and 8; the victory; the sight points' `LoungeSpottedLeft`, `HologlobeSpotted`, `TechSpotted`) and flags the map's
  breakable pieces set (`Left1Destro` and the others) so a line is not said of a broken piece. The Build's clear works
  on the map's own level and took nothing from a streamed one. The fast-rope intro is the map's landing, shared with
  14 other maps; `CIN_Exalt` is the EXALT units' pod-reveal and death cameras: neither is the raid's.
- **The talk rule** (one for a map's own level and a streamed one). An event is followed through everything it can
  set going: its outputs, flow (a delay, a compare, a switch, a gate's way in), a sub-sequence's entries and from its
  finish the sub-sequence's outputs, the remote events it fires (to their listeners in its level), and every op that
  reads a variable it writes, with that op's outputs. It is clean when all of that is narration, the camera's look and
  its end, the record of having spoken (`SeqAct_SaveLoadData`) or flow, and every remote event it fires that a level
  loaded with it hears is heard only by clean listeners (worked out over the map and every level its records stream,
  with the bomb's donor stream, from the events that fire nothing across). A clean event that reaches talk is
  talk-only. A gate's other ways in, a delay stopped and a variable a sub-sequence shares count as doing more. A level
  holds nothing but talk when it lists only its WorldInfo, brushes, points, notes, sight points and trigger volumes
  (no water volume), every event of its script is clean and every sight point starts only talk.
- **What it finds over the install.** Of the 47 levels the missions' records stream, two hold nothing but talk:
  EXALT HQ's and the Temple Ship's (`TempleShip_Stream`, empty). Every other one holds spawn points, pods, capture
  points, the mission's handler or its pieces. The rule reads the level, not the map's name.
- **Fix.** An added kind's record leaves out a level of its template that holds nothing but talk (the Build's
  `talk_left_out`, `config_lines`' `leave_out`, mapsini's `drop_streams`, the slots closed up). A kept raid record
  still streams it. The manifest's `config.leftOutStreams` and the package's README name what was left out. Added kinds
  on the other seven maps without an abduction record keep their template's level (it holds the landing or the spawn
  points). Seen in the game (EXP-102): the abduction loads no `EWI_ExaltHQAssault_Stream`, the intro ends and no raid
  line is said; built by the code before, the raid's opening line plays after the intro.

### F-234: An edited map building with no floor entry of the shape a piece needs stops the Build
**Fixed** (found 27 November 2026 from two build reports of editor 0.7.2 on Act1_IntroLevel; both projects rebuilt on
main offline with `build.py --quick`, and the map step run again with `buildings.rule_entry` logged; every installed
map's buildings surveyed offline. Fixed 28 November: the entries written from their fields; no game run, since the
bytes are the maps' own).
- **Seen.** Both builds stop in `native_copy.py` (making the edit in the map) at `buildings.edit`, line 583, with
  `ValueError: no floor entry of the right shape to list <n> with` from `rule_entry`. Main gives the same.
- **What the projects do.** Both move the map's two buildings with floors seven tiles along y (+672):
  `XComBuildingVolume_0`, the large one, and `XComBuildingVolume_1`, a small two-floor box (320 by 208, 256 high).
  Both place a copy of URB_HighwayBridge's `KAsset_144` (a KAsset whose mesh is a civilian body,
  `CHH_FoggedMaleCivs.Rigidbodies.CivFlatA`) at (-2119, 517, 19), inside the small building's new floor 0. The rule
  lists it on floor 0 with no CutdownFloor (it collides, and touches only that floor's box), and it has no saved entry
  to carry, so `rule_entry` is asked for an entry without a CutdownFloor.
- **Why there is none.** `rule_entry` takes the template building's two entry shapes (`building_template`), else the
  first entry of the right shape among the edited building's own floors. On Act1_IntroLevel `building_template` finds
  none: `XComBuildingVolume_0` saves `ExternalMeshGroups` (passed over), `XComBuildingVolume_1` lists nothing on
  either floor, and `XComBuildingVolume_3` has an archetype and no floors. The small building has no entries of its
  own, so nothing is left. In a build without the body, the large building's 31 pieces listed by the rule took their
  shape from its own entries (the map saves 39 with a CutdownFloor and 138 without).
- **Moving the pieces out.** The small building is the map's bus stop (its back, sides and roof, and a Chryssalid
  victim), moved with its building; it lists nothing in the map as shipped. With the body and its webbing effect (a
  locked prefab group) moved 144 units out of the shelter's open front, the first project builds (the editor's
  Build, no bake), the small building edited with no piece listed. The second project then stops on a copy of
  URB_OfficePaper_EWI's `XComDestructibleActor_143` (a trash heap, `Trashcan_D.Meshes.Trashcan_DTrash`) behind the
  back wall, whose box reaches 5 units into floor 0 (y 683 against the box's 688). Moved 16 units away it builds too.
- **Over the install.** Of the 95 maps that have buildings, 40 have no template building (their buildings save mesh
  groups, have archetypes or are not plain volumes, or lack one of the two shapes). On 22 of them at least one
  building lacks a shape. On 14, the buildings that lack one list only entries without a CutdownFloor, so a cut-down
  (`bCutoutMask`) piece over two of their floors stops the Build. On 8 (Act1_IntroLevel, AlienBase01,
  DLC1_2_CnfndLight, LSmallScout_RiverValley, TempleShip, URB_HighwayConstruction_EWI, URB_HighwayFallen,
  URB_TrainStation) a building lists nothing, so any listed piece in it does. No building on TempleShip saves an entry with a CutdownFloor, so copying from another building of
  the same map would not cover every case.
- **The same fallback elsewhere.** `native_copy.list_made_walls` lists walls made from numbers in the map's
  unedited buildings through the same `rule_entry`, with the same template; read from the code, not run.
- **What a fix needs.** The entry's shape does not depend on the building's mesh groups, which matter only when
  `make` clones the whole building volume. A fix can take the shape from any building of the map, and where none has
  it, from a template the shell stage stages (as `shell.py --building` does for buildings made from nothing) or
  from an entry written from nothing.
- **The entry's two shapes.** Over the install's maps that save a listed building volume (108 maps, 36,655 entries)
  an entry is one of two shapes: 36 bytes, a tagged `ResidentActor` object property and the closing None (32,313);
  or 69 bytes, the same with a tagged `CutdownFloor` byte property (enum None) before the None (4,342). None saves a
  MinZ, a CutdownFloor of 0, or no actor. An entry written from those fields with the map's own name indices equals
  every one of them byte for byte.
- **Fix.** `native_copy.floor_entry(g, actor, cut)` writes the entry from its fields (the name `CutdownFloor` added
  to a map that saves no cut-down entry, as on TempleShip); `buildings.edit` and `native_copy.list_made_walls` list a
  piece with it, and `rule_entry` and its `ValueError` are gone, so no piece is left that can't be listed.
  `buildings.edit` looks for its template building only when a new floor needs one. The buildings made from nothing
  (`buildings.floor_bytes`) still clone the template's entries. Checked offline: Act1_IntroLevel's bus stop edited
  with a copy in floor 0 builds and reads back listed, and a made wall in it unedited is listed; the writer equals
  every entry of URB_Bar's buildings, and, with the install tests, every entry of every installed map; both reported
  projects, with their pieces put back where the reports had them, build (`build.py --quick`) and list the pieces in
  the bus stop by the rule, where main stops.

### F-233: A mesh emitter's MeshMaterial module sets its sections' materials
**Fixed** (27 November 2026; read offline from the 43 maps the editor's cache held, the editor's side checked on a
test server on CLrgScout_TheBarrens; nothing played).
- **What was seen.** CLrgScout_TheBarrens' plasma fire on the crashed Raider (Emitter_4, P_Plasma_Fire_A) was drawn
  as a still, see-through green shape. Its second emitter draws the mesh FX_WP_PlasmaShared.ASE_Plasma_Burst, whose
  one section has no material; its required module names M_Plasma_Shot_Twisted_Gooey, but its type data doesn't
  override the mesh's (no `bOverrideMaterial`). Its `ParticleModuleMeshMaterial` lists
  FX_Alien_Destruction_Plasma.M_Plasma_Fire_Mesh (added, unlit, two-sided). The export left that module out as
  changing nothing it drew, so the section took the neutral stand-in, opaque and lit.
- **The rule followed.** A section is drawn with the entry of the enabled MeshMaterial modules' `MeshMaterials` at its
  index (a later module's entry wins), else the emitter's material where its type data overrides, else the mesh's
  own. Where an emitter has both (278 LOD levels: the machines' debris and the grenade's rock chunks among them),
  the module comes first: Machine_Alien's override is M_Machine_Innards, the material its own
  mesh has, so its alien MI_Alien_Machinery_B would never show otherwise. That order is read from Firaxis's settings,
  not from the engine's code, which is not at hand.
- **What changes.** 40 systems of 38 of those maps have the module; 20 draw otherwise now. Those drawn with the stand-in
  before: the plasma fire, plumes and destroyed power core, the hologram nav sphere, the flying seagulls, the car
  explosion's and gas pump's shock rings and the generators' electric ball. Those with another material before: the
  seagulls (sparrows' materials), the unlit rats (lit ones), the hologram wall's face, the owl attack's rat, and the
  machines' debris and the grenade's rock chunks.
- **Fix.** Draw version 8 (export 50, effects_draw.mesh_materials, export.Exporter.particle_mesh): each section's
  material, and the emitter's material, blend, lighting and program, follow the rule.
**Fixed** (27 November 2026, the game-likeness plan's F1; read offline from the lab copy's 97 maps and their records'
134 streams, and the shader cache; the editor's side checked in a headless browser on DLC2_3_Furies; nothing played).
- **Which lights.** Six light components in the 231 packages name a `LightFunction`: DLC2_3_Furies' four
  `PointLightToggleable`s (brightness 3, white, radius 800, the lighting channels their own) with
  `FX_Gameplay_DLC_090.M_LightFunction_RedSlow`, and the dominant lights of DLC1_2_CnfndLight and URB_TrainStation,
  whose light functions name no material (the game draws those steady). The materials' expressions are cooked out
  (`EmissiveColor` names none); what they do is in the shader cache only: 29 shader maps have a light function shader.
- **What the game draws.** `FLightFunctionPixelShader`: the material's emissive colour, its mean (0.333 a channel)
  where `LightFunctionParameters.x` asks for greyscale, faded toward 1 by its y, written as its square root (the
  light attenuation buffer's encoding). RedSlow's emissive is the scalar `(1 + sin(pi t)) x 0.5` (and the editor-only
  `SelectionColor`, 0): the light goes from none to full and back every 2 seconds. Of the 29 light function shaders,
  10 give one factor for the whole light (RedSlow, WarningStrobe's three, HazardLight, FlickeringLight, three of the
  Sectopod's effects and LightFunctions; no map's light uses the others), 19 read where the light falls (a texture
  projected from the light: 17 by `texldl`, 2 by `texld`).
- **Fix.** Export 46: the light record's `lightFunction` (its material, its program, whether it moves; research/
  editor-contracts.md section 12), sliced from the light function shader with x and y taken as 1; the Game look sets
  each such light to its colour times the program's factor at the page's clock each frame (lighting.js `flicker`).
  One that reads where the light falls is drawn steady and named in the diagnostics. The game's clock starts with the
  battle, so the editor's pulse is not in step with a game's.
- **Not light functions.** Six maps change a light's brightness or colour by Matinee: looping ones on
  `PointLightComponent0.Brightness` in CLrgScout_DeepWoods and COverseer_Deepwoods (1.5 s) and on a light's
  `Brightness` in Act1_IntroLevel (0.4 s); one-off ones (0.15 to 0.35 s, colour and brightness together, not looping)
  in DLC1_2_CnfndLight, URB_TrainStation and DLC2_3_Furies, started by their scripts. The editor draws those lights
  steady; what starts the looping ones was not read.

### F-231: A wall the map shows broken has brick chunks along its broken edges, which the editor doesn't draw
**Open** (27 November 2026, the game-likeness plan's D5; read offline from the install, `tools/upk/audit_world_geometry.py
survey` over the lab copy's 97 maps and the 134 packages their records stream, evidence in
[world-geometry-audit-2026-11-27.json](evidence/world-geometry-audit-2026-11-27.json); nothing played).
- **What draws them.** A fracturing wall of the kind `XComDecoFracLevelActor` (brick cores under plaster) has two
  components on the map's `XComLevelVolume`: an `XComFracDecoComponent` (chunks of brick, `destBrickChunk_HD`, set in
  the wall's plane along its fragments' edges) and an `XComFracDebrisComponent` (brick piles on the floor below,
  `BrickPile_C`). Both are `ToggleableInstancedStaticMeshComponent`s, an instanced mesh of the engine's: one mesh drawn at
  each of its instances (an 80-byte record each: a 4x4 transform and the lightmap's and shadow map's UV biases), its
  translation from the level volume's place (with it added, each chunk lies within about 20 units of its fragment's
  centre; without it, thousands of units off). Its `PerInstanceBitfield` holds an entry an instance: the fragment it
  belongs to in the low 16 bits (`DECO_INSTANCE_UID`, 0xFFFF) and whether it is drawn in bit 23 (`INSTANCE_Visibility`,
  0x800000). The wall's `bForceDecoVisible` and `bForceDebrisVisible` would draw all; no map sets them.
- **What is drawn as the map loads.** 2,291 such components on 97 maps (1,148 decoration, 1,143 debris), 21,885
  instances. 428 decoration chunks have the bit, on 9 maps: DLC2_1_Portent 109, URB_PoliceStation 70,
  URB_OfficePaper_Terror 64, URB_ConvienienceStore_Terror 54, URB_CommercialRestaurant 30,
  URB_CommercialStreet_Terror 28, URB_PierA_Terror 27, URB_CommercialAlley_Terror 26, URB_Bar_Terror 20. No debris
  pile has it, even where its fragment is one the map hides.
- **The rule, read from the data.** A decoration chunk is drawn where its fragment is there and a fragment across one
  of its faces is not (the fragments the map hides: `EditorPaintedVisibleFragments`, which the editor already draws
  as holes): it holds for all 16,906 entries (428 drawn, 16,478 not). So the chunks are the broken edges of the walls
  the map shows broken.
- **The editor** draws such a wall with its holes and none of the chunks: the export reads only a level actor's mesh
  components (`Exporter.run`), and these are neither the wall's nor named as mesh components. Not known: whether the
  game redraws the chunks for fragments a Build's blasts take out (its bits are as the map saved them; the script's
  `UpdateInstancesRuntime` may set them again as the battle starts). One look at a broken wall of a Build in the game
  would settle it. A stage to draw them is planned, not built.

### F-230: What of a level's drawn geometry the export doesn't read: no terrain, one box of BSP, and instanced meshes
**Accepted** (27 November 2026, the game-likeness plan's D5; read offline from the install, `tools/upk/audit_world_geometry.py
survey` over the lab copy's 97 maps and the 134 packages their records stream: 231 packages, every one read whole,
evidence in [world-geometry-audit-2026-11-27.json](evidence/world-geometry-audit-2026-11-27.json); nothing played).
- **Terrain and the engine's other world geometry.** None: no `Terrain`, `TerrainComponent` or Landscape object, and
  no SpeedTree, foliage, spline mesh or fluid surface, in any of the 231 packages.
- **BSP.** Every level has its model (read to its vertex pool on all 231), but the game draws a level's BSP only
  through its model components, and only one package has any: Act2_Pier_script, a stream of the tutorial map's
  records, with three model components drawing six faces (12 triangles) in the engine's `DefaultMaterial`, a box from
  (1056, -528, 4096) to (2256, 112, 4352): 3,200 units over the highest piece of Act2_Pier (850). Left undrawn: it
  is no part of a battle's scene. A model component's layout as this install saves it: its model, a zone, its
  elements (each a lightmap, the component, its material, its BSP nodes as 16-bit indices, its shadow maps and its
  irrelevant lights), then its index and its nodes.
- **Instanced meshes.** 2,485 instanced components, 1,505 with more than one instance. The engine's own kind
  (`InstancedStaticMeshComponent`), two on each map's level volume (`FlameThrowerHit`, `FlameThrowerSplash`, which
  the flamethrower fills as it fires): no mesh, no instance, hidden. The rest are the fracturing walls' decoration and
  debris (F-231), of which 428 chunks on 9 maps are drawn as the map loads.

### F-222: Two particle modules are XCOM's own; beams and trails are placed on no map
**Accepted** (27 November 2026, the game-likeness plan's E4; read from the lab copy's 97 maps: every placed Emitter's
system, its emitters' first levels, their kinds and modules).
- **By use.** Sprites 14,630 placed emitters on 96 maps, meshes 7,493 on 96, ribbons 2 on one (EWI_ChryssalidHive's
  P_Hatching_Fish_Hanging_Warning), beams and trails none. The modules the likeness did not follow, by placed emitters:
  Orbit 3,312 (81 maps), EventGenerator 1,473 (69), EventReceiverSpawn 615 (41), VelocityMag 555 (40), SpawnPerUnit 430
  (86), LocationEmitter 330 (41), AttractorPoint 107 (22), SizeMultiplyVelocity 66 (33), LocationEmitterDirect 61 (16),
  SizeByDistance 35 (9), KillBox 8 (5), EventReceiverKillParticles 5 (5).
- **Followed (E4)**: all but VelocityMag and SizeByDistance, which are XCOM's own classes (`StartVelocityMag`; a
  `MaxDistance`, a `MaxDistanceVariable` and a `SizeMultiplierVsDistance`) whose code is not read: left out, named in
  the likeness's left-out list as before.
- **Not drawn**: the two ribbons (no beam or trail is placed).

### F-221: The local factory's see-through base pass reads its UVs through abs() of a literal
**Open** (27 November 2026, the game-likeness plan's E1; read off the shaders of the install's RefShaderCache).
- **What is.** The base pass vertex shader of a see-through material on the local vertex factory writes the mesh's UV
  as `mul o1, c5_abs.yyzz, v4.xyxx`: the UV times abs() of a literal (1 and 0). The slice's symbolic run took any source
  modifier but a minus for something it could not follow, so the UV became "made from more than inputs" and the colour,
  glow and opacity that read it were refused: CSmallScout_DirtRoad's smoke wall (M_Roiling_Smoke_Wall_Trans), the
  Skyranger's thruster flames and lights, the holograms' bases, and most see-through pieces.
- **What E1 does.** A particle's slice (`vertex_outputs(literal_abs=True)`) reads abs() of a literal as the literal's
  size: every mesh emitter of CSmallScout_DirtRoad (63 placed) and AlienBase01 (132) has its programs.
- **Open.** A piece's slice still refuses it (its programs, the scores of track A and the library's pieces would all
  change): track A's to take up.

### F-220: A particle's material is drawn by its shaders for its vertex factory
**Fixed** (27 November 2026, the game-likeness plan's E1; read off the install's shaders and the likeness shots of
track H; nothing to play: it is the editor's drawing).
- **The factories.** A sprite's material has shaders for FParticleVertexFactory, FParticleSubUVVertexFactory and their
  DynamicParameter kin (and a beam's or trail's for FParticleBeamTrailVertexFactory); a mesh emitter draws with the
  mesh's local factory. The base pass's pixel shader is the same material code for each; their vertex shaders say what
  each stream is: texcoord0 the corner's UV in the first sub-image (xy) and the second (zw), texcoord1 the particle's
  colour, a SubUV factory's texcoord2 the blend between them (written to color0.x), a DynamicParameter factory's
  texcoord3 the dynamic parameter (a beam's texcoord2). A mesh particle's colour and dynamic parameter reach its material
  as the vector parameters MeshEmitterVertexColor and MeshEmitterDynamicParameter.
- **The screen's inputs.** A soft particle reads its place on the screen from texcoord5, a copy of the position the
  vertex shader writes (its relative reads of AxisRotationVectors hide it from a numeric run, so the slice follows the
  copy itself: `Clip`), and the depth behind it from SceneColorTexture's alpha (UE3 keeps the scene's depth there) at a
  level (`texldl`), turned into a distance with MinZ_MaxZRatio. texcoord6.xyz is the base pass's tangent-space vector
  to the camera, as the local factory's numeric match shows.
- **The game's numbers.** An added particle's shader multiplies its own colour by its opacity and writes 0 as its
  alpha (M_Flare_Highlight); a see-through one writes the colour and the opacity apart. The fires carry numbers in
  their colour's green and blue (each flame's offset into its scrolling texture), which their shaders read: the page
  hands the program the colour as the game gives it.
- **Fixed.** Of the placed emitters' drawn sprites, 205 of 208 on CSmallScout_DirtRoad and all 993 on AlienBase01 are
  drawn by their programs (the leaves' Ground_Leaves_Unlit reads a colour1 the slice can't follow and keeps the old
  rules). Track H's likeness: CSmallScout_DirtRoad 10.69 to 5.06, AlienBase01 16.21 to 13.17, all twelve 9.46 to 6.93
  (the see-through smoke and the holograms' glare no longer drawn too bright and bloomed).

### F-212: A decal material's program is not sliced yet
**Open** (27 November 2026, the game-likeness plan's D1; read offline with `tools/upk/audit_decals.py --programs` over
the 165 decal materials of the install's placed decals, evidence in
[decal-audit-2026-11-27.json](evidence/decal-audit-2026-11-27.json) `materials`).
- **The materials.** 165 decal materials on 3,069 placed decals: by decals, translucent 2,416, modulate 337, masked
  316; 136 unlit, 29 lit (423 decals). 163 match their shader map exactly, 2 by their switches' values. Each has
  shaders for the local vertex factory (a mesh's) and for the decal ones (`FLocalDecalVertexFactory` on static meshes,
  two GPU-skinned ones), and no lightmap pass for the decal factory: the game draws a decal with no lightmap, an unlit
  one by its base pass alone, a lit one with the light passes besides.
- **The decal factory's base pass.** Its vertex shader makes `texcoord0` from the decal's own constants (`DecalMatrix`,
  `DecalLocation`, `DecalOffset`: the texture coordinates in x and y; `DecalBlendInterval` in z, the blend; the depth
  along `DecalLocalNormal` in w), its camera vector in its own tangent frame (made from `DecalLocalTangent` and
  `DecalLocalBinormal`, F-211) and its normal frame against the mesh's in `color1`. Its pixel shader cuts by
  `DecalNearFarPlaneDistance` and fades over the last fifth of the depth. The slice has no input for these: its colour
  is sliced for 6 materials (167 decals).
- **The local factory's base pass**, whose program export 47 puts on the material's record: its vertex shader writes
  the mesh's first UV channel as `mul o1, c5_abs.yyzz, v4.xyxx` (the literal (0.0078, -1, 0, 0.01) read absolute: one,
  one, nought, nought), and the slice's vertex reader takes any modified read of a constant for more than inputs. So
  136 of the 165 (2,753 decals) are refused for "texcoord.x is made from more than inputs"; the colour is sliced for 35
  (483 decals). Other materials whose vertex shaders read a literal this way are refused for the same reason.
- **What it needs.** The slice's vertex reader to fold a modified read of a literal; for the decal factory, inputs for
  the decal's coordinates, blend and depth (the export writes them in the mesh's two UV channels) and its planes, and
  its tangent frame (the mesh's tangents). Then the page draws a decal by its program, as the decals plan has it.

### F-211: What the game's decal vertex shader makes of a stored vertex
**Open** (27 November 2026, D1; the shader read from the install's RefShaderCache, its fit checked offline over every
placed decal of the install with `tools/upk/audit_decals.py`, evidence in
[decal-audit-2026-11-27.json](evidence/decal-audit-2026-11-27.json); nothing drawn or played).
- **The shader's part** (MI_Fire_Puddle_Decal_C's `FLocalDecalVertexFactory` base pass, the same in every decal
  material): with p the vertex in its receiver's space and L, T, B, N the decal's location, tangent, binormal and
  normal in that space, `texcoord0.xy = DecalOffset - DecalMatrix (p - L) + 0.5`; `texcoord0.z = saturate((dot(N, n) -
  (a + b) / 2) / (b - a) + 0.5)` with n the surface's normal and (a, b) `DecalBlendInterval`; `texcoord0.w = dot(L - p,
  N)`; the camera vector in the frame `cross(n, normalize(cross(n, T)))`, the same with B, and n. The pixel shader cuts
  (`texkill`) where a coordinate leaves 0..1 or the depth leaves `DecalNearFarPlaneDistance`, and multiplies the
  material's opacity by the blend and by `saturate(5 (far - |depth|) / far)`.
- **The engine's part** (its code, not in a file): `DecalMatrix`'s rows are T TileX / Width and B TileY / Height,
  `DecalOffset` is (OffsetX, OffsetY) and `DecalBlendInterval` the cosines of BlendRange's Y and X. Checked: the 3,062
  decals the game clipped (all but the 7 of Act1_IntroLevel saved with bNoClip) have every stored vertex inside 0..1
  in both coordinates (within 0.006) and inside the near and far planes, with the actor's frame and the size as
  decal_records reads them; a decal of 638 by 5,981 on an actor at DrawScale 5 and one of 58 by 55 at 0.5 reach exactly
  1, so the actor's scale does not size a decal. Only one decal sets TileX, TileY or NearPlane, none an offset or
  DecalRotation, so their places in the sum rest on the engine's form.
- **Which way the texture runs.** u grows along -T (the actor's +Y), v along -B (its -Z): the decal's picture reads
  unmirrored seen along its projection, and the shader's own tangent frame, -T and -B turned into the surface, runs the
  same way, as a tangent frame must for its normal maps. Not yet held against the game: URB_Bar's graffiti decals
  (GraffitiDecals_A) would show a mirror.
- **Where it is used.** export 47 writes each decal mesh's vertices with these values (decal_records.coordinates,
  surface_frame), worked out in the world: the same as the game's in its receiver's space for a receiver at scale 1;
  for a scaled one the blend and depth differ by the scale (DecalLocalNormal is the world normal by WorldToLocal, not
  its inverse transpose).

### F-210: A placed decal stores its triangles on each surface it lies on, and its frame is its actor's
**Fixed** (export 47 carries every decal with its parts by piece; nothing drawn yet. Found 27 November 2026, the
game-likeness plan's D1: `tools/upk/audit_decals.py` over the 153 packages the map records name (base maps and
streams, Firaxis-cooked), 11 s; evidence in [decal-audit-2026-11-27.json](evidence/decal-audit-2026-11-27.json)).
- **The data.** 3,351 decal components in 81 of the 153 packages: 3,069 on DecalActors with stored triangles, 282
  archetypes' with none (the civilians' bodies' archetypes, a physics prop's closure). After its tagged properties a
  component saves a count of receivers and, for each: the receiving component (always a StaticMeshComponent of the
  level: 4,660); its vertices as a sized array of 28 bytes each (the position in the receiver's own space, a packed
  tangent and normal, a lightmap coordinate, always zero); its 16-bit indices the same way (none for the 7 decals saved
  with bNoClip, whose 13 receivers' vertices are three a triangle); the count of triangles; a lightmap type (always 0);
  a counted array of shadow maps (always empty); two integers (always 0). Every component reads to its last byte:
  1,707,197 vertices, 619,501 triangles, 51.7 MB.
- **The frame.** A DecalActor's component follows its actor (Default__DecalActorBase's component:
  DecalTransform_OwnerAbsolute): the decal stands at the actor's Location, its normal the actor's -X axis (it looks
  along +X), its tangent its -Y and its binormal its Z. Where the component saves HitLocation, HitNormal, HitTangent
  and HitBinormal they are these, on every decal of the install. No decal is a DecalActorMovable.
- **The size and material.** Width, Height, NearPlane, FarPlane, TileX, TileY, OffsetX, OffsetY, DecalRotation,
  BlendRange and DepthBias are the component's own, else its archetype's in the package, else Default__DecalComponent's
  (200, 200, 0, 300, 1, 1, 0, 0, 0, (89.5, 180), -0.00001). 76 decals of 11 maps (URB_StreetHurricane 23,
  URB_CommercialStreet 21, ...) are placed from archetypes in their package (the fogged civilians' bodies) that keep
  their size, HitNormal and material: read from the component alone, 24 of them seemed to spill past their box.
- **What it means.** The game draws a decal as its stored parts, each with the surface it was stored for: the
  triangles do not follow a moved piece, and a Build that moves a piece leaves its decals behind (KNOWN-BUGS.md KB-3,
  F-50). What it draws of a part when its surface is moved, hidden or broken is not checked.

### F-203: A turned sun's shadows do not darken moving things in the game
**Open** (27 November 2026, the game-likeness plan's T-S5: EXP-100 and its control; the Build's data read offline).
- **What is seen.** On URB_Bar built with baking under a sun turned to 20.7 degrees from a new side, one soldier moved
  by TeleportToCursor with the same facing and camera is as bright on a tile in the bar's new shadow as on one in the
  sun (torso armour (85, 123, 133) against (78, 116, 126)) while the ground under him changes from shade to sun; on the
  sunlit tile he takes no orange from the sun either. On URB_CommercialStreet as the game ships it the same test
  gives (63, 100, 141) in a building's shadow against (86, 139, 169) in the sun.
- **What the Build wrote.** At the shade tile the light's map of the level (`sun_bake.shadowed_by_map`) puts points
  16, 64 and 128 units up in shadow, and the four nearest lighting samples (`bShadowedFromDominantLights`) are marked; at
  the sun tile, lit and unmarked. URB_CommercialStreet's own data reads the same way at its tiles. The game holds the
  map's new header (direction, importance box, size). Bar's Long War patch levels hold no lighting samples.
- **Not the bake.** Two quick Builds with the sun made pure red at brightness 2, its own direction kept, and the
  units-only sky light (F-52) at 0: on URB_CommercialStreet the soldier is lit red in the sun and stays blue in a
  building's shadow. On URB_Bar (the moon's direction, 80.7 degrees up) the sunlit ground, walls and vehicles turn red
  (the sun's direct light is drawn at run time on both maps; only its shadows are baked), but the soldier was not lit
  red anywhere in one session (after one faint red first shot), and in a later session he was lit red everywhere,
  inside the bar under its roof too. So on Bar the sun's shadows never reach units, baked or not, and whether its light
  does changes between sessions; nothing he did told the two apart.
- **Ruled out.** The two maps' dominant lights save the same members (no lighting channels of their own); their
  WorldInfo's CharacterLitIndirectBrightness and CharacterShadowedIndirectBrightness are the same (2, 2); neither map's
  Kismet uses SeqAct_UnitLightingChannels; the sky domes cast no shadow and collide with nothing. The game's
  XComUnitPawn.ChangeLightEnvironmentForCurrentEnvironment (indoors, outdoors) is not it: the soldier keeps one light
  environment, with the same readable settings (bEnabled, bDynamic, MinShadowAngle 80, bSynthesizeDirectionalLight,
  bUseBooleanEnvironmentShadowing False), indoors and out, on both maps; only CurrentBuildingVolume changes.
- **Not settled.** What a unit's light environment takes the sun's visibility from on Bar, and what changes between
  sessions.

### F-202: The sky chosen stands where the map's own domes stood, in the chosen dome's own scale
**Accepted** (EXP-100, 27 November 2026: nothing of the full-size dome shows in the game. Found 27 November 2026, the
game-likeness plan's T-S6; read offline from a quick Build of URB_Bar at 13:00 with the noon sky, EXP-99's project with
`--sky day`).
- **The domes.** A map's sky is one or two pieces whose mesh is `Skybox.Meshes.SkyDome` (a hemisphere 127,000 units
  across, its pivot at the middle of its base), its material the sky (`Skybox.Materials.NightSky`, `NoonSky`,
  `DuskSky` and a few others; T-S0's survey: 93 of 97 maps have one, AlienBase01, AlienBase02, CB2_MP_Blank and
  EWI_HQAssault none). Some maps keep a second dome turned over under the map, and some a black ground plane
  (`Skybox.Meshes.GroundPlaneBlack`), which is no dome. None collides with anything; Bar's has no lightmap and no
  shadow map, so no bake reads it.
- **What a Build makes.** Bar's two domes (XComLevelActor_257 upright at DrawScale 2, DrawScale3D 1, 1, 1.3, and
  XComLevelActor_63 turned over, DrawScale 2 with DrawScale3D 0.206) are taken out of the level's list, and two copies of
  URB_TruckStop_EWI's noon dome stand at their places and turns, each in the noon dome's own scale (2; 1, 1, 1.3): the
  turned-over one is a full-size dome under the map where Bar's was a fifth of the size. The tile data and the rebuild
  volumes are the map's (F-201).
- **In the game (EXP-100, a baked Build of URB_Bar at 08:00 with the noon sky).** The game holds the two copies
  (XComLevelActor_470 upright, _471 turned over, both DrawScale 2 and 1, 1, 1.3) and none of Bar's own. From far and
  high on four sides everything below the horizon is one flat colour, the map's fog (90, 77, 96), up to a sharp line
  where the bright day sky starts; from below the map, the fog's colour alone. No bowl, seam or wall of sky shows.
- **In the editor.** The Game look draws the sky at the far plane with no fog, so the full-size dome under the map
  showed as a second sky below it (a mirrored sun at the bottom; from some cameras a near-black background). The view
  now draws each copy with the replaced dome's own matrix, its size included (both are the one sky dome mesh), so the
  bowl under the map stays the map's. The Build's copies keep the chosen dome's size, which the game does not show.

### F-201: A hidden piece that collides with nothing gets no rebuild volume
**Fixed** (27 November 2026, the game-likeness plan's T-S6: `native_copy.hide_pieces`; read back offline from the Build
of F-202, test_native_copy.py; nothing played).
- **What was.** Every piece an edit takes out got a rebuild volume over the tiles its box crosses, plus a ring
  (`hide_tiles`), and named its box among the changes whose tiles the Build writes as the battle's rebuild leaves them
  (F-157). A sky dome's box holds the whole map: its delete would have made the game rebuild every tile at load, as a
  copy of one once seeded every tile (F-93).
- **Fix.** A piece that collides with nothing (`native_copy.collides`, the export's `collides: false`) holds no tile,
  so taking it out changes none: it gets no rebuild volume and names no change; its section says `collides: false`. A
  cleared map's hides get no volume of their own as before. None of build_outputs.py's inputs hid such a piece outside a
  cleared map, so their Builds are as they were, byte for byte.

### F-200: The time of day is set on the map's own lights in place, without a bake
**Verified** (EXP-99, 27 November 2026: two quick Builds of URB_Bar played in the lab copy. Found 27 November 2026, the
game-likeness plan's T-S2: `native_lights.apply_sun`; read offline from quick Builds of the configured install's
URB_Bar made day by EXP-99's project).
- **In the game (EXP-99).** The game holds the Build's values (`getall` read back the light's Rotation, colour and
  brightness and the sky light's). The map is day-lit: the frames' mean colours from the three likeness cameras went
  from (45, 35, 65), (43, 39, 72), (45, 43, 81) to (64, 59, 62), (64, 64, 68), (76, 79, 79) at 10:00; soldiers show
  natural colours, their shaded side grey with a faint blue. It holds through a save and load. With the light turned
  (80.7 to 56 degrees up, the same side), moving things take the new direction from the actor's Rotation: the
  soldiers' shadows all fall toward -X, +Y, and vehicles' faces toward the light are some 30 to 38% brighter than with
  the direction kept, while the static surfaces stay within 4%. The baked shadows stay the moon's: a narrow band under
  the bar's wall beside the soldiers' long shadows. A soldier's shadow length tells nothing here: the units' composite
  shadows are long under either light (their light environment's MinShadowAngle 80).
- **What a Build changes.** Of URB_Bar's 14,051 exports, three: the `DominantDirectionalLight` (its `Rotation`, where
  the direction changes), its `DominantDirectionalLightComponent` (`LightColor`, `Brightness`) and the
  `SkyLightComponent` (`LightColor`, `Brightness`, `LowerColor`, `LowerBrightness`), each value written where the
  component saves it, none added; every other export, the tile data among them, byte for byte the base map's. At 13:00
  the moon (pitch -14697, yaw -41323; 66, 69, 136 at 1.1) became the sun (pitch -10194, yaw 24213; 255, 245, 215 at
  1.1); at 10:00 with the direction kept, 255, 250, 180 at 1.0 and the actor untouched.
- **What stays.** The light's `LightGuid` and `LightmapGuid`, so every shadow map of the map still belongs to it; its
  shadow map of the level (12,804 depths) and `DominantLightShadowInfo`, the old light's (F-176); the alpha byte of
  each colour (0 on Bar's moon and sky light).
- **No cached matrix.** Unlike a placed point or spot light's component, which saves `CachedParentToWorld` and which
  the light writer moves with its light, the dominant light's component saves none: its direction is the actor's
  `Rotation` alone, as the export and the editor's view read it. Whether the game takes a turned direction from it at
  load is what EXP-99's second run shows.
- **The old shadows.** A turned light's distance-field shadow maps on the static pieces (627 on Bar, F-177) and its
  shadow map of the level for units stay the old light's until a Build with baking makes them again (stage T-S4); a
  quick Build that turns the light says so (`sun-shadows-stale`).
- **The records.** URB_Bar's variant has one record (its abduction; URB_Bar_Terror is a map of its own): its
  `TimeOfDay` went from `eMissionTime_Night` to `eMissionTime_Day`.

### F-198: A piece with the sun on its IrrelevantLights stays without a turned sun
**Fixed** (27 November 2026, the game-likeness plan's T-S4: tools/bake/sun_bake.py `own_shadow_maps`, run by the copy
tool before the relight; checked offline on URB_Bar built through the copy tool with the sun lane turning its moon to
Rotation (-2912, 16384, 0), a sun 16 degrees up from the west, and by the bake suite's test_sun_bake.py; nothing
played: EXP-100).
- **What.** A lightmapped piece wholly in the map's own sun's shadow lists the light on its `IrrelevantLights` and has
  no shadow map of it (F-184), and the game draws none of the sun on it. A turned sun's whole-map trace (F-197) writes
  every shadow map there is; such a piece had none to write, so it stayed without the new sun however the sun now
  reached it.
- **How much.** URB_Bar's level lists 314 such pieces (the bar's floors, its furniture and fittings, but also
  destructible props outside). Toward the turned sun, 60 of them are lit on a texel at least (by a ray from each texel
  of the shadow map they would get), 40,455 of their 359,045 texels: 41 destructible props (up to 72% of a piece's
  texels), 8 level pieces among them two large ones (XComLevelActor_91 and _302, 10,165 and 3,850 texels lit), 10
  fracturing pieces and a static mesh.
  Counted by rays from the lightmap texels with more than 1% lit, as first written here: 50.
- **The fix.** In a Build with baking whose sun turned, the copy tool's step before the relight
  (`sun_bake.own_shadow_maps`, on the grown map with the light turned in it, through the growing writer) traces each
  such piece of the level in the scene after the edit (the casters of the pieces the level lists), and gives each that
  the new sun reaches on a texel at least a shadow map of its own: a clone of one of the map's ShadowMap2D of the
  light with a blank distance-field texture the size of the piece's lightmap rectangle and a texel's ring, the
  piece's lightmap UVs one texel in (as a made piece gets one: frac_walls `dominant_shadow`, `own_shadow_size`,
  `shadow_map_export`), added at LOD 0 (`set_shadow_refs`), and takes the light off its `IrrelevantLights`
  (`irrelevant`); read back. The relight's whole-map trace then fills it. A piece that lists the light and keeps a
  map of it too (URB_Bar: 2) keeps its map and loses only the entry; the pieces the sun does not reach stay as the map
  has them, their bytes unchanged. The writer's record (`sunShadowMaps`) names each piece, and the Build's light stage
  counts them.
- **On URB_Bar:** 60 pieces, 59 given maps of their own and one that kept its own; the step takes 5.5 s; the relight
  then traced 767 shadow maps (708 and 59), the copy tool's whole run 41.6 s (31 s before); since the sky domes are
  left out of the sun pass (F-197), 765. Read back, the 60 pieces'
  359,045 texel centres on the side a ray gives on 99.35%, and on 99.99% away from the shadows' edges; 40,841 lit.
  The 254 others still list the moon, with no shadow map of it but the one that kept one, and the sun reaches none of
  their texels.

### F-197: A turned sun's shadows made again for the whole map in a Build with baking
**Fixed** (27 November 2026, the game-likeness plan's T-S4: tools/bake/sun_bake.py run by relight.py --sun-turned, which
the Build passes when its native edit's `sun.directionChanged` is true; checked offline on URB_Bar, `tools/upk/audit_suns.py
turn`, evidence in [sun-audit-2026-11-27.json](evidence/sun-audit-2026-11-27.json) `turn`, and by the bake suite's
test_sun_bake.py through the copy tool with the sun lane; nothing played: EXP-100).
- **What is made.** Every distance-field shadow map of the dominant light on a piece the level lists, traced from
  nothing in the scene after the edit (shadowmaps.fresh_shadow_map, written as it is) in place of the reached ones an
  edit's relight changes; the light's map of the level for moving things made again for the new direction (F-195);
  each lighting sample's mark set again by one ray toward the light. All in the relight's one write
  (lightmap_writer.run's `edits` for the map of the level and the marks, through package_edit.write_edited) and read
  back (sun_bake.verify). The relit pieces kept for a project's next build (relight.PieceCache) are kept for one sun:
  its direction is in their key.
- **The debris volume's pieces** (81 `XComDebrisStaticMeshComponent` under URB_Bar's `XComLevelVolume_4`, F-177) are
  traced too, read through lighting_records' component reader: traced for the map's own moon, their fields fall on
  the stored side on 90.3% of texels (each piece's share, averaged) against 91.3% for sixty of the map's other
  pieces, so their transform is read right. An edit's relight still leaves them, as before.
- **URB_Bar, its moon turned to a sun 16 degrees up from the west** (Rotation (-2912, 16384, 0)): 708 shadow maps (627
  and the 81 debris pieces' shadow maps) in 28.9 s on 16 workers, 22 s of it the tracing (296 s of the workers'
  time), 4.5 s the write; the copy tool's whole run with the sun lane 31 s. Read back: 4,238,589 texel centres on the
  side a ray from each gives on 99.58%, and on 99.99% of the 3,721,694 away from the shadows' edges (values under
  0.25 or over 0.75); 1,914,918 texels changed from the moon's. The lighting samples: 222 marked before, 455 after,
  every mark as its ray gives it. The map of the level: 132 by 97 kept (Lightmass would give the new box 55 by 128),
  21 by 66 units a texel; every depth changed.
- **What stays the old sun's**, as the plan has it: the lightmaps' bounce of the old sun and the lighting samples'
  own light. The pieces with no shadow map of the sun that the new one reaches get one first (F-198), so these
  figures, from before that, grew to 767 shadow maps and 41.6 s.
- **The sky domes** (the map's own, and the copies of another map's a project's sky makes in their place, T-S6's
  `SkyDome_time<n>`) take no part: no caster of either of the relight's scenes with `--sun-turned`, no receiver of
  its trace, none given a shadow map (sun_bake `dome_actors`, by native_copy's `sky_dome`). A dome stands round the
  map, 127,000 units across, or turned over under it, and some cast shadows (URB_Bar's bowl under the map,
  `XComLevelActor_63`); stood upright round the map in a scratch copy, it shades over 99% of the moon's lit
  lighting samples in a scene of every caster and under 1% in the sun pass's, whose marks stay the map's (within 10
  of 222).
  URB_Bar's two domes' shadow maps are no longer traced: 706 of the map's.

### F-196: The level map's yardstick of T-S0 depends on the light's height; what the map puts in shadow does not
**Accepted** (27 November 2026, T-S4; `tools/upk/audit_suns.py level-rule` on eleven maps and `turn`, evidence in
[sun-audit-2026-11-27.json](evidence/sun-audit-2026-11-27.json) `levelRule` and `turn`).
- **The yardstick.** T-S0 held URB_Bar's map of the level against rays from each texel's centre (F-176): 92% within 25
  units. A texel's depth along a low light changes by hundreds of units across it (a 100-unit texel of a 16-degree
  sun spans about 350 units of ground depth), and Lightmass stores the deepest of its rays (F-195), so the game's own
  maps meet the yardstick less the lower their light: URB_Bar's moon (81 degrees) 92%, URB_HighwayBridge (50) 68%,
  URB_PoliceStation (52) 67%, CSmallScout_DirtRoad (81, a forest) 66%, URB_CommercialStreet (39) 18%,
  LSmallScout_River (40) 3%, URB_TruckStop (19) 6%, URB_Trainyard, URB_ResearchOutpost and CLrgScout_TheBarrens (16)
  5%, 8% and 5%, CLrgScout_Stonewall (11) 1%.
- **What the map does instead.** Read as the game looks a point up (its light-space place, the texel holding it, in
  shadow when deeper than the stored depth: sun_bake.shadowed_by_map), the lighting samples put in shadow against
  their rays: the game's maps 97% (URB_Bar), 96% (URB_CommercialStreet), 93 and 92% (URB_HighwayBridge,
  URB_PoliceStation), 91% (CSmallScout_DirtRoad), 78% (LSmallScout_River), 92%, 82% and 74% (CLrgScout_TheBarrens,
  URB_Trainyard, URB_ResearchOutpost), 68% (CLrgScout_Stonewall), 52% (URB_TruckStop). The map made by the baker's rule
  for the same light in the same box, in the same order: 97, 96, 93, 94, 95, 92, 92, 87, 79, 77 and 54%, within 0.2
  points of the game's on the first three and better on the rest.
- **URB_Bar turned to a 16-degree sun:** the written map meets the old yardstick on 8% of texels, and puts the
  lighting samples where rays do on 90.3%, in the range of the game's own maps of such suns.
- So the check of a turned sun's map of the level is what it puts in shadow, not the centre rays.

### F-195: The dominant light's map of the level as Lightmass makes it
**Fixed** (27 November 2026, T-S4: tools/bake/sun_bake.py makes it for a turned sun; read offline over the 97 base maps
of the configured install with `tools/upk/audit_suns.py level-rule`, evidence in
[sun-audit-2026-11-27.json](evidence/sun-audit-2026-11-27.json) `levelRule`; nothing played: EXP-100).
- **The frame.** Light space's z is the light's direction (its actor's `Rotation`: the stored direction lies within
  0.021 degrees of it on every map); x is the world's x made square to it where the light stands nearer the vertical
  than either level axis, else the world's z; y is x cross z (UE3's FindBestAxisVectors: a left-handed basis).
  `LightToWorld`'s rows are the three axes and `WorldToLight` its transpose: on all 93 maps with a map of the level,
  within 4e-7 of what they store.
- **The box.** `LightSpaceImportanceBounds` is the world box of the map's Lightmass importance volume (its brush's
  bounds through its pose and scale), its eight corners through `WorldToLight`: within 0.002 units on all 93. Every
  map with a map of the level has exactly one such volume, and none is turned.
- **The size.** `ShadowMapSizeX` and `Y`: the box's width and height over 100 units times the WorldInfo's
  `StaticLightingLevelScale` (URB_Bar 0.5: 50 units a texel), truncated, at least 4: exact on all 93.
- **The depths.** For texel (X, Y), 5 by 5 rays along the light from the box's near face at the fractions (X + a/4) /
  (sizeX - 1) and (Y + b/4) / (sizeY - 1), a and b from 0 to 4 (the texel's corner to the next one's); the texel's
  depth is the deepest hit, a ray that meets nothing counting as the far face, stored as 0 to 65535 of the box's depth.
  Against the stored depths, within 1 and 25 units: URB_Bar 94% and 98.7%, URB_HighwayBridge 93% and 99.0%,
  URB_CommercialStreet 25% and 96.9%, URB_PoliceStation 53% and 93.4%, CSmallScout_DirtRoad 13% and 85%,
  LSmallScout_River 14% and 70%; under 11 to 19-degree suns 39 to 55% within 25 and 65 to 92% within 100 units, the
  errors on both sides (median 0 to -30 units), where a texel's depth spans hundreds of units (F-196). Of the
  layouts tried, 4 by 4 rays to the texel's three-quarter mark fit URB_Bar a little worse (91% within a unit) and
  every low sun worse (the stored depths deeper); centres, the mean or the shallowest worse still.
- **A turned sun's map** keeps the stored size, as a write in place cannot change the count of depths: its texels
  stretch to the new box (URB_Bar under a 16-degree sun: 21 by 66 units).

### F-190: A baked Build's package holds only the lighting textures it wrote
**Accepted** (27 November 2026, the game-likeness plan's B4; read offline from two baked Builds of URB_Bar in scratch
and builds folders: one made before 19 November with its texture cache beside the map, one made for the check with
its lightmaps inside the map).
- **What a Build writes.** The relight writes a relit piece's texels into its atlas where the atlas is
  (`lightmap_writer.py`: the texture redirected to the variant's cache, then put inside the map): the same texture
  object as the map's, under the map's name (`DirectionalMaxComponent0_1`, `ShadowMapTexture2D_323`). A copy made
  with lighting of its own gets new textures (`NormalizedAverageColor1_90`), cropped to what it reads. Every other
  texture keeps naming the base map's texture cache (`Lighting.tfc`) in the game install.
- **What that means for reading a Build.** The package's folder alone can't give a relit piece's whole light: of
  the 23 components the earlier Build relit, 3 sun shadow maps it did not write were unreadable from its folder. The
  game reads them from its own CookedPCConsole, where the package is installed.
- **How the editor lives with it.** The server reads a Build's light with the game install's maps as the package's
  texture caches (`package.cache_file`'s `elsewhere`, `build_light.py`): 0 unreadable then, and the Build made for
  the check (436 components relit, 44 textures) read in 1.0 s. The page packs a relit atlas in the map's atlas's
  place by its name, so a piece the Build did not relight that shares it reads the same texels as before. Without
  the game install's maps a relit piece's texture the Build did not write is left out (a warning in the export's
  diagnostics), and the page lights that piece's sun live.

### F-184: A piece wholly in the sun's shadow lists the sun on its IrrelevantLights and has no shadow map of it
**Fixed** (27 November 2026, the game-likeness plan's B3; read offline from the configured install's URB_Bar,
CSmallScout_DirtRoad, LAbductor_FarmOutskirts and AlienBase01, and seen against track H's game shots).
- **What the maps hold.** Every lightmapped static mesh component of the four maps with no shadow map of the
  dominant light lists that light on its `IrrelevantLights`: URB_Bar 294, CSmallScout_DirtRoad 42,
  LAbductor_FarmOutskirts 254, AlienBase01 106; none has neither. A few list it and keep a shadow map as well (2, 7,
  15 and 4). On URB_Bar they are the inside pieces: the bar's floors (`URB_Bar_384Floor`, `URB_Bar_384CFloor`), its
  tables, stools, chairs, pictures and signs, rugs, the ceiling lights and ducts.
- **What the game does.** A light on a piece's `IrrelevantLights` is not drawn on it, so these pieces take none of
  the sun or moon, whatever hides their roof: in the game's shot of the Bar's kitchen (ub-2) its floor is dark under
  the cut-away roof.
- **What the editor did.** B3 drew the sun on a lightmapped piece through its shadow map where it has one, and
  through the live shadow map where it has none. The cutaway leaves the roof out of the live shadow map, so the
  kitchen floor was moonlit.
- **Fix.** Export 45 marks such a piece `sunIrrelevant` (`baked_light.sun_irrelevant`), and the Game look draws none
  of the sun on it. Track H's mean colour difference went from 9.66 to 9.46 (LAbductor_FarmOutskirts 7.28 to 5.79;
  URB_Bar 4.64 to 5.16; CSmallScout_DirtRoad 10.50 to 10.69; AlienBase01 the same).
- **Why the Bar scores worse.** In the game, its wood floor has a blue sheen that the editor's live moon happened to
  stand in for. Not settled. The floor's material, `FloorWood_BNatural`, switches its 2D reflection on (`Refelction`:
  true, `Reflection2D` `FX_Shared.T_Goop_Reflection_Irridescent_B`, `Reflectivity` 0.2), which the editor's drawing
  of the material leaves out. But the sheen is not a fixed texture: in EXP-99's day Builds (the moon made a warm sun
  in the same direction) the floor's mean blue fell from 48.9 to 38.1 at 10:00 and 32.4 at 13:00 while its red stayed
  near 60 to 69, so the sun does not light the floor (the rule holds), and the sheen follows something the time of day
  changes: the night grade's blue, the sky light, or the reflection's own lighting. A matter for track A.

### F-183: A material for each lightmapped part costs more than the lightmap
**Fixed** (B2, 27 November 2026: every lit material shares the two packed atlases, and each lightmapped part carries
its lightmap UVs and scales as attributes of a geometry of its own; from the same camera the Game look takes 4.9 ms
with the baked light and 4.9 with the lights live. Found 27 November 2026, the game-likeness plan's B0; the spike of B2 on URB_Bar, timed on this PC by
`tools/viewer/perf_probe.py --camera` from track H's ub-1 camera at 1600 by 1000, 40 frames a figure, three runs;
evidence research/evidence/baked-light-survey-2026-11-27.json).
- **The bar's three frames** (ms; the chain's frame, then without it): Neutral 3.8 (5.4 with the sun's shadow
  pass); the Game look with the map's lights live 4.5 (3.8); the Game look with the baked light 5.7 (4.9). 129
  shader programs without the spike, 177 with it; opening the map 4.3 s, 6.1 s with the spike's atlases and
  materials (B2 fetches nothing until the Game look is first on).
- **Where it goes.** The spike gives each of the 1,109 lightmapped parts a clone of its shared material (the program
  shared, the atlases and scales its uniforms). In one page, six turns of 60 frames each (medians, the chain's
  frame): lights live 4.95, the spike 6.42, and one baked material for each shared material (the light wrong, the
  shader's work the same) 5.09. Three.js uploads a material's uniforms again whenever the material changes, and
  sorts by material: with a material a part it did so at every draw, and switched program at nearly every draw
  until the parts of one shared material were drawn together (renderOrder: about half a millisecond back).
- **What B2 takes from it.** The shader meets the bar (+0.15 ms, and the lightmapped pieces skip the light grid's
  loop); the hand-over does not. B2 needs a piece's lightmap reached without a material of its own: its few values
  pushed at the draw where the material stays the same, or a piece index in the mesh's stream and one table of
  records with the atlases packed into a few pages by B1. Pieces drawn in batches later need the second.

### F-182: What lights what in the game: the sky light lights no static piece; the lightmaps hold the static lights
**Fixed** (B2, 27 November 2026: the Game look leaves the sky light, the static lights and the glowing pieces' lights
off the lightmapped pieces. Found 27 November 2026, B0; read offline from the install's 96 maps, the RefShaderCache's ENV_ForestGround static
mesh shaders and Engine.upk's class defaults; seen against track H's game shots of URB_Bar).
- **A lightmapped piece** is drawn by the `FDirectionalLightMapTexturePolicy` base pass: diffuse x (lightmap + sky
  + ambient) + glow, the lightmap colour x scale0 x dot(directions x scale1, saturate(N . b_i)^2) (F-181); the sky
  term (the `SkyLight` variants) is ((1 + d) / 2)^2 x `UpperSkyColor` + ((1 - d) / 2)^2 x `LowerSkyColor`, times
  `AmbientColorAndSkyFactor.w`, d the normal against the sky's direction; the ambient is
  `AmbientColorAndSkyFactor.rgb`. Then a live pass for each light it takes that is not in its lightmap.
- **The sky light** (`SkyLightComponent`) saves `LightingChannels` of `Gameplay_1` alone on 67 maps and none at all on
  2 (TempleShip, URB_PierA_Asian); no static piece is on `Gameplay_1` (on URB_Bar 280 save `Static`, 4 `Dynamic`,
  795 none). So it lights no static piece, lightmapped or not, and no lightmap names it. The editor's Game look lights
  every piece with it (the hemisphere light); the spike left it off the lightmapped pieces, which took URB_Bar's
  frames from 5.4 to 1.8 L off the game's (a kitchen with no lamp is dark in the game).
- **The sun or moon** (`DominantDirectionalLightComponent`, 93 maps) is in no lightmap and is drawn live
  (`TLightPixelShader...FSignedDistanceFieldShadowTexturePolicy`) with the piece's G8 distance-field shadow map
  (79,140 pieces; F-180).
- **Static point and spot lights** are in the lightmaps (5,769 point and 1,686 spot lights named by a lightmap), and
  a lightmapped piece takes them from nowhere else. A few lights are live: toggleable ones with shadow maps, and
  lights on channels of their own (`Gameplay_1`, `Unnamed_1` to `_6`).
- **The lights Lightmass made for glowing pieces** (`GeneratedMeshAreaLight`, 22,008 spot lights, `LAC_USER_SELECTED`,
  the default channels) are in no lightmap, no shadow map and no piece's `IrrelevantLights`. Whether the game draws
  them live on static pieces is not settled offline; the spike leaves them off the lightmapped pieces (the glow they
  stand for is in the lightmaps), which agreed with the game's shots.
- **A piece with no lightmap** (5,533 of 113,579; 4,392 drawn and taking lights): `XComLevelActor` 2,506,
  `XComInteractiveLevelActor` 658, `XComDestructibleActor` 448, the alien pods 906, cover seeds 351, level volumes
  325. It is drawn by the `FNoLightMapPolicy` base pass (the sky term where its channels meet a sky light's, the
  ambient, glow) and a live pass for each light that reaches it and that its `IrrelevantLights` doesn't name
  (`TLightPixelShader` for point, spot and directional lights, with no static shadow, a shadow texture or a distance
  field); 1,529 of them have a sun shadow map. The 917 with a light environment (the pods' among them) take its
  composite light instead (`FSHLightLightMapPolicy`, `FDirectionalLightLightMapPolicy`). 786 take no lights at all.
  No `FDirectionalVertexLightMapPolicy` is compiled for static meshes, so the 5 vertex lightmaps (CLrgScout_Stonewall,
  TempleShip) are not drawn as such.

### F-181: The game weights the three direction values by their squared cosines; summed they give three times its light
**Verified** (27 November 2026, B0; offline, against the game's own shots of URB_Bar from track H's game run;
evidence research/evidence/baked-light-survey-2026-11-27.json).
- **The shader.** In ENV_ForestGround's lightmap base pass (both sky variants) the three values of the directions
  atlas, times `LightMapScale[1]`, are dotted with saturate(N . b_i)^2 for UE3's basis b_i (lightmap_encode.BASIS)
  and the material's tangent-space normal N, then multiplied by the colour atlas times `LightMapScale[0]`. The basis
  is orthonormal, so the three weights sum to one for any normal, a third each for a flat one.
  `relight.flat_light` sums the three values: three times the game's light.
- **One piece worked both ways** (`audit_baked_light.py scale`): URB_Bar's bar floor
  (`XComLevelActor_302.StaticMeshComponent_7`, 73,495 texels, 98% facing up): flat light median 0.114 and brightest
  0.98 the game's way, 0.342 and 2.95 summed. The codec's model (lightmap_encode, fitted to UDK Lightmass) stores 1.155
  in each direction for a light straight over a texel: 1.155 of its brightness the game's way, against 1.0 from UE3's
  live pass for the same light, and 3.46 summed. The colour scale is 1 on every piece read; the direction scales
  vary by piece and direction (1 to 2.4 on the floor).
- **Against the game.** The three track H cameras of URB_Bar drawn with the spike both ways, scored against the
  game's shots (likeness.py's score): weighted as the shader does, mean dE 4.39, L 1.8 (the lights live: 7.38, 5.59);
  summed, 10.95 and 8.41, every shot 7.7 to 8.9 L too light.
- **What follows.** B2 draws the shader's formula with the stored scales as they are. B1's factor between the live
  lights and the baked ones is worked out against the game's weighting, not flat_light's. The relight compares
  flat_light with flat_light, so its results stand.

### F-180: The baked light as the game stores it: DXT1 atlases read through sRGB, on 95% of the pieces
**Fixed** (B1, 27 November 2026: export 44 carries each piece's lightmap and sun shadow map. Found 27 November 2026, B0; `tools/upk/audit_baked_light.py survey` over the 96 maps of the configured install's
records, 68 s; evidence research/evidence/baked-light-survey-2026-11-27.json). B1 exports them.
- **Pieces.** 113,579 static mesh components on the persistent levels: 108,041 (95%) with a directional lightmap
  texture, 5 with a vertex lightmap (CLrgScout_Stonewall 1, TempleShip 4), 5,533 with none (F-182); 79,140 with a sun
  shadow map. Each map 81% lightmapped or more (median 96%). Read through `lighting_records.component_record` and
  `shadowmaps.shadow_maps`; none failed to read.
- **The record.** Enemy Within's has three slots: the colour (`NormalizedAverageColor`, scale 1, 1, 1), the
  directions (`DirectionalMaxComponent`, a scale for each basis direction) and a third that names no texture (scale
  2). Then the UV scale and bias into the atlas, from the mesh's `LightMapCoordinateIndex` channel, which each mesh's
  glTF already holds.
- **The atlases.** 13,228, every one `PF_DXT1`, from 4 by 4 to 1,024 by 1,024; most serve one piece (URB_Bar: 98 of
  180). None saves `SRGB`: they take the class default, true (Engine.upk's `Default__Texture`; `LightMapTexture2D`
  has no script class, so no default of its own), and the GPU reads them through sRGB. The baker reads them to the
  power 2.2: the sRGB curve gives 0.99 of that on the bar floor. Their bytes: 1.27 GB on the GPU with mips over the
  96 maps (642 MB on disk), 0.7 to 18.3 MB a map (median 13.7).
- **The sun's shadow maps.** 5,391 `PF_G8` textures, each saving `SRGB` false but 25; 11.6 MB a map (median), at
  most 17.3.
### F-177: Every sun shadow map of URB_Bar traced from nothing takes about 25 seconds on the Build's workers
**Accepted** (27 November 2026, the game-likeness plan's stage T-S0, the gate for its baker T-S4; measured offline on
a 32-thread computer with `tools/upk/audit_suns.py trace`, evidence in
[sun-audit-2026-11-27.json](evidence/sun-audit-2026-11-27.json) `trace`).
- **Method.** The baker's own code, as it would run in a Build with baking: every distance-field shadow map of the
  map's dominant light that `shadowmaps.dominant_receivers` finds, each a job of `shadowmaps.fresh_shadow_map` (the
  piece's lightmap UV rasterised at 4 by 4 sub-samples a texel, one Embree ray each toward the light, then the signed
  distance field and its 2-texel padding), queued on `relight.run_jobs` with the relight's own worker start (the map
  opened, the scenes before and after an edit built with the relight's defaults). Timed from the queue handed over
  to the last result, the workers' start included.
- **Counts.** 627 components with a shadow map of the moon, in 53 atlases; 5.75 million texels in their rectangles,
  4.78 million written (covered and padding), 67.5 million rays.
- **Times.** 16 workers (`relight.default_jobs` here, what a Build uses): 25.3 s and 23.9 s (an earlier try 27.0 s);
  the jobs' own seconds sum to about 300 s, the slowest job 9.6 s; a worker's peak memory 1.6 GB. One process:
  125.6 s. The two scenes a worker builds first take 1.5 s.
- **Left out by the baker's reader.** 81 components of the debris volume (`XComDebrisStaticMeshComponent`, under
  `XComLevelVolume_4`) hold shadow maps of the moon, 72,900 texels (1.3%); `lightmap_fields.component_fields`
  refuses their class, so `dominant_receivers` passes them over. At the same rate they would add under half a
  second. A whole-map pass would have to take them too, or leave their old shadows.
- **The lighting samples' marks write back.** `lighting_records.light_volume` gives each of the Level's lighting
  samples with its place; `mark_edits` makes the fixed-size edits for `package_edit.write_edited`. On URB_Bar all
  1,743 marks (222 set) were flipped in a scratch copy (two blocks re-encoded, 0.75 s), read back flipped with every
  other field kept, then written back: the logical bytes after the summary came out as the map's.
- **Not in the time.** The light's own shadow map of the level (12,804 depths on Bar, F-176) and the samples' marks
  (1,743 rays) are each a few thousand rays more.

### F-176: The dominant light's own shadow map of the level, and the light writer on its component
**Fixed** (27 November 2026: `native_lights.props_start` skips the counted array of depths on a dominant light's
component, as the viewer's reader does; set_property writes Brightness on URB_Bar's sun from it, the depths and GUIDs
kept, test_native_lights.py. Found 27 November 2026, T-S0; read offline from the install, `tools/upk/audit_suns.py level-map` and
`write-back`, evidence in [sun-audit-2026-11-27.json](evidence/sun-audit-2026-11-27.json); nothing played).
- **Layout.** A cooked `DominantDirectionalLightComponent` saves, ahead of its NetIndex and TemplateOwnerClass, a
  counted array of 16-bit depths (`DominantLightShadowMap`), then its tagged properties, the first of them
  `DominantLightShadowInfo` (struct `DominantShadowInfo`): `WorldToLight` and `LightToWorld` (matrices, each row saved
  W first as `native_lights.parent_to_world` writes them; the two are inverses), `LightSpaceImportanceBounds` (a box in
  light space) and `ShadowMapSizeX`, `ShadowMapSizeY`, whose product is the array's count. No native data follows the
  properties. `lighting_records.dominant_shadow_map` reads it, bounded.
- **What the depths are.** Light-space z is the light's direction. The grid runs in rows of X, Y down the rows, each
  texel the depth of the first surface from the box's near face, as a fraction 0 to 65535 of the box's depth. On
  URB_Bar (132 by 97, about 50 units a texel, the box 6,607 by 4,887 by 2,782 units) a ray from each texel's centre
  through the map's geometry lands within 25 units of the stored depth on 92% of the texels and within 100 on 96.5%
  (correlation 0.975; the stored ones lie 5.9 units deeper at the median); transposed or flipped, the grid does not
  fit (correlation under 0.35). Across the install: 93 of the 94 dominant lights have one (EWI_HQAssault_MP's is
  empty), from 6 by 5 texels (LAbductor_FarmOutskirts, a 636 by 531 unit box) to 391 by 492 (URB_HighwayBridge), at
  25 to 106 units a texel.
- **The light writer.** `native_lights.props_start` (props.props_start) takes the component's properties to start
  4 bytes in, inside the depth array, and `set_property` from there is refused ("bad property name at 4"). From the
  start past the array (where the viewer's Package reads, `LEADING_SHADOW_MAP`), `set_property` wrote Brightness
  2.5 and LightColor (255, 139, 45) in place and added `bCastCompositeShadow`, and `native_copy.set_pose` wrote the
  actor's Rotation; read back from the written map: every value as written, the GUIDs and the depth array kept.
- **Fixed** before T-S2 writes the light: the Build's start skips the array, as the viewer's reader does.

### F-175: The sun, the sky and the time of day across the install's 97 base maps
**Accepted** (27 November 2026, T-S0; read offline from the install, `tools/upk/audit_suns.py maps`, every base map
of the map records the editor lists, evidence in [sun-audit-2026-11-27.json](evidence/sun-audit-2026-11-27.json)
`maps`; the sun plan's table of 13 November read again with a tool of its own).
- **The light.** 94 maps have one dominant directional light, none has two; 3 have none (AlienBase02, CB2_MP_Blank,
  Command1). Read by its colour (`audit_suns.kind_of`): 50 blue moons (the commonest, 66, 69, 136 at 1.1 and 81
  degrees up, on 18 maps; others 40, 46, 129 and darker; 16 to 81 degrees), 10 dim lights (no channel past 159 once
  times the brightness: 123, 94, 72 at 0.4 on three terror maps and URB_MilitaryAmmo, two more terror maps,
  CLrgScout_City, DLC1_2_CnfndLight, DLC2_3_Furies' faint white sun, AlienBase01's red light straight down), 16 day
  suns (255, 250, 180 on 7 maps; 18 to 56 degrees outdoors, the EW HQ assault maps' 69 and 75; URB_HighwayFallen's
  dark brown at 5 and the Temple Ship's at 6 read as day too), 15 low suns (255, 139, 45 on 5 maps, 16 degrees on 4
  of them; the roof-top and truck-stop maps' 146, 78, 42 at 4 to 5; a nuked city's red glow) and 3 sunsets (11 to
  12 degrees). 12 maps have a plain directional light, 10 of them beside the dominant one (CB2_MP_Blank and Command1
  have only that).
- **The records.** The `TimeOfDay` of the records naming these maps: Night 117, Day 67, None 5 records; by map, Night
  only on 58, Day only on 32, both on 2 (URB_Boulevard, URB_FastFood_EWI, each with a moon), None on 5. Beside those
  two, five maps' light reads otherwise than their records: a moon on CSmallScout_Badlands (Day), a low sun on
  CSmallScout_NukedCity and DEMO_SonOfFacemelt and a day sun on URB_HighwayFallen (Night), DLC2_3_Furies dim (Day).
  The records are the game's own word; the reading is by colour only.
- **The sky.** 70 maps have a sky light, 27 none (most of Enemy Within's maps). 93 have a sky dome, a piece whose
  mesh is `Skybox.Meshes.SkyDome` or kin, often two; their materials: NightSky 44, DuskSky 18, Black 13,
  NightSky_Terror 12, NoonSky 10, and eight others once or twice. No dome: AlienBase01, AlienBase02, CB2_MP_Blank,
  EWI_HQAssault.
- **Fog and grade beside the light** (the curve's new columns). The height fog is on in 94 maps. Moons: the
  inscattering colour a dark blue (54, 60, 92 commonest), the opposite colour grey (68, 68, 68 on 30), density 0.01 to
  0.02 mostly; the grade's colorize often (1, 1, 1.2) and shadows (0, 0, -0.05). Low suns and sunsets: inscattering
  (79, 67, 80), opposite (56, 51, 80), colorize warmer (1.2, 1, 1). Day: inscattering a grey green (80, 92, 87),
  opposite grey, colorize (1, 1, 1) or (0.9, 1, 1.2). 23 maps have a post-process volume that sets the grade.
- **The lighting samples** for moving things: every map has them, 29 to 10,360 (URB_Bar 1,743, 222 marked as out of
  the dominant light).
### F-174: The editor's fog and grade sums give the game's colours, a see-through material fogged by its blend
**Verified** (EXP-98, 27 November 2026: the editor's Game look with the same members over URB_Bar's own, from the
game's three cameras, against the game's shots of the two Builds).
- Seen: with the red fog the frames' mean colours were (150, 32, 52) in the game and (155, 39, 64) in the editor on
  the first camera, the far quarter of the picture redder than the near by about 20 in both; with the green grade
  (27, 50, 25) and (32, 64, 30), the editor's a little brighter in both, as its light is without the fog (track B).
  So the fog (tools/viewer/web/atmosphere_shader.js, its colours through UE3's 2.2 power) and the grade
  (tools/viewer/web/post_grade.js, in gamma space as the game's colour LUT holds it) stand as written.
- Found besides, and fixed: the editor's unlit materials took no fog (a dark figure on Bar's car park stayed dark
  under the red), and the see-through ones took the fog's colour whatever their blend. Now an unlit material of the
  map's pieces has a fog patch of its own (lighting.js `withBasicFog`, put back on a cut-away clone), an additive one
  is only dimmed by the fog and a modulating one fades toward white (`FOG_ADDITIVE`, `FOG_MULTIPLY`), as the game
  fogs its additive and modulate materials; checked again on the same shot.
### F-173: A map's height fog and grade written on its WorldInfo by the Build show in the game
**Verified** (EXP-98, 27 November 2026: two quick Builds of URB_Bar played hidden in the lab copy, LWR 2.06).
- What: the game draws a map's fog from its WorldInfo's `XComHeightFog` (an XComHeightFogParameters) and its grade
  and bloom from `DefaultPostProcessSettings` (a PostProcessSettings), as the map saves them: only the members that
  differ from the class's defaults (F-168).
- Fix (the Build, stage C5a): tools/bake/native_world.py makes each struct again from the members the map saves, the
  project's members over them (in place, or added before the struct's closing None), a post-process member with its
  override flag on as the game's editor saves it; the members' kinds are the script packages' declarations
  (tools/viewer/atmosphere_defaults.json `kinds`).
- Seen: a thick red fog (density 0.6, height 600, falloff 1, both colours red) washed every view red, the far parts
  near flat red and the near ones showing through; a green grade (Scene_Colorize 0.6, 1.4, 0.6) tinted every view
  green, the map's blue lift gone. Both with LWR's patch level `patch_bar` streamed in: a streamed level's WorldInfo
  does not stand in for the map's.
- Seen besides: the grade tints the interface too (the game grades the whole frame).


### F-170: A made building's floor and building volumes are stretched copies of brushes that need not be boxes
**Verified** (found 24 November 2026: the BoatAbduction project's quick build of revision 26 in a hidden run on the
LWR v3 lab copy, with readbacks; the build's volumes read offline; every installed map's templates surveyed offline.
Fixed and verified the same day: a second hidden run of the fixed build, below).
- **Seen.** In a game played by hand, with the wheel on the boat's top stop, the cursor on some deck tiles cut the whole
  boat away to its hold (deck, cabins, crane and railings gone, the soldier drawn as a ghost) while the cursor stayed
  on the deck; tiles a little further on drew the boat whole. The hidden run had the same on the bow's deck.
- **The readbacks** (the game's console): on the cut tiles the cursor's and the `XComBuildingVisPOI`'s indoor info
  read no building (`CurrentBuildingVolume` None, lowest floor 0), `XComCutoutBox.m_bIsInside` False, the boat's
  building `XComBuildingVolume_27` set as `ObscuringBuildingVolume` and its `LastShownFloor` 1. On the whole tiles
  both infos read `XComBuildingVolume_27` on floor 2, `m_bIsInside` True and `LastShownFloor` 3. The cursor's
  `m_iRequestedFloor` (2) and `m_fBuildingCutdownHeight` (1152) were the same on both, so the floor-by-floor cutaway
  (`XGLevel.OnActorUpdateBuildingVisibilityForMouse`) was right; the cut is the cut-out box's: a building between the
  camera and the cursor's visibility point, when that point is in no building, is hidden down to its first floor. It
  showed only with the camera tilted as in play, not under the run's straight-down aiming camera.
- **Why the bow counts as outside.** The Build makes a building's floor volumes and its building volume by cloning
  one of the map's own and setting Location and DrawScale3D so the brush's bounds fill each box
  (`buildings.clone_volume`). `floor_template` takes the largest plain floor volume and `building_template` the first
  building whose floors show both entry shapes; neither asks for a box brush. On EWI_ChryssalidHive they are
  `XComFloorVolume_71`, whose brush is a five-sided prism (a triangle on a strip along one side, nine polygons), and
  `XComBuildingVolume_0`, with a notched brush (14 polygons). Stretched over the boat's boxes, each floor volume is a
  triangle with its point at the south side's middle (-3936, 1344), as wide as the box only from y 3264, and the
  building volume lacks the south-east corner (x -2749 to -1632, y 1344 to 2476). Every tile the run read falls
  inside or outside that triangle as its readback says. The game touches volumes by their brush; the editor and the
  Build's own rules (listings, cursor floors, the floor centres) use the box of the brush's bounds, so the listings
  and the floor stops were right while the indoor status was not.
- **What else it touches**: everything the game reads from touching a floor volume (units' indoor status and the
  pad's building reveal, the cut-out box) and from a building volume's own shape (`IsPointOutdoors` in the mouse
  pick, spawn points' indoor test). Map buildings edited in the Buildings view too: a stretched volume that is not a
  box is replaced by a clone of the same floor template (F-95).
- **How far.** Over the 143 installed map packages, 78 have the volumes to clone. On 25 the floor template is not a
  box (URB_Bar, URB_PoliceStation, URB_TruckStop and the Abductor maps among them); on 5 the building template is not
  (EWI_ChryssalidHive, URB_Trainyard, URB_IndustrialOffice, URB_GasStation_EWI, CSmallScout_Roadhouse). Every map with
  a template has a building volume whose brush is a box; three (DLC2_1_Portent, URB_CemeteryGrand, URB_Trainyard)
  have no floor volume of the kind cloned whose brush is.
- **Fix** ([buildings.py](../tools/bake/buildings.py)): the templates are taken among the volumes whose brush is a
  box (`box_brush`); where a map has none of the class, the clone takes the box model of another of its volumes and
  its brush component's saved convex collision (`BrushAggGeom`, which a map's brush components save beside the model
  and which still held the pointed hull), placed by that model's bounds (`box_source`, `shaped_component`). A map
  building's own volume stretched by an edit takes a box the same way. Tests read back made volumes on the hive and
  on URB_Trainyard (the borrowed box) and an edited hive building.
- **Verified** in a hidden run of the project rebuilt with the fix (revision 30: four floors, no cursor floors of its
  own, the boat back at y 1248 to 2784; out folder `<lab>\hidden-runs\f170-boat-fixed`): on 39 readings over deck
  tiles in both ends' old outside corners, their north halves and mid-deck, on the deck's wheel stop and the top
  one, the cursor's and the visibility point's indoor info named the boat's building and `m_bIsInside` was True;
  on the top stop `LastShownFloor` was 4 every time and the shots drew bow and stern whole; on the deck's stop it was
  2, the stern cabin cut down above the deck.

### F-169: Over a boat, the mouse puts the cursor in the hold under the deck's stop
**Verified gone** (24 November 2026, a user's report with two game shots; read from the decompiled scripts and the
build's files. 25 November 2026: with F-170 fixed and the project built again, a game played by hand no longer drops
the cursor into the hold, and no longer cuts the boat away). What was seen came from the boat's floor volumes and
building volume, which were not the shape the editor drew (F-170): part of the boat counted as outside its building,
for the mouse pick (`IsPointOutdoors`) as for the cut-out box. The pick rule below is as the scripts have it, but it
was not what made the cursor drop; nothing round the hull is needed (the blocker ring tried was taken out).
- **Seen.** A project's boat (EWI_ChryssalidHive's whale boat turned and moved, on water, one building of three
  floors over all of it: hold, deck and roof, its own cursor floors) in a game played by hand: with soldiers on the
  deck, the move path runs off the deck's edge and under it to a tile in the hold, as if through the walls and floor
  at certain angles. In an earlier shot the building was cut to its hold: deck, railings and cover
  boxes hidden. That shot isn't explained yet; it needs the wheel's bottom stop (`m_iRequestedFloor` 0, the cutdown
  then the hold volume's top), and only the wheel and a unit's selection set the stop.
- **The rule** (`XComTacticalHUD.GetMousePickActor`, F-135): along the mouse's ray, nearest first, it skips actors
  without the mouse interface (StaticMeshActor, KAsset), pieces with `bIgnoreFor3DCursorCollision`, and every hit
  whose normal is under 0.2 up (walls). The first hit left becomes the best, and wins at once if it is walkable and
  outside every building. A later hit replaces the best only when the best's cursor floor
  (`WorldZToCursorFloor`, zero-based like `m_iRequestedFloor`) is above the stop asked and the hit's is lower, or on
  the same floor when it is walkable and the best isn't. So a first hit lower than the stop asked is never
  replaced.
- **Why the boat shows it.** On a street map the ground round a building is walkable and outside it, so a pointer
  beside the building lands on the ground at once. Round the boat is water: nothing there takes the ray (the sea
  floor's planes lie at -147, under the hold's floor at -106). The ray beside the hull goes through the hull's side
  (skipped as a wall) and its first hit is the hold's floor, cursor floor 0, so it stays the best on the deck's stop.
  The same happens from anything above the deck's floor (the cabin roof, the crane): its next hit lower down may be
  the hold, past the hull. The hive's own boat has the same layout (read from its export, not played): its building's
  boxes hug the hull (x -6048 to -4512, y 2688 to 6816, the deck's floor from 304, the hold's -128 to 128), a walkable
  hold under the deck, water along both long sides (the grid's edge 192 past the west one), one tall dock piece on the
  east, and nothing round the hull that the mouse hits and nobody walks on. So the game's map should show the same.
- **What a map can't change**: the rule is the game's script (`XComTacticalHUD`), not the map's; a map changes only
  what the ray meets. Turning the hold floor's mouse flag off would also stop the mouse ordering anyone into it.
- **The build was right**: the deck's pieces are listed on the deck's floor; only the building's three cursor volumes
  stand over the boat (-194 to 190, 190 to 574, 574 to 1152), the map's own taken out.
- **Ways out, none tried**: something at about the deck's height round the hull that the mouse hits but nobody can
  walk on (the puddles' flags: walking and floor off, mouse on), inside the building's footprint so its cursor floor
  is the deck's, which catches the ray before it reaches the hold; or a compiler warning for a building whose
  walkable lower floor has no walkable ground round it.

### F-168: What the game's picture has that the editor's doesn't, and where the game's files hold it
**Open** (24 November 2026, research for a plan to draw the editor's view as the game shows it; read offline from
the install and the cache's 38 exported maps, with one existing game shot of base CSmallScout_DirtRoad beside the
editor's view of the same place; nothing played).
- **Side by side.** The game's Dirt Road landing zone is a dark blue-purple night with a warm pool round the fire,
  baked shadows, fog toward the edges and a gravel ground. The editor's default (neutral light) is an even daylight
  on a striped brown ground; its Map lighting mode has the hue but is flat, darker, and without the map lights'
  shadows.
- **Baked light.** On Dirt Road 1,036 of 1,573 mesh components have a texture lightmap (none a vertex one) and 537
  none; 94 pairs of 1024 by 1024 DXT1 atlases, a pair decoded in 0.1 s by the baker's readers
  (`lighting_records.component_record`, `lightmap_textures.top_mip_rgb`, `lightmap_encode.decode`). The export
  writes no lightmap record; each mesh's glTF already has the lightmap's UV channel.
- **The map's own look.** `WorldInfo` holds `XComHeightFog` (density, height, falloff, two colours) on 37 of the 38
  maps and `DefaultPostProcessSettings` with a colour grade (Scene_Colorize on 25 maps, Scene_Shadows on 27,
  MidTones, HighLights and Desaturation on a few), bloom (Bloom_Threshold on 13, Bloom_Scale on 7), depth of field
  and the fog of war's colours; 17 `PostProcessVolume`s on 11 maps change them by place. The export reads none of it.
  The shaders that apply them are in `GlobalShaderCache-PC-D3D-SM3.bin` (816 pixel shaders, among them
  `FUberPostProcessBlendPixelShader`, `FLUTBlenderPixelShader`, `FOneLayerFogPixelShader`,
  `FGammaCorrectionPixelShader`).
- **Materials.** 5,129 material records on 37 maps; 3,601 carry a normal map the page never draws. Mesh sections by
  blend: 24,550 masked, 22,973 opaque, 3,261 translucent (drawn as one fixed glass), 339 modulate (a fixed grey), 21
  additive. 390 blended-material warnings on 33 maps (F-167). In the RefShaderCache 22,367 of 64,104 pixel shaders
  name `DiffuseOverrideParameter`, the mark that ends a material's colour.
- **Not drawn at all.** 1,344 `DecalComponent`s on 30 of the 38 maps (each with render data after its properties,
  4 bytes to 67 KB, not read yet; KB-3 is the same gap); 46 sky dome pieces, exported and hidden; lens flares
  (markers only); beam, ribbon and trail emitters.
- **Effects.** The likeness guesses texture roles for 528 of 749 emitters whose material graph the cook stripped
  (the effects plan's count); the compiled shaders name them.
- **No shader sources.** The lab's UDK has no `.usf` files, so the formulas come from the compiled shaders.
- **The shader cache's layout** (read later the same day; the package opens in 4.3 s, 177 MB). One `ShaderCache`
  export: 9 zero bytes, a count, then 68,841 shader records, each its type (a name), its ID (16 bytes), a hash (20),
  a skip offset (the next record's file offset), a counted array of 16-bit words, two bytes (frequency, platform)
  and the counted bytecode; every one starts with a `vs_3_0` or `ps_3_0` token (32,051 pixel, 36,790 vertex; 131
  types). Then a count and 4,801 material shader maps, each keyed by a static parameter set (the base material's ID,
  its switches with value and override, component masks, normal parameters), then 845 and 64, a skip offset and a
  body: the shaders as (type, ID, type), the material's ID, its name as a string, and its uniform expressions (each
  pixel vector, scalar and texture with its parameter name). Walking both lists by skip offset takes 0.1 s and ends
  on the export's last byte. 4,245 distinct base materials; 537 maps have switches.
- **Which input is which.** A pixel shader's constant table names its registers (`PixelTexture2D_n`,
  `UniformPixelVector_n` by their place in the map's uniform expressions). Its texture coordinates are not the
  mesh's by number: with a texture lightmap `texcoord0` is the lightmap UV and the mesh's first UV is `texcoord1`;
  two UV channels can share one output, the second swapped. The paired vertex shader says which: the mesh's UV is
  input `TEXCOORD`, the vertex colour `COLOR1`, the lightmap UV `COLOR0` (scaled and offset by
  `LightmapCoordinateScaleBias`).
- **The colour's mark varies.** Over every shader, `DiffuseOverrideParameter` is scaled and added in 18,323,
  multiplied in 3,723 and used otherwise in 321; read more than once in 3,921 and behind a branch in about 1,970
  (mostly light passes); 9,684 pixel shaders have none. A normal, a glow, a cut-out and an opacity have no named
  constant. Counted by shader, 56 to 70% of the colour's code reads only UVs, vertex colours, the material's own
  values and 2D textures; the rest reads the camera vector, the face's side, the screen or object position or cube
  textures.
- **The game's lightmap formula** (ENV_ForestGround's lightmap-texture base pass): with N the material's normalized
  tangent-space normal, `b = saturate(dot(N, basis))` squared for the three directions (0, 0.8165, 0.5774),
  (-0.7071, -0.4082, 0.5774), (0.7071, -0.4082, 0.5774); light = the colour atlas times its scale, times the dot of
  (the direction atlas times its scale) with b; out = diffuse times light, plus glow, plus diffuse times the ambient
  colour.
- **The grade's formula** (the LUT blender of the global cache): subtract `Shadows` and clamp; times
  `InverseHighLights`; to the power `MidTones`; times one less `Desaturation` plus its luminance by
  `ScaledLuminanceWeights`; times `GammaColorScale` plus `GammaOverlayColor`; times `Colorize`; to the power of the
  gamma's inverse times 2.2. The fog's shaders are the engine's (`FOneLayerFogPixelShader`,
  `FFourLayerFogPixelShader`, `TExponentialHeightFogPixelShader`); `XComHeightFog`'s members are the exponential
  height fog's.
- **The look's structures.** `XComHeightFog` is a struct `XComHeightFogParameters`, `DefaultPostProcessSettings` and
  a volume's `Settings` a `PostProcessSettings`: nested tagged members, only those that differ from the class's
  defaults saved (CSmallScout_DirtRoad's fog saves four: no density, no height).
- **Decals are stored as triangles.** After a `DecalComponent`'s properties (URB_Bar: 38 decals, 456 bytes to 186
  KB): a count of receivers; for each, the receiving component, a counted array of 28-byte vertices (a position, a
  packed tangent, a packed normal, 8 more bytes) and a counted array of 16-bit indices, with more after.
- **A baked Build lights its own pieces.** In two baked Builds, the mesh components of the actors the Build added
  carry texture lightmaps (118 of 128 in one, all 29 read in the other).
- **Costs measured in the page** (CSmallScout_DirtRoad, 1,173 pieces): a frame 4.8 ms, 6.5 with the sun's shadow
  pass, 1,873 draw calls, 22 shader programs, the same at 2560 by 1440 as at 1024 by 722 (bound by draw calls).
  Every exported normal map switched on: 5.6 to 5.8 ms, and 187 MB more texture memory as decoded PNG. A map's
  textures as the page uploads them today against all its materials' textures as the game stores them (DXT):
  CSmallScout_DirtRoad 418 MB against 160, URB_Bar 690 against 246, URB_PoliceStation 767 against 280.

### F-167: The editor draws a blended ground material in one texture; the game mixes its layers by vertex colour
**Fixed** (found 24 November 2026, a user's question: a made ground in COverseer_TheBarrens's `RocksRiver_VertPaint`
drawn grey-brown in the editor and green in the game; read offline, not played. Fixed 27 November 2026 by the
game-likeness plan's track A, export 43: every material the slice can follow is drawn by its compiled shaders'
program, with the meshes' and pieces' vertex colours; the made ground now draws olive grass over mud). Was
KNOWN-BUGS.md KB-25.
- **The material.** `RocksRiver_VertPaint` is an instance of `GEN_MaterialParents.Master_Materials.ENV_ForestGround`
  with four colour textures: Rock (`Rock_B_DIFF`, grey-brown rock), Dirt (`chasm1_Dif`, grey), Leaves
  (`Grass_New_Dark_DIFF`, a dark grass) and Grass (`GroundForestMudPlateauDirt_DIFF`, brown mud). The cooked material
  keeps only its parameter nodes: the nodes that mix them are gone, as in every cooked material.
- **What the game draws.** The material's compiled base-pass pixel shader, in the install's
  `RefShaderCache-PC-D3D-SM3.upk` (the shader map named ENV_ForestGround with its Rock_DifNrm switch off, which this
  instance takes; disassembled with Windows' D3DCompiler_47), samples Dirt, Leaves, Grass and their normals, and not
  Rock. Its colour is Dirt, mixed toward Grass by saturate(2 × the vertex colour's red − Dirt's alpha), then toward
  Leaves by saturate(Leaves' alpha × the vertex colour's green); blue and alpha are unused. Its specular is that
  colour squared and half desaturated, times SpcColor_SpcValue's colour (22, 29, 9 on this instance), at power 55: a
  strong green-yellow sheen where a light catches it. The shader map's own list of uniform expressions names each
  sampler's texture parameter and each vector's.
- **The made piece.** The Build gives a made ground's vertices one colour, the one its donor's colours mostly paint by
  area (`ground.dominant_colour`). RocksVertPaint96x192 carries colours in its own mesh, which give B 0.98, G 0.89,
  R 0.93: 86% mud over the dirt, then 89% grass over that. Worked out on the textures, the game's mean colour is sRGB
  (86, 73, 43), olive grass with mud showing through.
- **What the editor draws.** One colour texture per material, picked by name: no render profile name matched, so
  `export.diffuse_parameter` took the first parameter whose texture is named _DIFF, Rock (mean sRGB 115, 103, 85), the
  one texture this shader never samples. The page draws no vertex colours, and reads `SpcColor_SpcGloss`, not
  `SpcColor_SpcValue`. Painted vertex colours of a placed piece (its component's LOD 0 override) are not exported.
- **How widespread.** In the cache's exports: 16 instances of ENV_ForestGround on 13 maps, and other masters with
  several colour layers: `VP_Terrain_Sharp`, `ENV_TerrainCliffKit`, `ENV_Terrain`, `VP_TwoDif_TwoNrm_Msk`,
  `VP_Asphalt_Blend`, `SnowGround_VPaint`, `Terrain_Blend_MAT`, and the BLDG_ masters' `Diffuse_Mod`. Every base
  material's ID is in the RefShaderCache (above), so the game's rule can be read for each from its compiled shader.
- **The survey (A-S0, 27 November 2026; `tools/upk/audit_shaders.py` over the cache's 37 exported maps, evidence
  `research/evidence/shader-audit-2026-11-27-a.json` and `-b.json`).** Pass a: 51,118 of the 51,206 mesh sections
  drawn (99.8%) match a shader map of the RefShaderCache exactly by their static parameter set (a permutation
  instance's base ID with its switches' values and override flags, else the root material's resource ID with none);
  40 more by the switches' values alone; no base material missing from the cache, Long War's packages' included.
  Pass b (the slice, `tools/viewer/shader_slice.py`): the colour of 48,582 sections (94.9%) translates (unlit
  materials by their glow); the rest stay as today: 1,620 sections nothing sliced (mostly decals and effects planes),
  395 an input not followed, 507 an unlit material whose glow did not slice. Ends found, by sections: colour 47,368,
  highlight 47,000 (its power 36,731), normal 46,232, cut-out 19,906, a glow that is not zero 16,035, opacity 1,507.
  The colour's mark is `mad` in 47,174 sections and `mul` in 603. Inputs read: UV 0 in 95,978 slices, the camera
  vector 102,219 (every highlight and normal), the vertex colour 19,547, the world position 22,251 (foliage sway,
  world-aligned masks), the world tangent frame 4,733 (reflections), UV 1 3,663. Most changed by section count:
  shipping containers (grey today, orange, blue and green tints), windows (grey today, dark tinted), snowy docks and
  ground (white where the vertex colour is), the forest grounds and RockPlateaus_Ground.
- **Fix (27 November 2026).** Made as planned below: the export writes each material's program (export 43) and the
  page draws it (scene_pieces.js `withProgram`, material_program.js), colour and highlight; the rest of a material
  (cut-out, glow, glass) as before until the plan's A5 to A7.
- **Planned (24 November).** Read each material's compiled pixel shader, take the part that makes its colour (and
  its specular), and draw that in the editor with the pieces' vertex colours.

### F-166: A lights clear takes out lights the editor only shows; channel-only ones stayed baked into the pieces
**Fixed** (24 November 2026, the same day: read offline for the clear-by-parts plan's survey, then a baked Build of
URB_SlaughterhouseA with its lights cleared, and its pieces relit with and without SpotLight_54 taken away; not
played).
- **What the maps have.** Of the placed point and spot lights on the exported maps, 2,856 are lights the editor edits
  and 6,046 are area lights the bake made for glowing pieces. The rest are lights it only shows: toggleable ones (lit
  live), 36 in no lightmap, one the map's Kismet names and 58 that light only their own channels, 39 of which are
  baked into pieces, on DEMO_SonOfFacemelt (18), DLC2_2_Deluge (18), Act1_IntroLevel (2) and URB_SlaughterhouseA (1).
- **What a clear of the lights does.** The page deletes the editable ones by records, which the bake relights (the
  relight gets the light edits' before and after states). The others the Build's clear_level takes out by class
  (`CLEAR_PARTS['lights']`), and nothing tells the relight: the 39 channel-only lights' light stays baked into the
  pieces that stay. An area light stays with its piece (it is the Pieces part's).
- **And the Build didn't relight at all** for a lights clear without light records (a project not made by the page's
  clear, whose editable lights the Build also takes by class): with no light edit it took the clear for a change of no
  light and kept the original lightmaps (`lightingUnchanged`).
- **Fix.** The Build hands the relight every enabled static light the clear took out (`native_copy.cleared_lights`;
  relight.py `--remove-light`, or `--remove-light-list` for more than a command line holds), which takes each away as a
  deleted light; and a clear of the lights is a change of the lighting in the Build (build.py `clears_lights`).
  Toggleable lights (lit live) and area lights (the Pieces part's) are not passed; a light the project adds is listed
  only when the map is written, after the clear, and stays.
- **Checked.** URB_SlaughterhouseA built baked with its lights cleared: the relight took all 139 baked lights away,
  SpotLight_54 among them (a channel-only spot baked into 237 pieces), and relit 588 pieces in 82 s. Six of its pieces
  nearest SpotLight_54 relit twice on that Build's grown map, once with every taken light away and once with all but
  SpotLight_54: the median flat light of XComDestructibleActor_65 0.040 against 0.066, XComDecoFracLevelActor_89
  0.076 against 0.090, the four others lit mostly by other lights within 1% (the light leaves the pieces it lit). Was
  KNOWN-BUGS.md KB-24, taken out with the fix.

### F-165: Eleven base maps' scripts act at moments of the battle, with no place and no name; a clear leaves them
**Verified** (28 November 2026, the fixes batch plan's C3, for the lines that only speak, played in
[EXP-102](experiments/EXP-102-clear-talk-and-exalt-abduction.md); set aside on 24 November 2026;
read offline from the install's 99 base maps: every sequence event of a class other than `SeqEvent_Touch`,
`SeqEvent_RemoteEvent`, `SeqEvent_LevelLoaded` and `SeqEvent_OnKismetDataSerialized`, and what two of them lead to
with [kismet_links.py](../tools/upk/kismet_links.py). None was played.)
- **Fixed by the talk rule** (F-245, 28 November 2026). A clear of the triggers now takes the map's own level by the
  same rule as a mission's: an event whose chain reaches nothing but talk and flow is switched off, whatever starts it
  (a moment of the battle, a name), and a sight point goes unless its remote events start more than talk. Over the
  install's base maps: the alien bases' closing line (`SeqEvent_OnMissionVictory` on AlienBase01 and AlienBase02) and
  the Temple Ship's turn line and ten named lines (`OnElderSpotted`, `OnSoldierDeath` and the others: 16 lines) are
  switched off; the Chryssalid Hive's and the Temple Ship's turn-by-turn scripts stay (they spawn, toggle and enable).
  216 of the 221 sight points still go; five stay (the Meld tutorial's three, whose events its mission's level hears,
  the hive's `SharkSpotted` and one on the Temple Ship; since F-285 these go too where the pieces are cleared as
  well). The research had counted six to stay: Act2_Pier_Asian's fires
  `AlienC_Spotted`, which no level loaded with it listens for, so it goes as before. The Build reads the plan from the
  install (`Build.talk_plan`) and hands it to the copy tool in the clear's mark (`native_copy.clear_level`'s `talk`).
  Seen in the game (EXP-102): a cleared AlienBase01 won says no closing line, after a quicksave and its load.
- **What the maps have.** Besides the scripts a place starts (F-159: touch volumes, sight points), a name starts
  (remote events: the landing intro, a breaking hologram, the multiplayer hides), the level's load starts (F-160) and
  a loaded save starts, a map's script can listen for events the game fires at a moment of the battle. 88 of the 99
  base maps have none. The eleven that do:

  | Map | Events | What they are |
  |---|---|---|
  | AlienBase01, AlienBase02 | `SeqEvent_OnMissionVictory` (1 each) | AlienBase01's leads straight to a narration action: the closing narration when the base is won |
  | EWI_ChryssalidHive | `SeqEvent_DynamicAlienSpawned`, `SeqEvent_OnAlienBeginTurn`, `SeqEvent_OnAlienEndingTurn`, `SeqEvent_OnPlayerBeginTurn` (2), `SeqEvent_OnPlayerLoadedFromSave` | The mission's own script, turn by turn |
  | TempleShip | `SeqEvent_DynamicAlienSpawned`, `SeqEvent_OnAlienBeginTurn`, `SeqEvent_OnAlienEndingTurn`, `SeqEvent_OnUnitKilled` | The mission's own script (24 `DynamicAlienSpawned` events between it and the hive) |
  | CBattleship_02 | `SeqEvent_OnPlayerEndingTurn` (1) | Not read |
  | DLC1_3_Gangplank | `SeqEvent_OnTacticalIntro` (1) | Not read |
  | URB_HighwayConstruction, URB_HighwayConstruction_EWI, Act1_IntroLevel | `SeqEvent_LevelStreamingComplete` (1 each) | Not read |
  | CSmallScout_DirtRoad | `SeqEvent_OnRevealPod` (1) | A hook, below |
  | Command1 (the HQ) | `SeqEvent_Console` (8), `SeqEvent_MissionControl` (6), `SeqEvent_OnStrategyRoomEntered` (3), `SeqEvent_OnStrategyRoomExited` (1) | The strategy game's, not a battle map's |
- **The pod-reveal hook is not the pod reveal.** The reveal (the camera, the aliens' scatter) is the game's, on every
  map. `SeqEvent_OnRevealPod` only tells a map's script that one happened. The one map that listens,
  CSmallScout_DirtRoad, writes the revealed unit into a variable named "Outsider" and fires the remote event
  `OnOutsiderRevealed`, which no event in that map listens for (whether a streamed level does was not read).
- **What a clear does.** The Build's clear takes the triggers and sight points out and switches off the events of the
  volumes it took (F-159); these events have no originator, so they stay on. A cleared alien base would still play
  its closing narration when the mission is won.
- **Left as it is** (24 November 2026: of these only the alien bases' closing narration looks worth taking out; the
  rest are left, and recorded here as a finding). The clear-by-parts plan had a sub-option, "Map specific scripts", that would switch every such event off
  (`bEnabled` false, as `native_copy.switch_off_events` does for a trigger's); it was taken out of the plan. If it is
  wanted later, it is a choice per event class or per map, not one switch: on the hive and the Temple Ship these
  events are the mission.

### F-164: A building's own cursor floors play as written; the camera's floor height lags a step across their edge
**Verified, the game's own rule for the lag** (23 November 2026, [EXP-96](experiments/EXP-96-building-cursor-floors.md)
runs 1 and 2; the decompiled scripts).
- **What was built**: a building of the project's with `cursorFloors` gets the cursor's floors of its own over its
  boxes ([made_cursors.py](../tools/bake/made_cursors.py)), in place of the map's there.
- **Seen**: over the building the mouse wheel stops once a floor, each stop's camera floor and cutdown height the
  building's volume's bottom and top (the reported boat: -108/276, 276/404, 404/596, 596/768, a fifth step staying on
  the top floor); the cutaway follows the stops. Off the building on a floor it lacks (URB_Bar's fourth, 594/768) and
  carried onto it without a step, the floor number stays, the cutdown becomes the building's top (352), and the next
  step down goes to the building's highest floor, then the one under it: nothing sticks, and a soldier is moved as
  before.
- **The lag**: carried across the building's edge without a step of the wheel, the cutdown height follows the new
  place's volume at once, but the camera's floor height (`m_fLogicalCameraFloorHeight`, the camera's and the mouse
  plane's height) keeps the last one (158 on the bar's floor 2, 594 on the building, -2 off it) until the next step.
  It is the game's script for any map whose cursor volumes differ from place to place:
  `XCom3DCursorMouseForCursorVolumes.CursorSnapToFloor` sets only the cutdown height; the camera's is set only in
  `AscendFloor` and `DescendFloor`. Left as the game has it.
- **A roof's box**: a roof slab whose body lies in the floor below's box (the boat's, 564 to 598, in the cabin's box,
  406 to 598) is listed on that floor (F-87) and drawn with it; the roof's floor box starts under the slab to cut it
  away with the roof. The guide says so.

### F-163: Long War's patch levels are mostly scripts that change the base map as it loads; a cleared map keeps them
**Read, not played** (23 November 2026: every `patch_*.upk` of an LWR install tallied by class, `patch_farm`'s
and `patch_hide_randomized_objects`' Kismet read with `tools/upk/kismet_links.py`, CSmallScout_Farm's export 40).
- **What the 90 patch levels hold**: 85 have rebuild volumes (409 in all), 80 a Kismet script run from a
  level-loaded event, 60 pieces of their own (845 `XComLevelActor`, 86 destructibles in 6), 54 point lights (240), 30
  ladders (81). The scripts find the base map's pieces by name (`SeqAct_GetActorByName`, 185), by class, archetype
  or layer (`SeqAct_GetActorsByFilter`, 110; `SeqAct_GetAllActors`, 125) or by a volume they touch
  (`SeqAct_GetActorsTouchingVolume`, 83, `…ByFilter`, 53), and remove them (`SeqAct_RemoveActor`, 111;
  `SeqAct_RemoveAllActors`, 64), resize or move them (`SeqAct_SetScale3D`, 131; `SeqAct_SetLocation`, 17), hide them
  (`SeqAct_ToggleHide`, 39), set their cover and sight blocking (`SeqAct_SetCover`, 43; `SeqAct_SetLOSBlocking`, 40)
  or rewrite their destruction (`SeqAct_AddDestructibleActorEvent`, 149). The rebuild volumes rework the tiles after.
- **`patch_farm`**: 13 point lights, 6 ladders, 8 rebuild volumes, and a script that takes every actor of archetype
  `PRE_PickupTruckFull_Arc1` (its destruction cleared and written anew, "Breaking the windows destroys the car"),
  removes one `XComInteractiveLevelActor` overlapping `XComRebuildWorldDataVolume_0` ("the alien door"; the volume
  reaches tiles x 42..48, y 24..30) and sets the Z scale of every ladder of `ARC_LadderWoodA_192` and
  `ARC_LadderMetalB_320` to 1.0001. Its volume 9 has a sphere of 1321.5: tiles x 2..29, y to 17, every level.
- **`patch_hide_randomized_objects`** (119 records): filters by archetype, class and layer for bombs, energy nodes
  and meld, branches on a Second Wave option (`SeqCond_SWOption`, index 29) and waits for the battle to run before it
  hides and moves them: decided per mission, so it has no one end state. Its 10 rebuild volumes stand in a column at
  world x -96, z 496 (on the farm's grid: x 23..26, y 48..69, levels 7 to 12).
- **So**: a patch level can't be folded into a built map in general, and the editor, which shows a patch's pieces,
  lights and spawn points, shows nothing of what its script does to the map's own pieces.
- **A cleared map** streamed its copy of the patch with the export's `objects` out (`mission_edits.py`; the farm's
  six ladders): the lights, the rebuild volumes and the script stayed, the script matching the new map's pieces by
  archetype, class and place (KNOWN-BUGS.md KB-23). **Fixed** the same day: a cleared map's records stream none of
  the map's patch levels (`mapsini.drop_patches`, the Build's `config_lines`), `patch_hide_randomized_objects`
  included: a cleared map is meant to be built on. Of the install's 187 records, 171 lose
  one or more (87 patch names), and none is left with a gap before a stream; 16 records stream no patch already, so
  a record without one is one the game plays. Checked offline; a cleared map's battle not played since.

### F-162: A carried diagonal cover mark lost in EXP-95: a meld container Long War placed beside it reworked its tile
**Explained: not the Build** (23 November 2026: EXP-95's quicksave read against the built map tile by tile, the run's
log, the meld mutator's source; [EXP-95](experiments/EXP-95-diagonal-marks.md)).
- **What**: of the two marks a copy of the scout's hull chunk carries, (51, 42, 0) held in the game and (53, 40, 0)
  did not: the soldier on it read no cover, and the save holds the tile worked out again (bit 0x2 of its static flags
  gone, no cover word, no cover location). Plain tiles round it changed too: (55, 37..39, 0..1) and (56, 39, 1).
- **Not the volumes**: a tile with a bit only a map's full build writes (an edge bit of its static flags, 0x800000 to
  0x4000000, or the diagonal flag) loses it when the battle reworks it, so such tiles show the reworked set exactly.
  Of 607 such tiles in the build, 61 were reworked; the volumes' boxes by F-150's rule (the base level's and those of
  the streamed patch levels `patch_farm` and `patch_hide_randomized_objects`, which `native_copy.rebuild_order` does
  not read) take all 61 bar (53, 40, 0), and none of the 546 kept. No shift or margin of the boxes takes (53, 40, 0)
  without taking one that kept its bit. The box-to-tile conversion is the game's own floor from WorldBounds' corner
  (`GetTileCoordinatesFromPosition`, 0x5D0730, read that day), as the Build has it.
- **The cause**: the log shows three rebuilds before the volumes', of 18, 18 and 23 tiles, and the same three when the
  save loads, each as an `XComMeldContainerActor` is applied. Long War's `XComMeldSpawnMutator` destroys the map's
  meld spawn points and puts new ones at random floor places, one to a section of the grid, keeping off only the
  landing zone and each other (`XComSpawnMutator.GetRandomLocations`); each container queues the tiles of its place
  ± 144 across and ± 64 up as it spawns. The save holds the three at tiles (38, 17, 5), (55, 39, 0) and (6, 31, 2);
  the second's box is x 53 to 56, y 37 to 40, levels 0 and 1: every reworked tile near the copy, (53, 40, 0) among
  them. The others match the save's two other clusters of reworked tiles.
- **So**: under Long War with meld on, a container placed at random next to any diagonal tile, a map's own or a
  project's, takes its cover for that mission. Nothing the Build writes can stop it; the guide's in-game limits say
  so. The plain game's containers stand at the map's own points.
- **Found on the way**: the streamed patch levels' volumes rework their tiles at every battle's start; a project's
  mark inside one loses its cover in every mission, and the Build doesn't read them (KNOWN-BUGS.md KB-22).

### F-161: A play under the project's own names met a map pack of the same map
**Fixed** (22 November 2026, offline: `test_play_names`, a real intro copy renamed and read back; not played yet).
Reported by a player (relayed): with the same map installed in the game through a map pack, the project could not
be played from the editor. Play in game installed the build under the names the Build gave it, the project's own,
and so does a pack made from the project:
- **A drop-in pack** (LWR 3's: a folder of CookedPCConsole with the maps and a card). The game finds a package by its
  file name in any folder of CookedPCConsole, so each of the map's packages was there twice, and which one loads is
  the engine's pick. Long War merges a pack's lines into the map list by DisplayName (`LWRMergeInto`, read from
  beta 15's code: a line whose display name the list has replaces that entry when its Name or bInRotation differs):
  the pack's line, of the same display name, took the place of the play's record, out of rotation as it is.
- **A pack installed the classic way** (Install.cmd, for plain Enemy Within and LWR 2): records of the map's name in
  DefaultMaps.ini and the files in CookedPCConsole itself, none of them the editor's, so the install step refused the
  play ("didn't put it there", "neither the editor nor patchtool wrote").
- **Fix.** A play installs every package of the build under its name with a play suffix,
  [play_names.py](../tools/viewer/play_names.py): `_Play`, or `_Play2` and on when any of the names is in the
  install (a file anywhere under CookedPCConsole, a map name of DefaultMaps.ini, the editor's ledgers). A package's
  name is its file's (the map, its patch and its copies name none of each other: their name tables were read), so
  each is copied as it is; the intro copies' Switch Strings, which pick the landing by the map's exact name, get the
  play's name (`intro_copy.make` with the map's name as the base). The record is the Build's line under the play's
  name, its display name starting with it; landing zones and the drop-in exclusion name it too. Every file of a build
  is a map package: since 22 November 2026 no build ships a texture cache, and a package from before that has one is
  refused until it is built again.
- **Left to see in the game**: a play beside a pack of the same map loads the play's map and lands as the build does.

### F-160: A map's background sound is one level-loaded sound with no target; another map's bed can be brought
**Verified: the editor sets it** (22 November 2026: offline, and in the game in
[EXP-94](experiments/EXP-94-background-sound-and-clear.md): the forest bed brought into a cleared Bar plays across the
map at 0.60 and again after a load; set to none, the map loads and plays no bed).
Found reading the install's maps' Kismet for the triggers investigation (the reference branch `editor-triggers`,
its `kismet_chains.py` and triggers audit, read over 97 base maps and 134 streamed packages).
- **What the maps have.** 88 of the 97 base maps start exactly one sound from a `SeqEvent_LevelLoaded`, through a
  `SeqAct_PlaySound` with no variable linked (so it plays for the player, not at a place), and nothing stops it.
  26 cues over the install, each in one of the game's sound packages that the map holds as forced exports
  (`SoundAmbience-NorthAmerica.ForestAmbienceCue`: a `SoundCue`, a `SoundNodeLooping`, a `SoundNodeWave`). 32 set a
  fade-in, 3 a volume. The alien bases, the battleships, the Temple Ship and three others have none. On a few maps
  the same event also starts a Matinee or sets a material parameter, which stays.
- **Read by** [background_sound.py](../tools/viewer/background_sound.py) (export 39); the beds the editor offers are
  [background_sounds.json](../tools/viewer/background_sounds.json), each with the base map that plays it and a label
  (checked against every map it names: `test_background_sound`).
- **Another map's bed.** A cue is an asset (under its own package, not the level), so it is brought as one:
  `transplant.closure` with `assets` takes the cue, follows its references and reuses what the map holds by path.
  Bar given DeepWoods' forest: 3 objects, 557 KB; the level-loaded `SeqAct_PlaySound`'s `PlaySound` (and
  `VolumeMultiplier`) written with the growing writer and read back (`native_sounds.background`,
  `test_transplant` `StagedBackgroundSound`). None is a `PlaySound` of 0: the action plays nothing.

### F-159: A cleared map kept its triggers, which still act
**Verified** (22 November 2026; offline: `test_clear_level` `ClearLevelTriggers`, a cleared Bar built and read back;
in the game in [EXP-94](experiments/EXP-94-background-sound-and-clear.md): the cleared Bar's two rat events read
`bEnabled` False and `TriggerCount` 0, and a quicksave loads). Found reading the install's maps' Kismet for
the triggers investigation (the reference branch `editor-triggers`).
- **What the maps have.** 551 touch volumes on 63 base maps (a `TriggerVolume` that is a touch event's
  Originator): 507 set animals' particle systems going (Bar's two set rats going), 22 play the narration
  `IntroUFOEntry` once for a soldier or SHIV, 15 make units wade by script, the rest switch a trigger or a lens
  flare. 43 water volumes on 7 maps: `XGLevel.InitWaterVolumes` collects every `TriggerVolume` that saves
  `bWaterVolume`, and a unit inside one wades. 221 sight points (`XComSquadVisiblePoint`): seen by a soldier, one
  plays its narration once and fires its remote event.
- **Cause.** `native_copy.CLEAR_KEEP` kept `TriggerVolume` and `XComSquadVisiblePoint`, and the page never showed
  them, so a clear left them all. The animals' triggers then did nothing (their emitters go), but a water volume
  still made units wade where the stream was, the UFO entry narration played on the empty field, and a sight point
  still spoke when seen.
- **Fix.** The Build's `clear_level` takes the level's trigger volumes and sight points out (`CLEAR_TRIGGERS`: off
  the level's list, their slots emptied) and switches off every `SeqEvent` whose Originator is a volume it took
  (`switch_off_events`: `bEnabled` false), unless the project says `clearKeepsTriggers` (the Clear map window's
  "Keep the map's triggers and scripts"). A cleared project saved before rebuilds with them taken out. Roadhouse
  cleared: its 13 listed volumes and its sight point out, the two events of its touch volumes off, every other
  sequence object byte for byte; kept, all 14 stay. The cleared Bar built: no trigger listed, its two rat events
  off.

### F-158: A baked copy of the map's own piece showed black where something stands on its source
**Verified** (22 November 2026: a user's report; read offline from the reported built map and the base map; the fix
checked offline the same day in the project rebuilt, and in the game in
[EXP-92](experiments/EXP-92-civilians-and-copy-patch.md): the floor south of the helipad lit, no patch).
- **Seen.** The same CLrgScout_City variant as F-157, a full Build with the bake: a black rectangle on the rubble
  floor south of the helipad, in the open, where nothing stands.
- **Read.** It lies on `XComLevelActor_768`, the Build's copy of the map's own floor `XComLevelActor_526`
  (`BLDG_Destroyed.MeshesFloors.MainFloorB`, about 1,830 by 3,940 units), placed unturned at (-192, 5664, 0) where
  its source is turned a quarter turn. 897 of its texels in x 1254 to 1848, y 4786 to 5094 are black (flat light
  under 0.05; the floor round them reads a median of 1.9). They are the texels that lie, on the source floor where
  it stands, at x 180 to 488, y 2124 to 2718, under a destroyed building's staircase
  (`DestroyedBuildingStaircaseC`) and debris piles, where the source's own bake is black (median 0.000): that part
  of the floor is buried. Two more such patches lie on the same copy by the map's east edge (x 2976 to 3068, y 4516
  to 4709; x 2752 to 3068, y 5672 to 5958), black on the source too; whether they show was not looked at. A render
  of the whole map's baked light from above shows no other black patch on a copy.
- **Cause.** `relight.py` lights a copy of one of the map's own pieces (`--native-copy`) as a change on its source's
  bake, and a texel buried at either place keeps the source's bake (`prepare_component`: buried where the source
  stands in the scene before the edit, or where the copy stands in the scene after). A texel buried at the source's
  place and open at the copy's keeps a black bake, so the copy shows the footprint of whatever stands on its source
  wherever that part of it lands in the open. Not the deleted UFO, and deleting the staircase in the project would
  not help (the scene before the edit keeps it). The build ran 0.6.0's `relight.py` (its hash in the build's
  manifest); main has the same rule.
- **The moon's shadow map** of such a copy has no such rule (`shadowmaps.relight_shadow_map` compares the source's
  view of the light with the copy's), so it was right already.
- **Fix** (22 November 2026, `relight.prepare_component`): only a texel buried where the copy stands keeps the
  source's bake. One buried only where the source stands is relit as the floor under a removed piece is: our light
  before comes out near zero there (its rays meet the back faces round it), as the source's bake is black, so the
  change gives it our light where the copy stands; the record counts it in `texels.opened`. On the bar, a ground slab
  copied 480 units east: its 1,857 texels buried where the source stands are lit about as the open slab round them
  (`test_native_copy` `CopyBuriedWhereItsSourceStands`, which the old rule fails). The reported project rebuilt
  with the bake: the copy's black texels in the three patches went from 897, 308 and 940 to 158, 0 and 140, the
  ones left all under what stands on the copy now (a fog pod, an AC unit, a cover chunk), and a render of the
  baked light from above shows the floor south of the helipad lit evenly.

### F-145: The game has no wall turned off the quarter turns, so no rule of its own for a turned wall's columns
**Verified: a turned wall's columns run along its own line** (21 November 2026, offline: the wall audit,
`research/evidence/frac-wall-audit.py`, over every map the install lists; in the game:
[EXP-90](experiments/EXP-90-free-form-pieces.md) run 1; the cause read from the built package and the exe copy the
same night, [frac-neighbours.md](native/frac-neighbours.md) section 2.3; the fix verified in EXP-90 run 2, 22 November).
- **What**: a made wall can now stand at any angle (the custom geometry improvements plan, stage 2), and its fracture
  columns are made by the rule measured on the game's walls (`frac_walls.columns`: a tile along the wall's longer world
  axis, a storey up, the wall's whole reach across). The plan asked first whether the game's own maps hold walls at a
  free angle whose columns show a rule for one.
- **Seen**: the audit read 644 placed fracturing walls (13,392 columns) and recorded each one's yaw: every one stands
  on a quarter turn; none is turned off them.
- **So**: the game gives no rule for a turned wall's columns; the measured rule is a guess for one. A game run decides
  (a wall at a free angle broken where it is hit: does it break there and nowhere else); until then a turned made wall
  builds with the measured rule.
- **The run** (EXP-90 check 3): a one-storey made wall 384 long at yaw 5461 (30 degrees), mitred to another at 120
  degrees. An HE grenade landed about 120 south-east of its start. Its first part, to about 160 along it and 120 to 140
  from the blast, stood; its middle, about 160 to 270 along it and 190 to 270 from the blast, broke; its corner part
  stood with the other wall. So it does not break where it is hit.
- **Likely cause, not checked** (the run's guess): `frac_walls.columns` cuts a wall into columns a tile wide along its
  longer world axis (x here) and gives each column the wall's whole reach across (y: about 190 units for this wall),
  so a column's box stands away from its own fragments, which lie along the slant.
- **The game's rule** (read from the exe copy: [frac-neighbours.md](native/frac-neighbours.md) section 2.3): the
  grenade's splash has a radius R of 288 and a filter box of the hit plus and minus R across and 128 up and down,
  kept 96 in from each side (plus and minus 192); the columns damaged are those whose boxes lie within R of the hit
  and meet that box; a damaged column breaks each fragment it lists whose box reaches into the filter box's heights.
  All of it in the world's frame.
- **C1 as built** (`XComDecoFracLevelActor_21` of the run's package, 13 fragments, 15 columns): columns at world x
  -1249.6 to -1249, -1249 to -1153, -1153 to -1057, -1057 to -961 and -961 to -901.5, each a storey (-193 to -1, -1 to
  191, 191 to 383), each listing the fragments whose world box overlaps its x and boxed across them. On a slant that
  spans much of the wall: the column at x -1057 to -961 lists fragments 1, 2, 5 and 8 to 12, from 99 to 396 along it,
  boxed y -1400 to -1232.
- **The blast** at (-1170.2, -1528.4, about 0): the filter square x -1362 to -978, y -1720 to -1336, heights -128 to
  128. The columns of the two lower storeys at x up to -961 meet it (their boxes 82 to 171 from the hit); those of the
  top storey lie over it, those past x -961 beside it. They break fragments 0 to 5 (the wall's two lower rows from its
  start to 322 along it), 8 (172 to 264 along, the top band's, starting at 123) and 10 and 11 (the corner's two lower
  rows, 310 to 395 along). Fragments 6 and 7 (the top band from the start to 172, starting at 148 and 149), 9 (264 to
  345, at 136) and 12 (334 to 396, at 150) start over the filter box's top and stand. Seen from above (the run's
  picture) that is the band standing to 172, gone from 172 to 264 and standing from 264: the run's reading of a middle
  gone and the part nearest the blast standing. The oblique picture shows the start's band standing over the hole
  broken under it. A hit between 4.6 under the pavement and 7.9 over it gives this; the run's matches.
- **So**: the part nearest the blast did break, under a top band that stood as the game's own walls' upper parts do
  (F-127). The turned wall's own fault is the columns on the world's axes: the column at x -1057 to -961 meets the
  blast's square while fragments 10 and 11, which it lists, lie 41 and 48 beyond it (about 300 from the hit). The same
  wall on yaw 0, the hit at the same place from its start, breaks fragments 0 to 5 and 8: 10 and 11 stand.
- **Fix** ([frac_walls.py](../tools/bake/frac_walls.py) `turned`, `turned_columns`): a made wall turned about the
  vertical off the quarter turns gets F0's rule in its own frame: a column a tile along its own line (counted from its
  fragments' lowest corner less one unit, a piece's own grid), a storey of the level's grid up, listing the fragments
  on that stretch, its box the world box round the stretch across them. A wall on a quarter turn, or tilted, keeps the
  rule on the world's axes, byte for byte. C1 at the run's blast now breaks fragments 0 to 5 and 8, as on yaw 0
  (`test_turned_walls.TurnedColumns`). The top band's look from above at the same blast is the game's rule and stays:
  a rerun reads the wall from the side, or under the band (fragments 10 and 11, the corner's lower rows, now stand).
- **Verified** (EXP-90 run 2, 22 November, the project built after the fix): an HE grenade landing at run 1's point
  (-1170.18, -1528.38) damaged the same two made walls. From above C1 looked as in run 1; from the outside, its corner
  part beside C2 stood its full height down to the pavement (fragments 10 and 11, broken in run 1), the wall was open
  to the ground from there to its start, and only the top band stood over that gap from the start to about 170 along.
  So it broke where hit and nowhere else.
- **Left**: a box round a slanting stretch reaches further than the stretch (a 96-long stretch of a 24-thick wall at 30
  degrees has a box 95 by 69), so a turned wall can still break a fragment further beyond a blast's square than a
  wall on a quarter turn (over hits round a 30-degree wall: as far as 174 against 100, in 78 of 696 hits more than
  100, where the columns on the world's axes did in 93; offline, by the decoded rule). Columns half a tile along
  would bring it to about 118; not made, as the game's walls all have columns a tile along. A turned floor's columns
  (slab_columns) are still cells of the world's grid.

### F-144: A made piece needs only its own moon shadow map; the donor's leftover drew nothing of its own
**Verified** (21 November 2026, [EXP-89](experiments/EXP-89-made-shadow-maps.md), lab copy, LWR).
- **What**: a made piece copied from an outdoor donor kept the donor's cloned moon shadow map, listed first, and the
  piece's own map was added after it, so 14 of the 16 made ground pieces of EXP-77's project listed two. Which one the
  game draws when a component lists two had never been looked at.
- **Seen**: the same project built twice, A listing both maps and B only the piece's own, opened in the game at one
  fixed top-down camera over a made patch with two made walls on it and over a row of made blocks. A and B look the
  same: each wall's shadow band runs across the patch and on over the map's own asphalt with no step at the patch's
  edges, and no made piece is darker or lighter in one than in the other (the pictures differ by 0.31 of 255 on
  average, on swaying trees, a truck's lit edge and edge shimmer, nothing on the made pieces).
- **Fix**: the copy no longer clones the donor's moon map (`native_copy.made_shadow_maps`, `frac_walls.set_shadow_refs`):
  each made piece lists one map, its own. A made-ground Build is 14 maps and 12.8 MB smaller and traces its fresh
  shadow maps in 1.4 s instead of 45.7 s summed. Whether A drew the leftover is not settled (both pictures look right
  at night); B draws the piece's own map, the only one it lists.

### F-267: In a Build without baking, a made piece's one even light comes from the piece nearest its box, deleted ones too, and may leave out the sun
**Open** (29 November 2026: a quick Build by 0.8.1 of a project on LAbductor_FarmOutskirts that deletes 887 of the
map's pieces, the landed UFO among them, and lays a made ground patch of 118 by 60 tiles in VP_Asphalt_Blend; a
picture from the game against the editor's of the same place, read offline from the Build's work folder and the
game's packages).
- **Seen.** In the game the patch is an even olive green, mean sRGB (46, 54, 30) on four parts of the picture, with no
  sun shadow on it; in the editor's Game look the same ground is sunlit brown, (71, 66, 36), the trees' shadows on it.
- **What the Build did.** `native-copy.log`: the patch's lightmap is "one even light, from XComFracLevelActor_28", and
  its record (`generatedWalls`) says `light: even, 1.0821`, `shadowMap: irrelevant`. That piece is
  AbductorRailings.Meshes.AbductorRailing01_FRACTURED, a railing inside the original UFO (its editor layer UFO), which
  the project deletes; the Build hides deleted pieces, so `frac_walls.even_light` still finds it, the lit piece nearest
  the patch's centre (within its 1,500 units). The texel it took holds the light of the UFO's lamps (PointLight_126,
  colour 0.77, 1, 0.53, 214 units off; PointLight_124, 0.65, 1, 0.71 at brightness 1.5): stored colour (201, 255,
  170), directional values (0.446, 0.589, 0.589), so a flat surface gets linear (0.96, 1.62, 0.67), green 1.7 times
  red. The railing has no shadow map of the map's sun (it stands inside), so `piece_shadow` gave none and the sun went
  on the patch's IrrelevantLights.
- **The colour accounted for.** The material's dirt layer (dirtPile_DIF, mean sRGB 49, 41, 32; the patch's vertex
  colour white, as the editor draws it) times that light gives sRGB (48, 51, 27) before the map's fog and grade,
  against (46, 54, 30) seen. Neither the material's layers (asphalt grey, dirt brown: no green texture) nor the vertex
  colours make the difference; the light does. The donor piece's own bake (URB_HighwayConstruction_EWI, a night map)
  plays no part: the made piece points at the even texel only.
- **Fix to make.** `even_light` to skip the pieces the Build hides (the spec's deletes and moves), and for a made
  piece outdoors to take its light from a lit piece that has the sun's shadow map, so the sun lights it as it lights
  the ground beside it; a patch this large may need more than one texel (one light for 7,000 tiles' worth of ground
  can't follow the map's light across it). Not decided.
- **Known bug** KB-41.

### F-268: In a baked Build, the staged donors of made pieces with another map's look shadowed whatever was lit from nothing
**Fixed** (29 November 2026: a baked Build by 0.8.1 of a project on LAbductor_FarmOutskirts with a made ground patch,
made walls in CSmallScout_Roadhouse's look and made slabs in URB_CommercialRestaurant's and Act2_Pier's; pictures
from the game, read offline from the built map and its exported light; not seen in the game since).
- **Seen.** Dark, hard-edged shapes on open ground in the game where nothing stands: a square of about 8 by 8 tiles
  in a field, an L and a bar in a corn field. The editor draws the same ground plain (it lights a made piece live).
- **What the Build did.** The shapes are in the made ground patch's own sun shadow map (the relight lights a made
  piece from nothing, `--fresh-copy`, in the scene after the edit). A ray from them toward the Build's sun meets
  XComFracLevelActor_79 (Act2_Pier's `URBPierAOfficeRoof_FRACTURED`, 237 units up), XComFracLevelActor_81
  (`URBComRestBalconyLow_FRACTURED`) and XComFracLevelActor_80 (`RHWalInteriorA_FRACTURED`): the made pieces'
  donors, which transplant.py stages in the map where they stood in their own, in no level's actor list, so the game
  never spawns them. The relight's scenes took every mesh component Lightmass lit (`shadows.is_caster` reads
  properties, not the list), dropped the deletes by name and ignored the staged sources of foreign copies alone:
  a made piece's staged donor is no `--foreign-copy`'s source, so it stayed in both scenes. The map's own receivers,
  relit as a change, came out right (the donor in both scenes adds nothing); everything lit from nothing (made
  pieces, copies of other maps' pieces, the whole-map shadow maps a turned sun redraws) took its shadows.
  `sun_bake.listed_scene` already kept to the listed pieces.
- **Fix.** `relight.unlisted_casters`: every caster the level does not list is left out of both scenes, but the pieces
  the edit removes (they are out of the list too, and the scene before keeps them, so their shadows leave the original
  bake). Rebuilt with it, the patch's sun shadow map has the building's, the corn's, the trees' and a rock plateau's
  shadows and none of the three shapes; the light stage wrote 447 lightmaps against 452 (the staged pieces no longer
  relit). Test: test_transplant's staged column is left out, and kept when removed.

### F-269: A made wall whose look's donor saves no FragmentBoundsMinZ stops the Build
**Verified** (29 November 2026: a quick Build by 0.8.1 of a project on LAbductor_FarmOutskirts with eleven made walls,
the outside ones in `RHWallStoreInteriorA_FRACTURED`, the inside ones in `RHWallEast_FRACTURED`, both of
CSmallScout_Roadhouse; read from the Build's `native-copy.log`. Fixed the same day, KB-42 out; seen in a hidden run on
a quick Build with the fix: a 576-unit wall in the look with a doorway stood and was drawn whole, its doorway open).
- **Seen.** The Build fails in `native_copy.py`: `ValueError: TheWorld.PersistentLevel.XComFracLevelActor_80.
  FracturedStaticMeshComponent_30 saves no FragmentBoundsMinZ[0]`, from `frac_walls.add_walls` through
  `component_data`. XComFracLevelActor_80 is the staged donor of the first look (the transplant log: the roadhouse's
  XComFracLevelActor_5). The editor had drawn every wall, and the compiler reported no error and no warning of it.
- **What the Build does.** For a fracturing donor, `component_data` writes `StaticMesh[0]`, `FragmentBoundsMinZ[0]`,
  `FragmentBoundsMaxZ[0]` and `NumResourceIndices[0]` over the donor component's saved values, and raises when one
  is not saved. Only a plain piece's missing `StaticMesh` is written anew. This donor's component saves no
  `FragmentBoundsMinZ` (its class default stands), so the made wall can't be written on it.
- **Checked.** With the outside walls changed to `RHWallWest_FRACTUREDB` (the roadhouse's XComFracLevelActor_24) and
  nothing else, the same project builds, quick and baked; `RHWalInteriorA_FRACTURED` had built before. How many of
  the catalogue's 344 wall looks have such a donor is not counted.
- **To do** (then). Write the tag where the donor saves none, as `StaticMesh` is written for a plain piece (the three
  values are the made mesh's own, so no value of the donor's is needed); until then, the looks listing or the
  compiler should say which looks the Build can't make.
- **Why it saves none.** The donor's `FragmentBoundsMinZ` is 0.0, the default, which the cooker leaves out
  (`FragmentBoundsMaxZ` 272 and `NumResourceIndices` 1,410 are saved). Any donor whose wall starts at its own origin
  is the same; how many of the catalogue's looks is not counted, and needs no count now.
- **Fix.** `frac_walls.component_data` writes each of `StaticMesh`, `FragmentBoundsMinZ`, `FragmentBoundsMaxZ` and
  `NumResourceIndices` that the donor's component saves none of as a tagged property at the properties' start (an
  object, two floats, an int), as it wrote a plain piece's missing mesh; a donor that saves them is written over in
  place as before. Test: `DonorWithUnsavedBounds` in test_frac_walls (the roadhouse's store wall staged on URB_Bar
  as a made wall with a doorway: its component saves the made mesh's index count and its lowest and highest world
  heights), which failed before. A quick Build of a cleared LSmallScout_River with a 1,152-unit made wall in the look
  built (77 fragments, 24 columns); a cleared LAbductor_FarmOutskirts with a 576-unit one was played (above).

### F-270: A copy of a piece that collides with nothing closed its tiles to movement until its flags were set off
**Verified** (29 November 2026: two hidden runs in the lab copy, Long War 2.x, on baked Builds by 0.8.1 of a project on
LAbductor_FarmOutskirts with 88 copies of the map's own `CornField.Meshes.CornField` scenery, an XComLevelActor the
map uses outside its play area. Cause read the same day from a tactical save; the fix played on a map that is not
cleared; KB-43 out).
- **First build: no flags on the copies.** The compiler noted nothing of them. A soldier beside a plot, ordered onto
  a corn tile, did not move; the cursor there read `PathActionEmpty: True`, and on open ground two tiles away
  `False`. A soldier put on a corn tile by `TeleportToCursor` stood on the ground and could be ordered nowhere, with
  no move-range border drawn.
- **Second build: the same copies with `flags: {walking: false, cover: false, sight: false, mouse: false}`.** The
  compiler noted `flags-no-collision` ("collides with nothing, so no trace of the game meets it: its Blocks walking
  and Gives cover and Blocks sight and Mouse picks it take effect only if it gets collision") and `flags-wall` for
  each. The soldier walked onto a corn tile and one further in, `m_bInCover False`, `m_iCurrentCoverValue 0`.
- **So.** The flags do change what the game makes of these tiles, against the note and the page's Flags section. Not
  read: what the copy's actor and component save in each build, and whether the piece's body setup, the Build's
  walkable floor for scenery on a grown grid (this project's grid is grown, F-100) or its tile rebuild closes the
  tiles. The other differences between the two builds are six ground looks in the trench and a few scenery pieces
  there, none near the corn.
- **To do** (then). Read both builds' copies (their collision members and the tile data under them), then correct the
  note and the Flags section, or the Build.
- **The copies.** The corn saves `bCollideActors` and `bPathColliding` off on the actor, `CollideActors` and
  `BlockRigidBody` off on its mesh component; its mesh has a BodySetup, and walking, cover and sight are on by its
  class. A copy is written with the same members.
- **What the game makes of them.** A quick Build of a cleared LAbductor_FarmOutskirts with two corn copies with no
  flags and two with the four off, saved in the game (F10, `--saving`) and the save's tile stores read: under a copy
  with no flags every tile its box crosses at the ground level is fully occupied (`0x8000` without `0x10000`) with no
  floor and no links; the tiles beside it have their floor, no cover and no blocking bit toward it. Under the copies
  with the flags off the tiles keep their floor and links. A soldier beside a copy with no flags could not be ordered
  onto it (`PathActionEmpty: True`, "did not move"); one beside a copy with the flags off walked onto it.
- **Cause.** The tile build's occupancy step reads no collision switch: it takes every piece of its classes with
  walking on and a mesh with simple collision, colliding or not, as the occupancy reading said (cover-build.md
  section 2: "only being in the octree counts"). The world traces (cover, the pathing and sight sweeps) and the floor
  line meet only a piece that collides. So of the four flags, Blocks walking takes effect on a piece that collides
  with nothing and the other three don't: the compiler's `flags-no-collision` note and the page's limit said none
  did. The game's own bakes agree: the few non-colliding level pieces that stand in a map's grid with walking on (two
  of CLrgScout_ForestTrench's rocks, a rubble ramp of CLrgScout_City, a rock of CSmallScout_DirtRoad, a tree of
  LSmallScout_River) have their tiles occupied, and the maps' sky domes and drop-zone markers save walking off.
- **The Build too.** It took a piece that collides with nothing for one that touches no tile (F-93, F-201): such a
  copy seeded no tile and got no rebuild volume, and such a delete none either, and its tile model (`tile_world`)
  left the piece out of the occupancy too. On a cleared map every tile is rebuilt, so the corn closed its tiles; on a
  map that is not cleared its tiles would have stayed as baked, and a deleted rock of that kind would have left its
  tiles occupied.
- **Fix.** `piece_flags.fills_tiles` (a piece of the occupancy's families, walking on, simple collision) and
  `native_copy.touches_tiles` (it collides, or fills its tiles; a copy's walking request counts): a copy, a delete, a
  moved landing piece and a moved stream piece that touch the tiles get their seeds and rebuild volumes; a sky dome
  (walking off) still gets none. `tile_world` takes a non-colliding piece into the occupancy alone, so `start_tiles`
  writes its tiles as the game leaves them. The page's limits: on a non-colliding piece Blocks walking says the game
  counts it ("units can't enter the tiles it fills; shots and the cover and sight sweeps pass it all the same"), the
  other roles keep "no trace meets it"; the compiler notes `flags-no-collision-walking` when the request changes
  walking, `flags-no-collision` for the rest, and `flags-fills-tiles` for an added copy of such a piece that keeps
  walking on; the guide's Flags section says the same. Tests: test_piece_flags (limits, the parity cases written
  again), test_compiler_flags, test_native_copy's `FillsTiles`.
- **Played** (`kb43-run2`): a quick Build with the fix of LAbductor_FarmOutskirts as it is (not cleared), one corn copy
  with no flags in its west field: the Build seeded its tiles and gave it a rebuild volume; in the game a soldier
  beside it read cover 0 and could not be ordered onto it (`PathActionEmpty: True`). That it was walked before the
  fix on such a map is read from the Build's records (no tiles), not played.

### F-271: A sun record of brightness 1 fails the Build's read-back where the map's light saves no Brightness
**Fixed** (29 November 2026: a baked Build by 0.8.1 of a project on LSmallScout_River whose `sun` record, made by the
page's time bar at 8.7 hours, has `light.brightness` 1; read from the Build's `native-copy.log`; nothing played. Fixed
the same day, KB-44 out).
- **Seen.** `native_lights.SunError: TheWorld.PersistentLevel.DominantDirectionalLight_0.
  DominantDirectionalLightComponent_0: its Brightness reads back None, not 1.0`, from `write_and_verify` through
  `verify_sun`, after every other stage of the copy had passed.
- **Why.** The map's dominant light saves no `Brightness` (the class default, 1, stands). `apply_sun` writes a member
  only where the record differs from the map's value, so it writes none; `verify_sun` reads the saved member (None)
  and compares it with the record's 1.0, not with the default.
- **Checked.** With the record's brightness set to 1.05 and nothing else changed the same project builds, baked, and
  the light's turn and colour are written.
- **Fix.** `native_lights.light_value`: a light component's value as the game takes it, the saved one or else its
  class default (`lights.light_record`'s defaults). `sun_values` (what `apply_sun` writes) and `verify_sun` both read
  through it, so a value the record leaves at the engine's reads back as that. Test: `RiverSun` in
  test_native_lights (River's sun, brightness 1, the colour and direction changed: no Brightness written, the
  read-back passes; 1.05 is still told apart), which failed before. A quick Build of a cleared River with the same
  `sun` record (brightness 1) built: the sun turned and its colour and the sky's written.

### F-272: Soldiers seemed to walk through cover blocks on a cleared map; they go round them
**Verified, no bug** (29 November 2026, later: three more hidden runs in the lab copy, Long War 2.x, with the game's
own path drawing and two tactical saves read tile by tile; the first reading below was the combat log's count). The
first report, kept as it was found:
- **The train.** A locomotive (`Engine_LOD`, a StaticMeshActor), a boxcar (base, roof, two `boxCarSides_FRACTURED`,
  ends and doors, copied a quarter turn and whole tiles from its place), a flat car, a tanker and a hopper stand on
  one line, two tiles deep. With no cover block a soldier walked straight through the tanker and ended inside it.
- **With blocks.** High blocks under the tanker and hopper, a low one under the flat car, first 8 units inside the
  tile lines, then exactly on them (whole tiles, as the locomotive's from the start), and a high one under the
  boxcar: a soldier beside the tanker reads cover 50, the cursor on a tile under it reads `PathActionEmpty: True`,
  and a soldier ordered from the tile north of each car to the tile south of it walks the five tiles straight
  across, on both builds. Under the locomotive he does not move.
- **The pine.** A high block of one whole tile under a snowy pine with no collision: cover 50 from the next tile,
  `PathActionEmpty: True` on its tile, and a soldier ordered from its west side to its east side went past in a move
  counted as one tile.
- **Not read.** What the two builds write for those tiles (the Build's log names each block's tiles, "0 seeded, 300
  already marked" for the cars' and "65 seeded, 415 already marked" for the locomotive's), and whether the
  locomotive stops a soldier by its own collision or its block's. EXP-58's blockers stopped units on a map with its
  own tile data.
- **To do** (then). Read the tiles under a block in a cleared build against a build of a map that is not cleared; a
  game check of one blocker on each.

What was read afterwards:
- **"Moved N tiles" is not the path.** Long War's combat log line, which `hidden_game.py goto` prints, is
  `int(distance(the path's start, where the unit ends) / 96)` (`RebalanceMutator`): the straight distance, whatever
  way the unit went. A move round a block reads as one straight across it (two tiles north to south of a block one
  tile deep: "moved 1 tiles", from 184 units).
- **The tiles are as the Build writes them.** A cleared LSmallScout_River with nine blocks (quick Build) and the
  reported baked Build were each saved in the game (F10 in a `--saving` session) after the battle's rebuild, and the
  save's tile stores read (the static, cover and floor stores in the map's layout, but a link's path object is 8
  bytes in a save). Under a high block every level the box fills is fully occupied (`0x8000` without `0x10000`) with
  no floor; the tiles beside it carry the pathing bit toward it and the cover; no plain, climb or drop link of a
  floor beside it leads into the block's tiles. The tiles the Build wrote (`start_tiles`) and the save's agree but for
  the seed bit and the 2-by-2 bit.
- **The game's path goes round.** With the cheat manager's path drawing (`DebugPaths original 1 | DebugPaths final
  1`: the tile path in green, the line walked over it) and the cursor on a tile across a block: on the test map, from
  two tiles north of a three-tile block to two south, the path goes west, through the two-tile gap at its end, and
  back; on the reported build, from north of the boxcar's block to south of it, east through the one-tile gap
  between it and the locomotive's block and back ("moved 6 tiles", the straight distance); past the locomotive's
  twelve-tile block, round its east end. A soldier inside a closed ring of four high blocks round one tile could be
  ordered nowhere ("did not move" north and east, `PathActionEmpty: True` outside, the move border round his own tile
  only) and had cover 50. Cover 50 beside each block, `PathActionEmpty: True` on its tiles, as first seen.
- **So** a cover block stops soldiers as a solid piece does, on a cleared map as on another; the first runs' "walked
  straight across" was the count above (and, with no block, a train car with no collision of its own is walked
  through, as it should be). KB-45 is taken out with no change to the Build.
- **Also seen in the save.** A high block's top is a floor of the block (not a destination: no `0x400000`), and the
  floors beside it have JumpUp and WallClimb links onto it and DropDown links off it, as the game's own crates and
  cars have. A soldier takes neither (`bCanUse_eTraversal_JumpUp` and `_WallClimb` False for `eChar_Soldier` in
  `DefaultGameCore.ini`); an alien that may (Long War 2.x's records give JumpUp to Thin Men, Ethereals, Chryssalids
  and Berserkers, WallClimb to Chryssalids) could cross a block over its top, a leap onto nothing where the block
  stands under nothing. Not seen in the game.
- **Test bed.** One soldier move with the path drawn and a shot settles such a question; the game-test skill says
  so now.

## Tiles, cover and placement

### F-421 · A landing added with Tile snap misses the tile centres

**Fixed** (17 December 2026, formerly KB-103 and KB-104). In the editor on URB_Bar, the first landing
at (719, −1681, 64) has all six dots at tile centres. With Tile snap, adding a zone at the same
point gave (671, −1729, 64) to the nearest unit. Each dot was 48 units off centre on both axes
in Normal and Inside. Pasting the original at another tile centre gave the same offset.
Duplicating the original with Ctrl+D kept the six dots centred.

[Add and Paste](../tools/viewer/web/zones_wiring.js) used to snap to multiples of 96 from
the grid origin and subtract one. On this map that put the frame at a game tile corner.
[`placedZone`](../tools/viewer/web/spawns.js) now uses the centre of the game tile under the
pointer. The [browser check](../tools/viewer/tests/browser_clear.py) measures the six dots.
The [placement test](../tools/viewer/tests/clear_map_test.mjs) and
[generator API](../tools/mapmaking/map_doc.py) use the same [cases](../tools/viewer/tests/zone_cases.json).
Existing zones keep their coordinates.

The [Kind tooltip](../tools/viewer/web/index.html) now explains that the front soldier can
start outside. [EXP-161](experiments/EXP-161-landing-frame.md) found five soldiers ready to
evacuate and the front one outside. Normal put the area behind the rear pair. The measured
volume matched the predicted centre and facing. The exact tiles counted at the edges remain
untested.

### F-363: A piece whose Floor the editor shows off can take the floor from the tile under it: it saves `bCanStepUpOn` off with `bPathColliding` on
**Verified** (8 December 2026: a player's report; the cause read from the tile build's floor line,
[research/native/cover-build.md](native/cover-build.md) section 2, item 6, worked out offline on URB_PierA with the
repository's model of that line, fixed the same day and played in
[EXP-134](experiments/EXP-134-floor-that-closes-its-tile.md)).
- **Reported.** Copies of the pier maps' barge hook (`DeckBarge.Materials.DeckBargeHook`, an `XComLevelActor`
  128 long, 31 wide and 40 high) on a ship deck, every flag off but Mouse picks it: one pair left their tiles open,
  another closed them (no move onto them, the move range drawn round them). Copies of the open pair moved along one
  axis closed tiles from some point on.
- **The piece.** The map's four hooks save `bCanStepUpOn` off and take `bPathColliding` on from their class. The
  editor's Floor is the two together (`piece_flags.roles`), so their Floor shows off, with the limit `stops-floor`.
- **Why.** The floor line, from 30 over a tile's middle to 34 under it, passes a piece without `bPathColliding` and
  ends at one with it but without `bCanStepUpOn`, with no floor. So the tile whose middle is under such a piece has no
  floor: no unit stands on it or paths through it, whatever its Blocks walking says. The map stands its hooks on tile
  lines (their middles 7.00 and 21.07 tiles across the grid), so no tile's middle is under one. A copy moved across
  until its 31-wide footprint covers a tile's middle closes that tile, and the next along it too (it is 1.33 tiles
  long).
- **Worked out** (`tile_build.find_floor` on `XComLevelActor_261`, the hook as the map saves it): at the hook's middle
  the line finds no floor; 48 aside it finds the deck. With the hook's `bPathColliding` off it finds the deck under
  the hook; with its `bCanStepUpOn` on (Floor on) it finds the hook's top, 42.5 over the deck, along its whole length.
- **Why the editor can't turn it off.** Floor off writes `bPathColliding` off (`piece_flags.primary_writes`), and the
  Build writes what the saved request plans (`native_copy.set_roles`). But the page saves the request normalized
  (`piece_flags.normalize`, its twin in `web/piece_flags.js`): a role asked for the state it shows already is
  dropped. So Floor off on a piece that shows off is never saved: with every flag off but the mouse, the hook's saved
  request is walking and sight off only, and the Build leaves its `bPathColliding` on.
- **How common** (a read-only survey of the 151 maps the editor lists, base maps, persistent level): 6,373 drawn,
  colliding pieces of 461 meshes in 100 maps save it so (`XComDestructibleActor` 3,141, `XComLevelActor` 2,773,
  `XComFracLevelActor` 443, `StaticMeshActor` 16). The most are `RocksNoWalk96` (534 in 22 maps: the maps' own rocks
  made for no one to stand on), metal railing posts and spans, alien columns, alien consoles, energy field debris, the
  grounded Skyranger and fog pods; `DeckBargeHook` 16 in the four pier maps. The maps use it on purpose to close
  tiles.
- **Fix.** The Floor has a state of its own for it, `closed` (`piece_flags.roles`, its twin in
  `web/piece_flags.js`): the row shows "off, closes its tile" with a dash, a click asks Floor off, which is a change
  now and is saved, and the Build writes `bPathColliding` off. The compiler warns (`flags-closes-tile`) of a piece
  with Blocks walking off that still closes a tile (a tile's middle under its box). The exports' summary of a
  piece's roles keeps `off` for it (`piece_flags.describe`), so no export is made again.
- **Played** (EXP-134, three copies of the hook on URB_PierA's pier, walking and sight off on each): over a tile's
  middle with no Floor request the tile was closed (the move refused, no path at the cursor); over a tile's middle
  with Floor off the tile had a path and the soldier walked onto it, and stood on the hook's top, 42.5 over the pier
  (the piece still collides, and a pawn stands on what holds it up); on the line between two tiles both tiles were
  walked onto at the pier's height. So Floor off opens the tile, and a low piece is then stood on; a piece meant to
  be walked past at ground level stands on a tile line.

### F-358: The game's translucent snow pieces are not dimmed by the fog of war: they stay fully lit in explored fog and past the edge of sight
**Verified** as the game's own behaviour (7 December 2026: a play of a baked build of a generated snow map on the
LWR v3 copy, then hidden runs on the LWR v3 lab copy of that build and of the game's own DLC2_3_Furies). The step
of the engine that passes them over was not read, and a piece of the game's own map wholly in explored fog was not
caught in a picture.
- **Seen.** On a night snow map with some 200 copied snow pieces (`SnowDrift_A`, `SnowClump_Roadside`,
  `SnowClump_A`), the drifts looked right in a soldier's sight and glowed once they were back in the fog.
- **The pieces.** All the game's drifts and clumps wear `SnowForest_Ground.Materials.SnowPatch`, a translucent
  material. In the baked build they are saved as in the game's own maps (a texture lightmap of colour scale 1.0, one
  shadow map, the same lighting flags and light environment), so the Build writes nothing differently.
- **The three fog states on the built map** (hidden run, a soldier put beside the pieces by TeleportToCursor and then
  22 tiles away):
  - in sight: the same tone as the snow round them;
  - never seen (the far fog at turn 1): not to be told from the dark ground, at a drift, a clump and a froth mesh;
  - seen before, not seen now: the ground, trees, crates and rocks go a desaturated grey, and every drift, bank
    clump and loose clump keeps its full saturated blue, far brighter than anything round it;
  - at the edge of sight: a long bank clump that is partly seen is drawn fully lit along its whole length into the
    fog, ending sharply where the piece ends, while the ground beside it is already dark.
- **The game's own map does the same.** On DLC2_3_Furies its own `SnowClump_Roadside` at the edge of the squad's
  sight stayed fully white on ground gone dark, ending sharply, and looked the same with the fog switched off. There
  it reads as white snow in the dark, because that map's light is neutral and the pieces are few; on a map lit blue
  by its moon with snow pieces everywhere it reads as a glow.
- **Also seen.** A UFO hull's iridescent band shows through the never-seen fog the same way.
- **What a map can do.** Use fewer of these pieces away from where they read as snow on snow, or lay opaque snow
  instead (made ground or a made shape in a snow look, the masked `SnowChunks` pieces). The editor has no setting
  for a copied piece's material.

### F-357: A copied backdrop fence with Blocks walking on is walked through: its mesh has no collision a sweep meets
**Open** (7 December 2026: a play of a quick build of a generated map on the LWR v3 copy, the built map's tiles read
offline, then one hidden run on the LWR v3 lab copy with Blockers along the fence; the editor's side not looked into).
- **Seen.** Fifteen copies of URB_ResearchOutpost_EWI's `XComLevelActor_61`, a chain-link fence panel, stood along a
  terrace's ledge, one tile row, with Blocks walking on and Gives cover and Blocks sight off. In the play soldiers
  pathed onto the fence's tiles and across them.
- **The piece.** In its own map the panel stands 288 units outside the grid: a backdrop piece that no unit ever
  reaches. A 15 December reread corrects the original diagnosis. The source BodySetup contains one
  convex hull with eight vertices. Both the actor and the component switch off collision. The world the
  Build reads has no solid for a box sweep or line. Only the occupancy test has it. Build now warns
  once per suspect copied mesh, including those with no simple body.
- **The Build's tiles disagree with the game.** The quick build's tile data had the fence's row marked occupied
  and without the floor bit before any Blocker was laid (the rows beside it: floor, not occupied), and the pathing
  and sight sweeps from the row and its neighbours (64 over the floor, 96 to each side) met nothing. The battle rebuilds those tiles as it starts, and its result let units stand there: so the game's
  occupancy test and the Build's model disagree here. The exact difference remains unknown.
- **Got round.** A Blocker (cover block of type `block`: hidden, tiles occupied, no cover, seen past) 16 thick and
  200 high along each panel, turned as the panel is. On a quick build with them the pathing sweep from both rows
  beside the fence meets the Blocker and the sight sweep stays free.
- **Played with the Blockers** (hidden run, the LWR v3 lab copy, a soldier put on the terrace two tiles from the
  fence):
  - a move ordered onto a fence tile was refused, and no path was drawn to the ledge's lip beyond it;
  - a move toward the fence ended on the tile before its row;
  - with the fog on, the low ground beyond the fence was revealed from the soldier's place: the fence and its
    Blockers are seen past. No alien stood there, so no shot across it was tried.
- **What the editor could do.** Note at the compile a copied piece with Blocks walking on whose mesh gives the
  sweeps nothing, or lay the Blocker itself. Neither is built.

### F-326: An invisible ladder, a hidden XComLadder made from a recipe, climbs as the game's own in its three animations
**Verified** (5 December 2026: [EXP-122](experiments/EXP-122-invisible-ladders.md), two hidden runs on URB_Bar).
What a climb with no ladder to see needs, and where the game's own ladders stand: the invisible ladder plan, its
census ([ladder-census-2026-12-05.md](evidence/ladder-census-2026-12-05.md)) and its read of the exe
([research/native/ladder-links.md](native/ladder-links.md)).
- **The climb reads no look.** The link step (`0x777580`) and the climb's action read the ladder's place, facing,
  height (`GetHeight`, its mesh's bounds), `eType` and `LoopAnimations`. Nothing reads whether it is drawn or
  collides, or what its tag is. Long War's patches already hold 79 hidden ladders, byte for byte the same in every
  copy.
- **The recipe.** A hidden `XComLadder` with no archetype and its collision off (`bCollideActors` False; its
  component's `CollideActors` and `BlockRigidBody` False). It stands on a box mesh of its own height with no
  BodySetup and no scale anywhere (F-322, F-319), and saves Long War's properties in their order. Its component has
  the 46-byte empty tail: Long War's 4-byte one stopped a map loading (F-79). It saves its `eType` for a pipe or a
  lift ([hidden_ladders.py](../tools/bake/hidden_ladders.py)).
- **Three animations.** `eType` picks the soldier's climb: the game's ladder (none saved), the drain pipe, or the
  alien lift. The lift's ride effects (`FX_Alien_Air_Lift` Up and Down) are cooked in TacticalResources_SF, which
  every battle loads.
- **Where the game's ladders stand.** Of 453, 403 have their place within 2 units of their foot tile's middle along
  their facing (441 across). 440 face a quarter turn, and 10 more are within 8 rotator units of one. A new invisible
  ladder starts so, then moves freely.
- **Played.** All eleven of EXP-122's ladders took a soldier to their tops:
  - the ladder, the drain pipe and the alien lift;
  - 1, 2, 3, 5, 6 and 10 storeys, and one 300 high;
  - onto the editor's invisible floors, and onto URB_Bar's roof behind its parapet, with the top at the roof and a
    storey over it;
  - one at its foot tile's edge, and one turned an eighth (onto the tile it faces, diagonally);
  - again after a save and a load.

  Each wall climb counted as the bar's own ladder of that height, so each took its own column. A shot through one's
  column was not stopped.
- **Not seen.** The climbs' animations, the parapet get-off and the lift's beam: every move was over before a hidden
  run's first picture. A climb down was not told from a drop, since the game's drops reach 10 storeys.

### F-323: A sized door opens and is walked through as the game's own, and a sized body rests at its size
**Verified** (4 December 2026: [EXP-119](experiments/EXP-119-sized-doors-ladders-bodies.md) run 1, checks 3 to 6).
How the game takes doors and physics assets sized, which none of its maps does.
- **Doors.** Two of URB_Bar's single doors were sized in place: one 0.85 as tall, one 1.2 as wide.
  - Soldiers walked straight through both.
  - Each opened to lie flat along its wall, as the map's unsized door `_6` does.
  - The wider one, closed, sat flush in its opening, and blocked a soldier's own sight of a Sectoid behind it.
  - Two things the run could not settle: whether the closed door stops a squadsight shot, which another soldier was
    offered; and a gap above the shorter leaf, since the game cut the wall away in every view.
  - The game read both at their sizes.
- **Physics assets (bodies).** One body sized 1.5 each way, one half as high:
  - both drawn at their sizes, resting on the ground;
  - a grenade between them moved neither, to the last digit of their places, as unsized bodies lie still in a blast
    ([EXP-118](experiments/EXP-118-mirrored-bar.md) check 6).
- **Ladders:** F-322, F-325, F-326, F-327.

### F-319: A piece sized unevenly whose collision is a simple box, sphere or capsule collides with nothing
**Fixed offline: the Build warns** (4 December 2026: [EXP-117](experiments/EXP-117-sized-pieces.md) run 1, checks 5
and 6, the game's log; the meshes' collision read with `collision.shape_counts`). A limit of the game's physics.
- **Seen.** The FogPod (`FogPod.Meshes.FogPod`, a level piece whose simple collision is one box) sized 2 by 1 by 0.5:
  a soldier ordered onto its tile stood inside it, it gave no cover, and a Sectoid behind it was shot through at 100%,
  on the original sized where it stands and on an added copy alike. The same pod sized 1.5 each way, 0.6 each way or
  mirrored kept its collision: it blocked the cursor and a shot and gave cover.
- **The log.** For the uneven original at load, and for the uneven dumpster when its destroyed look (`Dumpster_A_Destro`,
  a box) was swapped in: "FKAggregateGeom::InstanceNovodexGeom: ... Cannot 3D-Scale rigid-body primitives (sphere,
  box, sphyl)" and "URB_BodyInstance::InitBody : Could not create new Shape". The line came once per mesh and scale:
  the uneven copy, at the same size, printed nothing and collided no more.
- **Convex hulls are cooked at any scale.** The dumpster (`Dumpster_A`, convex hulls) logged "Cooking Convex For Actor
  ... Please go and set PreCachedPhysScale on the mesh" once for each new size (1.5, 2/1/0.5, 0.6, 1/-1/1) and
  collided at all of them (checks 2 to 5).
- **Why.** The engine's physics takes a box, sphere or capsule at one scale on all three axes only; with an uneven
  scale the actor gets no physics shape, and the battle's walking, cover and shots go by that shape.
- **The game's own maps** place 231 pieces of 33 such meshes unevenly (`tools/upk/audit_scales.py`; many with
  collision switched off). The size tool plan's first guess named spheres and capsules only.
- **Fix.** The writer marks a copy sized unevenly whose mesh's simple collision has a box, sphere or capsule, on a
  component and actor that collide (`native_copy.collision_lost`, the copy's section's `collisionLost`); the Build
  says it in its log as a warning, naming the mesh (`build.py size_record`). The guide's Size section says it. An even
  size keeps the collision. The page does not know a mesh's shapes before a Build (the export has no shape counts).

### F-318: A sized piece whose face ends 32 to 56 units into a tile fills that tile and gives the next no cover
**Fixed offline: the Build warns** (4 December 2026: [EXP-117](experiments/EXP-117-sized-pieces.md) run 1, check 2,
and the game's tile rebuild as research/native/cover-build.md measured it). The game's rule, met by sizes.
- **Seen.** A FogPod and a dumpster sized 1.5 each way gave no cover on any side. Their boxes end 40 and 51 to 52 units
  into the tiles round them. Those tiles could not be stood on (a teleport there was refused, the cursor would not
  land), and a soldier on the tile beyond, against the piece, read cover 0, on two sides of each. The 0.6, uneven and
  mirrored sizes, whose faces end near a tile line, gave the cover their height gives.
- **Why** (cover-build.md, as cover.js `coverTiles` models it): a tile is filled, with nowhere to stand, when a piece
  reaches at least 4 units into its middle 40 by 40 (28 in from its edge), so 32 units in; a tile finds cover with
  sweeps from its middle, 44 to 60 over its floor, that meet a piece within 88 units. A face more than 32 and less
  than 56 units into a tile fills it and stands more than 88 from the next tile's middle, whatever the piece's width.
- **Seen again** ([EXP-118](experiments/EXP-118-mirrored-bar.md), check 7b): a fracturing wall 80 thick standing across
  a tile line, 42 and 38 units into the tiles either side, gave no cover on its west side, and a soldier put on the
  tile it filled stood on its top. A wall 30 units into its tile (2 units into the middle) left the tile standing, and
  a soldier there had high cover: the band starts at 32, not 28.
- **Fix.** The compiler warns of a sized piece that collides and gives cover whose box ends in that band on a side, at
  the height cover is looked for (`compiler.cover_gaps`, warning `cover-gap`), naming the sides. On the run's project
  it names exactly the two 1.5 copies. A mirror changes no extent. The guide's Size section gives the numbers.
- **Also seen.** The 1.5 dumpster's top (198 high) and the 1.5 pod's (187) are floors: a soldier and a Sectoid put
  there stood on top.

### F-273: A copy of a piece whose detail levels read far-apart parts of one lightmap sheet carries the whole sheet
**Open** (29 November 2026: baked Builds by 0.8.1 of a project on LSmallScout_River with 168 copies of one pine; read
from the Build's log and from the map's package with `native_copy.lighting_boxes`; not played at this size).
- **Seen.** The Build warned of 540 MB of lightmaps inside the map (542 whole 1,024-texel textures; the project's
  first go, with 100 pines, 334 MB). Of the 542, 168 lightmap pairs and 185 shadow maps each belong to one built copy
  and hold 900 texels of it. Every one of the 168 is a copy of the same pine, `XComDestructibleActor_184`; twelve
  copies of one log (`TreeCover96L`, `XComDestructibleActor_143`) are the same.
- **Why.** A copy's lighting texture is the box over every rectangle its records read (`lighting_boxes`,
  `lightmap_textures.crop_box`: the smaller built maps plan, F-151). That pine's mesh has three detail levels, each
  with a lightmap record and a shadow map of its own, and the map's bake put them in three corners of one
  1,024 by 1,024 sheet (coordinate biases 0.03, 0.96; 0.97, 0.09; 0.06, 0.90, each 30 texels square). The box over
  the three is the sheet, so the copy is cloned whole: two DXT1 sheets and a G8 shadow map, about 3 MB a tree.
- **Other instances are light.** Run over the map's pines the rule gives from 128 by 32 to the whole sheet; the
  lightest of the same class (`XComDestructibleActor_185`) carries 24,576 texels against 3,145,728. The same holds
  for the logs, the standing split trunk and three of the plateau pieces: a dozen of the pieces the project copies had
  an instance at least four times lighter than the one first picked.
- **Workaround.** Copy another instance of the piece: the Build's lightmap figure says whether it helped.
- **A fix would be** a box for each record (each detail level's rectangle moved into a texture of its own, or the
  rectangles packed side by side in one small texture), in place of one box over all of them; the editor could also
  say, for a picked piece, what a copy of it carries.
- **Known bug** KB-46.


### F-274: What fills a large built map: lighting texels no record reads, and bytes nothing reads
**Verified** for the file; what the game holds stays open (29 November 2026: three maps built by 0.8.1, of 90.5, 128.9
and 130.0 MB, on bases of 8.8, 19.5 and 12.6 MB, read offline with [built-map-size.py](evidence/built-map-size.py)
and [built-map-lighting-size.py](evidence/built-map-lighting-size.py). Both zeroed by the compressed builds plan the
same day, played in [EXP-108](experiments/EXP-108-zeroed-built-map.md)).
- **Where the bytes are.** Lightmaps and shadow maps held inside the map: 49.5, 54.7 and 72.1 MB. Bytes no export
  and no table in use covers: 19.3, 30.6 and 23.7 MB (F-266 measured 7.2 MB on a smaller map). Meshes 7 to 20 MB,
  other textures 6 to 8 MB, sounds 3 to 7 MB. All but the base map's own blocks is stored with no compression
  (F-266): compressed as the game does it, the three would be about 35, 59 and 63 MB.
- **The bytes nothing reads** are mostly whole old copies of objects each stage writes anew: the tile data's
  container (1.7 to 3.0 MB, four or five of them a map), the level object, the brushes' polygons. Through zlib
  they are 4.4, 6.6 and 5.1 MB; zeroed, nothing.
- **The lighting texels nothing reads.** Each lighting texture is read through records (a mesh component's lightmap
  at each detail level, a ShadowMap2D), each reading one rectangle. With a ring of two texels the rectangles cover
  55% to 68% of the sheets several actors read, and far less of many copies' own textures: 4% of the farm's 75
  shadow maps of 512 by 512 (26 MB; 46 of them copies of one hay bale of another map, F-273's shape again), 20%
  of the snow town's 242 lightmaps of 512 by 128. A copy's texture is a box cut from its source's sheet and holds
  the neighbours' lighting between its rectangles; a map's own sheets keep the texels of pieces that are gone.
  Those texels are not zero, so they compress like lighting: through zlib the lighting is 14.0, 18.4 and 27.0 MB
  as it is, and 9.7, 10.1 and 12.3 MB with every unread texel at zero in every mip.
- **A copy's rectangles packed** in place of one box over them (F-273's fix) would take the copies' own textures
  from 26.4, 48.0 and 50.1 MB to 16.4, 31.7 and 23.2 MB: what the game loads and holds, not only the file.
- **Not worth changing.** One texture of 4.2 MB (`FX_Shared.T_Explosion_Smooth_SubUV`, 2,048 by 2,048, one mip)
  comes inside the map with any car: the game's own maps hold it the same way. The intro copy beside the map is
  the game's compressed blocks. The mips under the top are a quarter of the lighting and the game reads them.
- **A fix would be** the compressed builds plan with two zeroing stages (the bytes nothing reads, the texels no
  record reads), about a third of today's size on these maps, and the packing as a plan of its own.
- **Fix (the file).** The Build's compress pass (F-266) writes both at zero before it compresses: the bytes no export
  and no table in use covers (`package_edit.unread_spans`, by `upkinfo.table_spans` and the export table; a block of
  the game's is written zeroed only when ours of it comes out smaller), and in a baked build's map the lighting
  texels outside every reader's rectangle and a ring of two texels, in every mip (`tools/bake/unread_texels.py`;
  lower mips keep every texel with a kept one under it and one more each way; a texture another object that may hold
  static lighting names is left whole). Nothing moves and no record changes.
- **Checked offline.** By that reading the game's own maps hold no unread byte (URB_Bar, LSmallScout_River,
  EWI_ChryssalidHive, LAbductor_FarmOutskirts, CIN_DropshipIntros, patch_bar). On copies of the three maps as rebuilt
  on 29 November (86.6, 123.5 and 99.1 MB) and of ParkingLot (77.4 MB): compressed alone 33.7, 57.9, 47.4 and
  40.0 MB; with the unread bytes zeroed 28.3, 50.2, 41.6 and 36.9 MB; with the unread texels too 25.5, 42.8, 38.3
  and 33.1 MB. Every other export and every table the same bytes, every reader's rectangle and ring the same texels
  in every mip, the LZO library's decode of each result equal to ours. A full Build of ParkingLot with every stage:
  33.1 MB, its compress stage 9.9 s of 344 s.
- **In the game** (EXP-108): the zeroed ParkingLot loads, saves and loads; its relit middle, a copy and a piece of
  another map look as the uncompressed build's, and close and far views show no seam or dark patch.
- **Left.** What the game loads and holds: the textures keep their sizes (a copy's rectangles packed in place of one
  box, F-273's fix, would take the copies' own textures to about 60%). 0.2 to 0.7 MB of unread bytes a map stay in
  blocks of the game's that ours would not make smaller.

### F-275: A Build stops at its last step when a file of the last build is open elsewhere
**Fixed** (29 November 2026: two baked Builds of one project, fifteen minutes apart; read from the tracebacks and
`publication.publish`, and from rename tests of the folder).
- **Seen.** After ten minutes of relighting each Build ended with `PermissionError: [WinError 5] Access is
  denied` from `Path(existing).rename(backup)` in [publication.py](../tools/viewer/publication.py), a traceback and
  no package. The last build's folder was as it had been.
- **What held the folder was not found.** A copy of its files was under way near the first failure; none was at
  the second. Minutes after the second, a rename of the folder by hand was still refused, while every file in it
  opened with no sharing, its inner folder could be renamed, no process had it as its current directory, and no
  process this user may open held a handle on it. Some minutes later the rename was allowed. The game was running
  the whole time on other maps, the editor's server too. So the holder was a process outside this user's reach (a
  scanner, an indexer, a sync client) or a handle that the listing missed.
- **Why.** `publish` moves the last package's folder aside before it puts the new one in place. Windows refuses to
  rename a folder while any file in it is open. The move that follows is guarded (a `PublishError` with a
  sentence); this one is not, and neither waits and tries again.
- **What a user would meet.** A Build's time lost whenever anything holds the last build's folder at that
  moment: this hold of several minutes, or shorter ones (a copy or a zip of the folder, a scanner reading it).
- **15 December.** Each move retries permission errors for 15 seconds. A failure names the completed
  package, which work pruning keeps. A failed rollback retains the journal for recovery. Checked with
  simulated locks on both moves and the interrupted swap tests (KB-47).

### F-290: The compiler says a copy inside a building the project adds stands in no building floor
**Open** (1 December 2026: a prefab of a small ship with a building of its own, two floors of three boxes each,
pasted three times at three turns into a cleared LAbductor_FarmOutskirts; a quick Build; the built map's floors read
back with `tools/bake/buildings.py`.)
- **Seen.** The compile report carries a `building-floor` note for every copy whose original a floor of its own map
  lists (the abductor's roof edges and deck plates, door frames, cover pieces): "is in a building floor's cutaway;
  its copy stands in no building floor, so no cutaway hides it". All of them stand inside the pasted building's
  boxes. 78 such notes for two copies of the ship.
- **The Build lists them.** Read back, each of the three made buildings names on its rooms' floor the 7 deck plates,
  16 walls, 16 props, the energy field and the 3 collectibles standing in it, and on its roof's floor the 18 roof
  pieces: the same at each turn, by the game editor's rule (F-87).
- **Cause.** `floor_edits.floor_note` asks `floor_at`, which knows the boxes of the map's own buildings (as the
  project edits them) and not those of a building the project adds, drawn in the editor or pasted with a prefab. The
  Build lists by its own rule against every made building's boxes (`buildings.members`).
- **What it reaches.** A note, not a warning: the build is right and the note is wrong. Every project with copies
  inside an added building gets one false note a copy, which hides the true ones (a copy that stands in no floor).
- **Fix to make.** `floor_at` to count the added buildings' boxes, so the note is kept for a copy outside every
  building and the warning for a copy with no floor component is given inside an added one too.

### F-291: A landing zone's soldier points are checked against the project's copies, not the map's own pieces
**Fixed** (5 December 2026, branch `exalt-missions`: the compiler's `map_blockers` and the Landing zones view's notes
count the map's own pieces the project leaves standing; KB-53 out. Found 1 December 2026: a project on a cleared
URB_OfficePaper_EWI that keeps the map's car park and moves the map's landing into it; a baked Build with that zone
alone, played unattended in the LWR 2.x lab copy.)
- **Seen.** Turn 1: of the six soldiers, three stood 140 to 160 units over the asphalt, on a saloon's roof and in the
  bed of the map's own pickup. The game's log then had "Extended Base tile is not a floor tile ... Debugged invalid
  location" for those three (Long War moving them). The compile report of the project had no `landing-blocked`.
- **Where the six stand.** Read from this run and one at the project's second zone: three columns, at the zone's
  place and 192 to either side; the outer columns 192 and 384 in front of the place, the middle one 288 and 480.
  The pickup stood on two of the points, the saloon on two.
- **Cause.** `mission_edits.py`'s landing check tests each soldier point against `self.c.copies` (what the project
  adds) and nothing else. The pickup is a piece of the map that the cleared project keeps, so it is never tested.
  The saloon was a copy: it was moved onto the point by a script after the compile that was read, so the compiler
  never saw it there; that part is not the compiler's.
- **What it reaches.** Any project that moves a landing, or adds one, onto ground the map furnishes; cleared maps
  that keep a car park or a yard most of all.
- **Fix to make.** The check to take the map's own pieces the project leaves standing (their boxes from the export,
  the deleted and moved ones as the project has them), by the same height test as for copies.

### F-276: A piece two floors of a building both list never hides with the upper one
**Open** (29 November 2026: a player's report on two built maps; read offline from the built maps and the game's own
with `tools/bake/buildings.py`; the ways round it played unattended in the LWR 2.x lab copy).
- **Seen.** In a pasted copy of URB_LiquorStore's bookstore (a mezzanine over the west part of the ground floor) the
  mezzanine's deck stayed drawn over a soldier standing under it. On a cleared LSmallScout_River, with the scout
  given a building made from the map's own boxes, the scout's roof never cut away.
- **Why.** A floor hides the pieces its list names when the cursor is on a lower floor; a piece that a lower floor
  lists too stays drawn. Three ways a deck or a roof gets onto both:
  - the map saved it so. The bookstore's deck is one piece (`CafeSecondFloor_FRACTURED`, its box from the ground to
    the deck's top) that URB_LiquorStore lists on its ground floor and on the floor above. Six of
    EWI_ChryssalidHive's eight containers list their roof (`ShipCont2x4Roof`, nine units thick) on both floors, two
    on the roof floor alone. A copy whose source building the project's building comes from keeps what its map
    saved (`buildings.carried`), so the copies were on both floors too;
  - the Build's rule, which is the game editor's (F-87): a piece counts for every floor one of whose boxes it
    touches with its bottom more than 20 units under that box's top, and one with no cut-out mask is listed on
    each. A deck whose mesh reaches the ground counts for the ground floor whatever the boxes;
  - a building made from nothing over pieces the map lists by hand. The scout's own building lists the roof hull,
    the ceiling and the four arches on its roof floor alone, though its two floors' boxes overlap (z 54 to 374 and
    246 to 630); a made building with the same boxes lists by the rule, which put all six on both floors.
- **Not the cause.** Matching the source map's lists proves nothing: the game's own maps hold such pieces. Nothing
  else was wrong in the two maps' buildings: every piece standing in a building was on a floor's list, and no floor
  listed a piece standing over it.
- **Ways round it, each read back from a Build and played** (hidden runs, out folders
  `<lab>\hidden-runs\frostbite-fixed`, `forest-scout` and `scout-control`):
  - the deck taken out of the pasted building and a made floor laid in its place, its underside within 20 units of
    the lower floor's top: the rule lists it on the upper floor alone. With the cursor on the ground floor the
    bookstore was open from above, a soldier under the deck's place was drawn whole, and a soldier sent to a deck
    tile walked up the stair and stood on it (z 456);
  - a container's roof copied from an instance its map lists on the roof floor alone: read back on that floor
    alone; the two shots taken did not have the container in frame;
  - the scout's own building kept (F-277): the roof pieces read back on the roof floor alone, and with the cursor
    inside the scout its floor, glass case and consoles showed with no hull over them. With the cursor outside the
    roof was not drawn either; the game's own LSmallScout_River showed the same in the same setup (fog lifted, a
    soldier beside the hull), cursor outside before it had ever been inside.
- **A fix would be** the floor a piece hides with as a setting of the piece (F-148 named it; its fix was the tick
  for a piece that collides with nothing), the Build writing that entry alone; and a compiler note for a large flat
  piece on two floors' lists. The editor's Floors buttons already draw such a piece on the lower floor.
- **Known bug** KB-48.

### F-277: A cleared map's Build takes out the map's own buildings the project does not edit
**Fixed** ([EXP-163](experiments/EXP-163-map-checks.md), originally 29 November 2026: a quick Build of a cleared project with no record for the map's scout building, read
back with `tools/bake/buildings.py`; the Build's `native_copy.clear_level`).
- **Seen.** The project's clear had deleted the scout's building; with that record taken out again (the building
  as the map has it, its pieces kept), the built map still had `XComBuildingVolume_2` out of the level's list: no
  building, no floors, nothing of the scout hiding.
- **Why.** With the pieces cleared, `clear_level` takes every volume of the map's buildings out of the level but
  those in `keep`, the volumes of the buildings the project edits in place. A building with no record is no edit,
  and a record whose boxes are the map's own builds nothing (`building_edits`: unchanged), so neither is kept.
- **A way round**, built and played (F-276): a record that replaces the building with one box changed (the roof
  floor's top a unit higher). The Build then edits it in place: the volumes stay, 86 of its pieces keep the map's
  saved listing and 2 take the rule's.
- **Whether the page can leave a project so** (a deleted map building restored after a clear) was not tried; the
  project here was written by a script.
- **Fix.** The compiler lists original building and floor volumes to keep when at least one listed member
  survives the clear. Explicit building edits and deletions still control the result. Formerly KB-49.

### F-278: The page hid a made floor with the wrong storey when its look's donor stands in a building
**Fixed** (29 November 2026: seen in the editor on a made two-storey building; the page's listing read headless,
the built map's with `tools/bake/buildings.py`).
- **Seen.** With Floors at 2, a made building's first-floor slabs were not drawn: the storey's furniture stood over
  the ground floor's. The built map was right: the Build listed the slabs with floor 1, and soldiers stood on them
  in the game.
- **Why.** The page works out the floor a piece hides with as the Build does (`floor_listings.js`
  `projectListings`), and for a copy whose source building matches the project's it keeps what the source's map
  saved (F-276's carry). It took a made piece's donor for its source: a slab in the look of the slaughterhouse's
  second floor (its donor, `SLHPlantFloorSecond`, floor 1 of that map's plant) was matched to the made building by
  the overlap of the two buildings' boxes and given that map's entry, which the floor pairing turned into floor 2.
  The compiler leaves made pieces out of the carry (`building_edits.py`: a wall made from numbers is not its
  donor); the page did not.
- **Fix.** The page leaves them out too: a made wall, floor or ground has no source building, and the rule lists
  it by its own box. Read back headless on the same project: the four slabs are listed with floor 1 and drawn with
  Floors at 2, as the Build has them.
- **Reach.** The page's cutaway only; no build was ever wrong. A made piece showed it only where its look's donor
  stands in a building of its own map whose boxes, carried to the made piece, overlap the project's building.

### F-279: Play in game left a compressed build's intro copy naming the build's map, so the play had no landing flight
**Fixed** (29 November 2026: seen in a play of a baked build on LAbductor_FarmOutskirts under Long War Rebalance 3;
read from that play's game log and the build's packages; the fix checked offline on the same build's intro copy, not
played).
- **Seen.** The battle began with the squad standing at its landing and no flight in. A Skyranger hung in the air
  over the middle of the map through the battle.
- **In the log.** The play's intro copy (`CIN_DropshipIntros_<Map>_Play`) was streamed, and 1.3 seconds after the
  mission began the intro's own Kismet set `m_bTacticalIntroDone`, with the loading screen still up.
- **Why.** A play installs the build under `<Map>_Play` and gives the intro copy's Switch String entry the play's
  name ([play_names.py](../tools/viewer/play_names.py), F-161). Before it read the copy it asked whether the file's
  bytes spell the build's map name at all. Since the Build compresses its packages last (F-266) they do not: the
  name is inside a compressed block. So the copy went in as the Build made it, naming `<Map>`. The intro's switch
  found no entry for `<Map>_Play`, took its Default (`CIN_DS_Stop`: no flight, the intro told done), and the rig
  (`SkeletalMeshActor_6`) stayed where the package saves it, at the world's origin, with its Skyranger showing: the
  picture of F-106, by another way.
- **Fix.** The question is asked of the package's bytes as decoded (`names_map`): the raw bytes first, then, for a
  compressed package, its decoded ones. On the build that showed it the play's copy now names the play's map
  (entry 21 of `SeqCond_SwitchString_6`), which leads to its landing's place as before.
- **Reach.** Every Play in game of a build made since the compress pass (29 November 2026) whose map's name the
  compressor wrote as a match and not as literal bytes: three of the five builds read here. A build installed
  under its own name (by hand, a map pack, the lab's install) was never touched by it: the fault was the play's
  rename alone.

### F-280: A made piece's lightmap listed the lights round its donor's mesh where the copy stands, not round the piece
**Fixed** (30 November 2026: a player's baked build of a project on URB_OfficePaper, read offline from the built
map, the Build's relight record and its staged map; the fix read back on baked builds of a small copy of the
project, made before and after it; not played).
- **Seen.** At night, on a made roof (four made floor slabs, made snow patches over all but a bare helipad), the
  pink pools of the four point lights at the pad's corners lit the snow and stopped dead at its edges: the bare slab
  beside the snow had none of it, right up to a lamp. A game run with surface colour left out (`viewmode
  lightingonly`) showed the same; the slabs and the patches are static, with the same lighting channels.
- **Read back.** No slab's lightmap listed any of the four lamps, though each lamp's radius reaches the slab it
  stands over. Of the snow patches, four listed one lamp each, and one lamp was listed by nothing. Where a patch
  listed a lamp its texels 30 to 80 units from it were red 2.3 to 3.0 (red over blue 2.8 to 3.5); the slabs' round
  every lamp were red 0.10 to 0.25 (red over blue 0.24 to 0.44: the bounce and the building's bluish lights, nothing
  of the lamps). Across the snow's edge round one lamp, at 100 to 120 units: slab 0.12, snow 1.37.
- **Why.** The Build works out a copy's lights while it clones it (`native_copy.clone_copies`): `extra_lights`, the
  lights that reach the component's texels at the copy's pose, and `native_lights.copy_registrations`, the added and
  changed lights whose radius meets its mesh's box there. A piece made from numbers is cloned from its donor and gets
  its own mesh only afterwards (`frac_walls.add_walls`), so both read the donor's mesh at the made piece's pose. The
  relight bakes into a lightmap only the lights its list names (`relight.prepare_component`). The slabs' donor,
  URB_ResearchOutpost's `ROBetaRoof_FRACTURED`, stands at a slab's pose 576 units west and south of its corner and
  351 to 386 units above its top: no lamp reaches it, so no slab listed one. The snow's donor, a grass plane 960
  units square round its pivot, reached a lamp only where a patch's corner lay near one: each patch listed exactly
  the lamps that reach that plane where the patch stands.
- **Not the cause.** In the relight's own scene after the edit, at bare slab texels 40, 100 and 160 units from the
  lamp no list named: the lamp's unshadowed light 3.68, 1.03 and 0.13, seen by 87%, 96% and 98% of the shadow rays
  (the lamp's fitting, 10 units high, takes a little of the light's sphere close by; the helipad marking casts no
  shadow); with the lamp listed the direct light there would have been 3.20, 0.99 and 0.13, and from the lights
  listed it was 0. The relight's output and the compressed map hold the same texels: no zeroing, compression or
  packing lost them. The slabs' lightmaps are their own, about 5 units a texel.
- **Fix.** The component that gets the made mesh takes the lights that reach the box that mesh stands in
  (`frac_walls.wall_box`, worked out from the piece's numbers before the mesh is made): `clone_copies` gives the box
  to `extra_lights` and `copy_registrations`, which keep every light that reaches it. A light listed that adds
  nothing there costs nothing; the copy's other components keep the rule of their own texels.
- **Checked.** A baked build of a small copy of the project (the clear, the four slabs, the snow, the lamps, their
  fittings and the marking), made with the code before and after the fix: before, the same fault (one lamp in no
  list; across the snow's edge round another at 100 to 120 units, slab 0.11 and snow 0.85); after, every slab and
  patch lists exactly the lamps that reach it, and round each lamp the bare slab and the snow beside it take the
  same light at the same distance (round the lamp no list had named: 40 to 60 units, slab 2.950 and snow 2.909;
  100 to 120, 1.013 and 0.982; 160 to 180, 0.185 and 0.181).
- **Reach.** Every baked Build with a made wall, slab or ground shape since they were given lightmaps of their own:
  a light that reached the made piece but not its donor's mesh where the copy stands was left out of its bake (in
  the game the lamps drew nothing on the slabs that did not list them). A made piece whose donor's mesh lies round
  its pivot, as most ground planes' do, missed only the lights near its far parts; a slab on a donor whose mesh
  stands far from its pivot missed them all.

### F-281: A building's own cursor floor started under its floor volume, and the game cut the floor the cursor stood on
**Fixed and verified** (30 November 2026: a player's report with recordings of a baked build of a project on
URB_OfficePaper; read back in unattended runs in the LWR 2.x lab copy, out folders `<lab>\hidden-runs\whiteout-artifacts`,
`cutout-compare` and `whiteout-fix1`, the game's own URB_ResearchOutpost read the same way).
- **Seen.** In a made building of several storeys with `cursorFloors`, the floor under the cursor broke up into black
  hatched triangles that shimmered as the camera or the mouse moved: on an upper storey's made floor round the stair
  hall, and inside a roof stair house while the cursor was in it. The ceiling fittings of the storey below showed
  through as thin bright dashes.
- **The readbacks.** The flickering slab's `FracturedStaticMeshComponent` read `bShouldCutout True`, with
  `fCutoutMaskHeight` and `fOpacityMaskHeight` 208 on the storey whose floor is at 208 (592 on the roof at 592): the
  slab's own top. Elsewhere it read `bShouldCutout False`, `fOpacityMaskHeight 9999999`. The camera's cut-out box
  (`XComCutoutBox`) stood at z 104, a storey under the cursor, its bounds reaching 227. Ruled out by toggles: dynamic
  shadows, a second surface in the plane, decals, fog, light functions, the baked lightmap (the pattern stays in
  `viewmode unlit` and follows the cursor).
- **The game's rule**, read on its own map: a piece is cut only when the cut-out box's bounds overlap it, and the
  mask height is the bottom of the floor volume of the cursor's storey. On URB_ResearchOutpost's roof (slab top 386,
  floor volume from 368, cursor volume from 384) the box stood at 472, 368 + 104, about 100 over the slab, which was
  never cut; that storey's walls, from 383 up, were cut at 368. The game's cursor volumes start 12 to 16 over their
  floor volume's bottom (384 over 368; URB_PoliceStation's 272 over 260) and its slab tops lie 18 to 22 over it.
- **Why ours differed.** A building's own cursor floor starts 2 under the bottom of its floor's box
  (`made_cursors.UNDER`: a surface on the box's bottom reads as that floor), and the Build wrote the floor volume on
  the box itself. So the cursor's floor began 2 under its floor volume, inside the volume of the storey below; the
  cut-out box stood on that storey, reached the floor the cursor stood on, and the game cut that slab at the cursor's
  storey's floor volume's bottom: the slab's top face, kept or cut pixel by pixel.
- **Fix** ([buildings.py](../tools/bake/buildings.py) `DEEP`): a building with `cursorFloors` has each floor volume
  written 12 under its box, bottom and top, and the building volume reaches as far down. The cursor's floor then
  starts 10 over its floor volume's bottom, inside it. What each floor lists still goes by the boxes.
- **How deep.** Tried on the same project at 16, 20 and 12 under. At 20 the storey over the cursor's stayed drawn
  (`LastShownFloor` 3 on the storey whose floor is at 208, the next floor volume starting at 380, 172 over that
  floor); at 16 (176 over) and 12 (180 over) it was hidden. The game's own maps have 174 or more there (the
  outpost's and URB_IndustrialOffice's storeys). So the volumes go no deeper than the cursor's floor needs, with
  room on both sides: 12.
- **Verified** on quick builds of the project with the volumes 16 and 12 under, and a baked one at 16: the cut-out
  box on the cursor's storey (z 288 at 16 under, 292 at 12, over the floor at 208; 672 on the roof at 592), the slabs
  `bShouldCutout False`, no pattern in the framings that showed it, the storeys cut away one at a time
  (`LastShownFloor` 1, 2, 3). One thing is left: a cut outside wall leaves a grey strip along the floor's edge, at 16 under as at 12 (KB-50).
- **Reach.** Every building made with `cursorFloors` (new buildings are ticked) in a build made before this change:
  build again. A building without the tick takes the map's cursor floors and its made slabs' (2 under a slab's
  underside), which can start under its floor volume too: not looked at.
- **Not known.** The rule for the cut-out box's height (one reading of five did not fit the floor volume's bottom +
  104), and at what height over the mask the game draws a cut wall's edge.

### F-282: A made wall's face can show the other side of its look: the slot's material on the opposite face draws as the original
**Verified** (30 November 2026, [EXP-109](experiments/EXP-109-wall-sides.md): a baked build on URB_Bar, played
unattended in the LWR 2.x lab copy).
- **What was done.** The wall sides plan's stage A: a free-form wall's `sides` names which of its look's sides each
  face shows. The Build copies that side's half of the look's recipe onto the face (wall_profile.sided: the outline,
  strips, face slots, splits and face textures, each texture mirrored along the wall about the frame's origin) and
  reads the face's painted colours from the mirrored place on the side it shows (frac_walls.copied_halves). The side
  no longer shown keeps its slots in the mesh with no triangles.
- **Seen.** A copied face draws in the game as the side it copies: the same materials, texture size and upright, the
  paint's variation, lit as any face is, nothing black or missing; after an HE grenade the faces round the break keep
  the copied material, as the wall's own face does.
- **Rule kept.** A wall's ends and its openings' sides draw in the material of the side its face A shows (the
  general path's faces across the wall), so a wall showing side B on both faces has ends in side B's material.
- **Limit.** A side that reaches in past the wall's middle (30 catalogued looks: the UFO and supply ship walls,
  some warehouse walls) crosses itself on both faces at the look's own thickness: refused (`thickness`), with the
  least distance between the faces that takes it; the editor greys that choice out until the wall is that thick.

### F-284: A made wall's face can show a side of another look, of another map too: its materials appended to the copy's draw as at home
**Verified** (30 November 2026, [EXP-110](experiments/EXP-110-wall-faces.md): a baked build on URB_Bar, played
unattended in the LWR 2.x lab copy).
- **What was done.** The wall faces from any look plan: a free-form wall's face may name `{look, side}`. The Build
  shapes that look alone and puts its face on the wall, its material slots after the wall's own
  (wall_profile.faced); the copy's component Materials become its donor's followed by that look's donor's, slot by
  slot (every catalogued wall donor binds all its mesh's slots in its own Materials, all forced exports of its map);
  a look of another map has those materials brought into the map as assets with what they need (transplant.bring,
  tools/bake/wall_faces.py), and the face's paint is read from that look's donor.
- **Seen.** Such a face draws, lights and paints as the look's own face does (the ice cream shop's tiles brought
  from EWI_MeldTutorial, the Bar's other inside wall); round a grenade's break both faces keep their materials; a
  save and a load keep them. An outside wall's material on a face of a wall inside a building cuts down with the
  building, level with the other face.
- **Weight.** Three materials of EWI_MeldTutorial came to 10 objects and 34 KB on URB_Bar, their textures there
  already; a look whose textures the map lacks brings them too (a 1024 texture with its mips is 0.7 to 1.4 MB).

### F-283: The editor draws the ice cream shop's floor-tile blend material black
**Open** (30 November 2026: seen in the editor while making the wall faces plan's mock designs and its face rows;
not looked into further).
- **Seen.** Pieces and made walls in the ice cream shop's inside wall looks (BLDG_MeltTutIntB and the shop's other
  cores, their donors in EWI_MeldTutorial) draw their floor-tile face material
  (`BLDG_IceCreamShop.Materials.FloorTileA_IceCreamShop_BLEND_Destroyed`) flat black in the editor, in the look
  picker's pictures as on a made wall. Its diffuse texture, as the export wrote it, is grey (its swatch averages 166,
  168, 166); the shop's pink plaster beside it draws its real pink.
- **Not known.** Why: the material's family is `building`, its opacity read from the intact and destroyed parts
  (`intact-destruction`); the editor's likeness of that blend may take the destroyed layer. The game is not affected
  (the Build copies the material as it is).

### F-285: A cleared Chryssalid Hive kept its sight point: the line about the shark, then a Chryssalid at the alien turn's end
**Fixed** (30 November 2026: a player's report on a map made on a cleared EWI_ChryssalidHive, a soldier at an upper
window hearing the line about the shark; read offline from the map's script with
[kismet_links.py](../tools/upk/kismet_links.py) and from the built map's actor list; the fix read back from a quick
Build of the same project. Not played.)
- **Seen.** In a build that clears the hive's pieces, effects, lights and triggers, the base map's voice line about
  the shark plays when a soldier sees the middle of the map, and seagulls screech all battle.
- **The line.** The hive has one sight point, `XComSquadVisiblePoint_0`, over where its first shark hangs. Seen, it
  fires `SharkSpotted`, whose listener in the map's own level lights the shark (`SeqAct_SetMaterial` on
  `XComDestructibleActor_352`), starts its emitter, uncovers the place (`SeqAct_AddVisibilityMapViewer`), turns the
  camera and plays the narration, and sets `SharkSpottedOnce`. The talk rule (F-245) kept the point because that is
  more than talk (F-165 counts it among the five that stay). On a map whose pieces are cleared the shark and its
  emitter are gone and the rest still runs.
- **It does not end with the line.** `SharkSpottedOnce` is read at the aliens' turn's start
  (`SeqEvent_OnAlienBeginTurn_0` sets `OutsideSharkLive`), and at that turn's end `SeqEvent_OnAlienEndingTurn_0`
  runs `SeqAct_SpawnAlien_1` at the map's `XComSpawnPoint_Alien_1`, which a clear keeps (spawn points stay), then
  a second narration. So one sighting leads to a Chryssalid dropped into whatever mission the map now plays. With
  the point gone none of this starts: every one of those chains stops at a flag only the sighting sets.
- **Fix.** A clear that takes the pieces as well as the triggers keeps no sight point for what it starts
  ([build.py](../tools/editor/build.py): the clear's `keepSight` empty when the Pieces part is cleared). What a
  sight point watches for stands in the play area and goes with the pieces; one outside the play area still stays
  where the triggers part keeps the outside. A clear of the triggers alone keeps the points as before (the map's
  pieces and its mission are still there). This also matches the Clear map window, which counts every sight point
  among what the part takes. The Meld tutorial's three and the Temple Ship's one go the same way on a map whose
  pieces are cleared: a kept tutorial or Temple Ship mission on such a map loses the steps those sightings start.
- **The seagulls** are not the background sound (the project's own bed replaces the harbour's, read back). The
  hive's three seagull systems (`FX_Environmental_XPack.P_Seagulls_Flying`, `_Active`, `_Stationary`) play
  `SoundParticleObjects.SeagullScreechCue` themselves. Ten of the twelve emitters stand in the play area and go with
  the effects; two flights (`Emitter_77`, `Emitter_78`) stand 226 units past the grid's east edge, and a part that
  keeps the scenery outside the play area leaves them, as it is meant to. That is the map maker's to delete (an
  effect's delete record), not the clear's: on a harbour map they belong.
- **Checked.** A quick Build of the reported project with the fix and the two emitters deleted: the built map's
  actor list holds no `XComSquadVisiblePoint` and neither emitter (the build before held all three).

### F-286: A play started beside another copy's open game ran a lab copy with Documents' settings
**Fixed** (30 November 2026: a player's report that aiming at an alien gave no over-the-shoulder camera, in a play
of a built map; read from that play's log and the lab wrapper's log. The fix has a test; no game run.)
- **Seen.** In one play from the editor the aiming camera stayed overhead. Nothing in the map or the Build bears on
  that camera.
- **What that play was.** Its log lay under Documents, not in the game copy, and its command line was
  `-FROMLAUNCHER -EXEC=<play file>` alone; every play before it that day had `-nostartupmovies -nohomedir
  -forcelogflush` too, and the lab's wrapper logged those and not this one. A hidden run of another copy was open
  at the time, so the editor started this copy's `XComEW.exe` itself, beside it (gamelaunch.py's `beside`), which
  goes round Steam and so round the launch-option wrapper that gives a lab copy `-nohomedir` and its marker's
  arguments. The game then read the profile, options and generated settings of Documents (a profile from months
  before, no Long War Rebalance settings file) in place of the copy's own, and wrote its autosaves there.
- **The camera** is taken to be that profile's options (which option was not read from the profile).
- **Fix.** A start by the game's own program adds what the wrapper would for a lab copy
  ([gamelaunch.py](../tools/viewer/gamelaunch.py) `marker_arguments`: `-nohomedir` unless the marker says
  `nohomedir=false`, then its `args=` lines). An install without the marker starts as before. Launch options a user
  set in Steam by hand are still not passed on such a start.

### F-287: A moved landing took the intro's landed Skyranger with it into the map, where the base map's flight place stands off its grounded Skyranger
**Fixed and verified** (30 November 2026: a player's report with pictures from plays of two projects on LSmallScout_River
with three landing zones of their own; read from `CIN_DropshipIntros`, the map and the Build's reports.)
- **Seen.** After the landing a Skyranger stood over the squad's tiles at the first zone, its wing over the
  soldiers; with the squad landed at another zone it stood there all the same, in the map and far from the squad.
- **The places.** The intro's flight for a map and group goes to a saved place (F-97), hand-set at the
  map's grounded Skyrangers: those stand some 1,000 units past the grid's edge (LSmallScout_River's: 957, 1,071 and
  990 past it, 1,238 to 1,407 behind their landings' frames; the mesh is 1,036 across and 1,669 long). Not every
  place is at its Skyranger: the River's for group 0 is beside the squad, 408 behind the frame, 830 from its
  Skyranger and 127 past the edge; its place for group 2 is at group 0's Skyranger, 7,700 from its own landing; its
  place for group 1 is 280 from its Skyranger.
- **Why it showed.** The Build moves a landing's flight place by the landing's own move, whatever the place. The
  first zone of the projects (a frame 337 units inside the north edge, then 145) took group 0's place to 71, then
  263, past the edge, so half the ship hung over the map; the third zone (the east edge, a half turn from the
  River's west landing) took group 2's place 7,700 the other way, to 386 inside the west edge. Long War flies
  group 0's flight whichever landing the squad takes (F-97), so the ship stood at the first zone every time.
- **The game's own landings**, for the measure (52 landing sets of 30 cached maps): the frame stands 140 to 336
  inside the grid's edge it backs onto, most often 144, or 430 to 725 where the landing is inside the map.
- **Fix** ([intro_copy.py](../tools/bake/intro_copy.py) `move_anchors`, `grounded`, `APART`): given the map, a moved
  landing's place that stands more than half a Skyranger's width (518) from its landing's grounded Skyranger moves
  from the Skyranger's place and yaw, as an entry that saves no place takes them (F-106); a place beside its
  Skyranger moves as before, and so does every place of a landing the project leaves. The Build already moves the
  grounded Skyranger with its landing, so the flight ends on it. On the projects that showed it the three places
  are now 1,093, 1,140 and 1,181 past the grid's edge.
- **Checked.** The bake suite's intro tests (the River's three places, each landing moved and turned: groups 0 and
  2 from their Skyrangers, group 1 as it is, all as they are without the map), and a quick Build of one of the
  projects read back. Played in an unattended run of that build in the LWR 2.x lab copy (out folder `<lab>\hidden-runs\forest-crash-sky`): the squad landed at the second zone with no Skyranger near it, the intro's one Skyranger (`SkeletalMeshActor_2`, based on the rig) stood at group 0's new place, on the ground past the map's edge, and the places it had before were empty.
- **Reach.** A project with landing zones of its own on a map whose flight place stands off its grounded Skyranger:
  build again. URB_Bar's place (287 from its Skyranger) and the others within 518 are untouched. A base map played
  as it is keeps the game's places.
- **Not known.** How many of the 139 saved places stand more than 518 from their Skyrangers (F-97 counted 99 within
  a tile), and what the flight looks like on each.

### F-288: The Build's tile rule gave no cover beside a piece met by its triangles (a hay bale)
**Fixed and verified** (30 November 2026: read off a quick Build of a farm project, whose tiles beside hay bales on
their tiles' middles had no cover, then off CsmallScout_Farm as the game ships it.)
- **Seen.** A Build's tiles near its changes are written by the Build's own reading of the game's tile build
  (F-157). Beside every copied hay bale they read no cover on any side. The same reading run on CsmallScout_Farm
  itself gave its own bales' tiles none either, where the bake has low cover with a climb onto the bale: 130 of
  131 sides lost, and 11 more where the sweep met nothing.
- **Which pieces.** A mesh with no simple box collision is met by its triangles: on that map the four hay bale
  meshes (83 pieces, 632 or 1,264 triangles each, every section colliding) and a metal ladder; URB_Bar has a trash
  can. Most maps have none.
- **Three things were wrong** in [tile_world.py](../tools/bake/tile_world.py):
  - a triangle's front: the game's meshes run their corners clockwise seen from the front, and the normal was taken
    the other way (6 to 20% of a bale's triangles pointed away from its middle). A line from
    above passed through a bale's top, so the climb read as over; a box met a bale's far side from inside;
  - a box was let through a triangle's back. The engine's box check tests both sides;
  - a box's hit took the triangle's own normal. The engine gives the separating axis the contact came on, set
    against the sweep: a bale's side is strands at every angle, the box's small face meets one by its edge, and
    the rule's facing test (0.71) then threw the hit out (facing 0.01 to 0.35 on bales square to the grid).
- **After.** Every straight direction of that map's floor tiles against the bake: 142 of 142 toward a piece met by
  its triangles the same, the 126 tiles whose cover a bale gives the same bit for bit (low, both step-outs, the
  climb onto), 1,627 of 1,629 toward hulls as before. `research/evidence/tile-build-check.py` on twelve maps: the
  farm's cover tiles 89.5% to 98.4% exact, the other eleven unchanged to the digit.
- **What it meant in a game.** The battle's rebuild works those tiles out again by the game's own code, so the
  cover in play was right; wrong were the tiles as read before that rebuild (where civilians and pods start) and a
  marked diagonal tile beside such a piece, which the Build writes for good. An audit of a build's cover read off
  its tiles was wrong beside every bale, which is how it was found.
- **Left.** A box that starts touching a triangle is passed by (not read in the exe).

### F-289: Low scenery that collides with nothing was stood on with its Floor shown off and its other flags off
**Fixed offline** (30 November 2026: a user's report with its project, on Act1_IntroLevel grown from 62 by 19 tiles
to 62 by 35; read offline from the project, the map's export and the Build's code.)
- **Seen.** A body on the street (`XComLevelActor_439`, mesh `GermChryssalidVicGore`), moved into the grown area
  with Blocks walking, Gives cover, Blocks sight and Mouse picks it off: soldiers in the game stood on it. The Flags
  group showed its Floor off (as the map saves it, `bPathColliding` off) with the line that it collides with nothing,
  so no trace meets it.
- **Cause.** The Build's floor for low scenery (F-100): a level actor that collides with nothing and is no taller
  than 32 gets `bCollideActors`, `bPathColliding`, `CollideActors` and `BlockRigidBody` on (`make_walkable`) when it
  is copied or moved into the tile grid, or lies past the map's own far sides on a grid the project grows. The body is
  31.6 high. Only an explicit Floor off stops it (piece flags plan 6.2), and the panel offered none: the Floor was off
  already. The flags themselves were written; walking, cover and sight off made the body collide without blocking,
  and the Floor the Build gave it made it ground.
- **What it reaches.** Across the cached maps the rule's height catches more than ground and pavements: grass and
  bush patches (19 to 23 high), floodlights (24), trash piles, rugs, pallets, skid marks, the body. A copy of one in
  the grid, or one in a grown area, is stood on unless its Floor is turned off.
- **Fix.** One rule for the page, the compiler and the Build (`piece_flags.low_scenery`, `scenery_floor`): such a
  piece is planned on what the Build leaves of it, so the Floor row shows on with the reason, its other settings
  count as taking effect, and Floor off is kept in the project and keeps the piece without collision. The compiler
  warns when walking, cover and sight are all off on such a piece with its Floor on (`flags-scenery-floor`). The
  Build's tests for collision read the export's rule (`collides`: the actor's switch or every mesh component's), where
  they read the actor's switch alone; the pieces that differ (12 on Act1_IntroLevel, a planter and bushes over 60
  high) are not low.
- **Checked.** The reported project compiled: the warning on `XComLevelActor_439` and on no other piece. A Build of
  two copies of the body in Act1_IntroLevel's grid: the one with its Floor on collides with `bPathColliding` on, the
  one with its Floor off keeps none. In the page, on URB_PoliceStation, a 96-square backdrop strip moved into the
  grid shows its Floor on, off once turned off, and on again with the request gone.
- **Left.** The height test still takes some decoration for ground by default; the editor now shows it, and Floor off
  is the way round. Placing pieces on such a piece (`groundAt`) still counts it as no ground.

### F-292: A baked Build stopped on a copy whose mesh covers no texel of its lightmap (Act2_Pier_Asian's flood lights)
**Fixed** (2 December 2026: a user's bug report of a baked Build of a project on a cleared URB_OfficePaper_EWI, made
with 0.8.1; the Build rerun here on main from the report's project, then read offline from its staged map.)
- **Seen.** The Build stopped in its copy step (`native_copy.py`) with numpy's "zero-size array to reduction
  operation minimum which has no identity", in `extra_lights`. The same project's quick Builds had gone through. Main
  stopped the same way.
- **The pieces.** Of the project's 1041 copies, two cover no texel of their lightmap where they stand: copies of
  Act2_Pier_Asian's two flood lights (`XComLevelActor_143` and `XComLevelActor_434`, mesh
  `FloodLight.Meshes.FloodLightA`), brought from that map. Each reads a rectangle of 2 by 2 texels (its lightmap
  coordinates span 0.008 to 0.987 of the rectangle), and no texel centre falls on any of the lamp's 66 triangles. In
  Act2_Pier_Asian itself they are the only two of its 894 pieces with a texture lightmap that do so.
- **Why.** `extra_lights` finds the lights that reach a copy from its mesh's texels at the copy's pose, and took the
  box of those texels with no check that there were any. The relight already leaves such a piece out with its bake
  (`relight.prepare_component`: "covers no texel of its lightmap", `Excluded`, not a failure).
- **Fix.** `extra_lights` returns no light for a component whose mesh covers no texel: there is nothing of it to
  light, and the relight keeps its bake. Lights an edit adds or moves to the copy's place are still listed by
  membership, as for every copy.
- **Checked.** The reported project's baked Build on main with the fix goes through to its package: the relight
  leaves out the two lamps' copies ("covers no texel of its lightmap") and no other piece for that, and fails on
  none. A test on both lamps in Act2_Pier_Asian, as the map's own piece and as one from another map. Not played.
- **Reach.** Every baked Build with a copy of either flood light, into any map, since copies were given their own
  lighting. Quick Builds never read the texels.

### F-157: Terror civilians stand on the map's stored tiles before the battle's rebuild, so a deleted piece's raised floors put them in the air
**Verified** (22 November 2026: a user's report; read offline from the game's scripts and the reported built map;
the fix played the same day in [EXP-92](experiments/EXP-92-civilians-and-copy-patch.md): on the build without it 2
of 18 civilians started in the air, one at the deleted UFO's roof; on the fixed build none of 36 in two battles).
- **Seen.** In a terror mission on a user's CLrgScout_City variant (its UFO deleted, an EXALT helipad copied onto
  the UFO's place, built with 0.6.0 and baked), civilians now and then start standing in the air, at the helipad's
  height beside it.
- **How the game places them.** Terror only (`m_iMissionType` 9): `XGAIPlayer_Animal.InitializeCivilians` calls
  `SpawnCivilians`, which gathers the cover points within 960 units of each alien pod of the battle's pod group
  (`GetGoodCoverPoints_Civilian` with `bForSpawning`: `XComWorldData.GetCoverPoints(pod, 960, 960)`), keeps those
  `CivilianStartPointValidator` passes (ten tiles from the squad's start, outside no-spawn and damage volumes, not
  too near a pod or flanking it) and stands each civilian on a random one's `CoverLocation` (`SpawnCivilianAt`; the
  closest valid place only when that fails).
- **When.** `XGBattle`'s `Starting` state runs `Initing` first, whose `InitPlayers` loads every player's squad, the
  civilians' among them, and only after it `RebuildingWorldData` (`DoWorldDataRebuild` over every
  `XComRebuildWorldDataVolume`; from `LevelCinematicIntro` when the map plays an intro). So the civilians stand on
  the tiles as the map stores them.
- **What the map stores.** A Build leaves a deleted piece's tiles as baked and puts a rebuild volume over them
  (`native_copy.hide_tiles`: "they carry the bake's marks already: no seeds are needed"), for the battle's rebuild to
  clear, which comes after the civilians. In the reported build 3,121 floor tiles still name deleted pieces, all but
  31 in the rebuild's reach; 465 of them carry cover points: 390 on the ground (20 of them under the helipad, inside
  its body), 39 at z 64 to 67 (the UFO's low wings, `XComLevelActor_253` and `_255`, round the helipad, whose top is
  at 66) and 36 at z 414 to 451 (its roof). 58 of the 75 above the ground are within 960 units of one of the map's
  four pods. The tiles round the helipad are the base map's byte for byte: 0.6.0 rewrote none, and main's F-156 step
  only clears the pieces they name.
- **So** a civilian can start on any of them: in the air at the helipad's height beside it (the report's picture),
  on the old roof six storeys up, or inside the helipad. The rebuild then takes the floor away, and a unit already
  standing stays where it is until it moves, as T-47's soldier did.
- **Also.** A moved piece's old place is the same. A new piece's floors come from the rebuild alone, so no civilian
  starts on the helipad's top. The pods' other aliens are put by `GetClosestValidLocation` from `InitPods`, inside
  `InitPlayers` too, so on the same stored tiles (not read further).
- **Also stale for good.** 32 tiles inside the deleted hull kept only bits the rebuild's queue test does not read
  (`0x1000`, sight blocked upward, with the floor record standing room had taken the flag from), so the battle
  never worked them out at all.
- **Fix** (22 November 2026, [`start_tiles.py`](../tools/bake/start_tiles.py)): the Build writes the tiles near its
  changes as the rebuild will leave them. For every tile a rebuild volume reaches that lies near a change (the boxes
  its rebuild volumes were made for, a tile round them, a level under and two over) or round a floor whose piece it
  took out of the level, passes 1 and 2 of the tile build (F-152) run against the built map; a tile whose stored
  state differs gets the result and a seed bit. The battle's rebuild clears a queued tile and works it out afresh
  ([cover-build.md](native/cover-build.md), section 1), so it still has the last word; what changes is what the game
  reads before it. The reported project rebuilt (quick, main): no cover point above the ground on a deleted piece's
  floor (56 within a pod's reach before), the tiles beside the helipad open air, its top a floor (z 66) with cover
  points at its edges, the 32 tiles above seeded; 6,693 of 15,015 tiles written, in 4.0 s. The Build rewrites the
  map's tile data once for this and F-156's clean-up together (`native_copy.rewrite_tiles`).

### F-146: A made wall standing inside a tile row takes those tiles; beside it the cover is the compiler's
**Verified; explained, and the editor says it** (21 November 2026, [EXP-90](experiments/EXP-90-free-form-pieces.md)
run 1, check 1; the cause read offline on 22 November).
- **What**: a free-form made wall (two storeys, 16 thick) along x at y -1111.5, 6.5 from the game tiles' centre line
  y -1105, its start 30.25 off a tile line; a window and a doorway in it.
- **Seen**: the tiles of that row it covers can't be stood on: the one its west part covers (64.75 of 96 of the tile's
  width, the centre inside the wall) and the window's (the window from 72 up); the doorway's tile can, and a soldier
  walked through it. South of it the cover read 50, 30 and 0 at the wall's whole part, its window and its doorway, as
  the compiler's grid crossings (`made_edits.grid_crossings`, `opening_play`) said; a soldier walked past its end (the
  game put him 44 off his tile's centre against the wall's end). A grenade later opened the window's and the west tile.
- **So**: a wall drawn off the tile edges, over a tile row's centres, takes that row's tiles and gives cover to the rows
  either side, as a wall on the tile edge does to its two neighbours; its window is a tile no one stands on, and no unit
  was seen to vault through it (the compiler's `climb` reading assumed a wall on a tile edge).
- **Why**: the game's tile rebuild takes a tile wholly, with no floor and no one standing there, when a piece's
  collision meets a box 40 by 40 round the tile's centre from 60 to 92 over the level's bottom (the occupancy's small
  call, [native/cover-build.md](native/cover-build.md) section 2). The wall's faces (y -1119.5 to -1103.5) reach over the
  row's centre line, so they meet that box in each tile of the row it stands over; under its window it stands to 72,
  so the window's tile is taken; its doorway (to 160, and wider than the box) leaves the box clear, so that tile is
  stood in and walked through. A vault (the tile rebuild's ClimbOver) goes between two tiles over a low piece on their
  shared edge; a window over a tile no one stands on has no such pair of tiles, so no unit vaults through it. The cover
  sweeps from the tiles either side (124 long, 44 to 60 up, and the high one at 96) cross the wall as they cross a wall
  on the edge, so the cover there is the opening's, as read.
- **What the editor does** (22 November, offline): `made_edits.row_tiles` (walls.js `rowTiles`) finds where a
  free-form wall stands over a tile's middle; `opening_play` (`openingPlay`) reads an opening there as its own tile,
  free when it clears that box, else taken, and never climbed through; the opening's words say so ("Its tile is taken,
  as the wall stands over the tile's middle"); the compiler notes `wall-in-row` (the tiles it takes and gives cover
  beside) and warns `wall-doorway-low` with that reason for a doorway that leaves no room in its tile. A wall on the
  tile edges reads as before. The box's height is read over the wall's floor (a unit from the level's bottom on the
  ground), and its reach along a turned wall as along the wall (exact for walls along the axes). Not played since.

### F-147: A made floor is a tile's floor only where it covers the tile's centre
**Explained: the game's own rule; the editor says it** (21 November 2026: seen in [EXP-90](experiments/EXP-90-free-form-pieces.md)
run 1, check 2; the cause read offline the same night from the built package and the native code notes).
- **What**: a free-form made upper floor 230.5 by 170.25 (top 194) off the tile lines, standing alone outdoors.
- **Seen**: over the tile it covers whole the cursor landed on its top (z 258) and a soldier stood on it (z 264); over
  tiles it covers 29% and 24% the cursor landed on the ground, and the soldier ordered from the floor onto the 29% tile
  went down to the ground. With a soldier standing under the floor the cursor stayed on the ground at every storey.
- **Why**: the game's tile rebuild looks for a tile's floor with one line down through the tile's centre
  ([native code notes](native-code-notes.md), "Where a tile's floor and cover are looked for"; F-82), so a made floor
  is a tile's floor only where it covers the tile's centre. Nothing of ours rounds it to tiles: in the package the
  floor's collision is its exact shape (four boxes round its hole, x 0 to 230.5, y 0 to 170.25, 192 to 194 up), and its
  cursor floors are its footprint's box exactly (x -1840.25 to -1609.75, y -1103.5 to -933.25; floor 2 from 190 over
  it, from 210 round it). The 29% tile's centre (-1681, -913) is 20 past its edge at -933.25 and the 24% tile's
  (-1585, -1009) 25 past its edge at -1609.75, so the line there finds the ground. Across a straight edge a tile is floor
  when the floor covers more than half of it; this floor is floor on 2 tiles and covers 10 more in part.
- **A turned floor** (check 5, 20 degrees; its numbers in [EXP-90](experiments/EXP-90-free-form-pieces.md)): its
  collision is one box 288 by 192 turned with it; its cursor floors were the box round it (`XComCursorVolume_32` to
  `_35`, x -466.17 to -129.87, y -1440.25 to -1161.325: floors from 0, 190, 402 and 594, where the map's round it
  break at 210). By the same rule it is floor on 5 tiles and covers 7 in part. The readings: (-337, -1297) and (-433,
  -1297) have their centres on it, and the cursor read its top; (-433, -1393), its centre 14 off it and 34% of the tile
  under it, is no floor (a soldier sent there went to the ground), and the cursor read about its height there once,
  aimed from the north-east, where the mouse's ray meets its top inside that tile's square before the ground (outdoors
  the first walkable hit along the ray is picked, F-135; the reading, z 262, is 4 over its top's), and the ground aimed
  from it; (-145, -1201) (13%) and (-433, -1201) (5%) read the ground. So the readings are those of tiles it covers in
  part, as at any made floor's edge; none shows the box's corners themselves, where the made floors' break at 190
  against the map's 210 moves nothing standing in the car park. The Build now gives a turned floor's cursor floors in
  steps, a box round its part of each tile it reaches (12 for this floor, the area beside it from 38,507 square units
  to 13,587), so they stay over it. Played in EXP-90 run 2 (22 November): the readings are run 1's (its top over the
  two centre-covered tiles, the ground over (-145, -1201) and (-433, -1201), and over (-433, -1393) z 262 aimed from
  the north-east, the ground aimed from the floor), so the steps change nothing a player sees there, as expected; a
  soldier on it stood at z 264.
- **What the editor does**: the compiler notes `slab-edge-tiles` for a made floor covering tiles at its edge in part,
  short of their centres (no floor at its height, the tiles named), and `slab-turned` (a note now) how many boxes a
  turned floor's cursor floors stand in; the Floor section's line says "floor on N of M tiles" and its notes why; the
  tile grid round a picked made floor fills the tiles it is floor on and outlines the others
  (`tools/bake/made_cursors.py` `tiles` and `steps`, `web/floors.js` `slabFloorTiles` and `slabSteps`, with shared cases).
  Not played since.

### F-148: The train station's far gable never hides with its roof: the map saves it with no collision
**Verified** (22 November 2026: a user's report of the piece staying drawn while the rest of the roof hides, the
building's boxes stretched over it; read offline from the install's `URB_TrainStation`. Fixed 28 November by a
per-piece setting; the Build's listing read back offline; played in
[EXP-103](experiments/EXP-103-long-blocker-and-hiding-gable.md): the ticked far gable hides and shows with its floor
as the near one does).
- **What**: the station's roof ends in two gable walls, both `URB_TrainStation_FRAC.Meshes.TrainStationWallC` (2,982
  wide, 332 high, `bCutoutMask` on). `XComLevelActor_203` (y -2064, z 665) is listed on the building's top floor
  (`XComBuildingVolume_2`, floor index 2, z 640 to 1088) with the roof frames, and hides with them.
  `XComLevelActor_201` (y 4272, z 645) is on no floor's list, so nothing hides it; the game shows the same.
- **Why**: the map saves `_201` with `bCollideActors` and `bPathColliding` off on the actor and `CollideActors` and
  `BlockRigidBody` off on its mesh component; `_203` saves none of them. The game's editor lists the actors that touch
  a floor volume, and an actor that collides with nothing touches none (F-87, F-104), so the map's own bake left it
  out, though the top floor's box (y -2096 to 4416) holds it. It stands 48 units past the play area's end (the tile
  grid ends at y 4224), which is likely why its collision is off. The camera's cut-out box goes by touching too
  ([building-cutaway.md](native/building-cutaway.md)), so it can't cut it out either.
- **In the editor**: the Build's rule is the game editor's and skips a piece that collides with nothing
  (`buildings.rule`), so a larger box changes nothing; the editor draws it as the game does (no floor hides it).
  Nothing in the editor lists a piece by hand or gives it collision.
- **A way round now** (not played): delete `_201` and put a copy of `_203` in its place (240, 4272, 645, unturned);
  the copy collides, so the rule lists it on the top floor.
- **Hiding itself needs no collision**: a listed piece hides through its floor component alone, and the maps list
  pieces that collide with nothing through their floor volumes' inclusion lists (80 in the cache's exports, 76 of them
  on TempleShip). So a per-piece setting of the floor a piece hides with, the Build writing the entry, would cover
  this and the other backdrop pieces inside a building's boxes (six more on this map: the sky dome and the five
  `TrainStationLowerWalls`).
- **Fix** (28 November): a piece's state, not a sixth flag (a listing is no actor property): `hidesWithFloor: true` on
  an override or an added record (project schema 11), set by **Hides with its building's floor** under the Flags
  group's five rows. The tick is offered for a piece of a class a floor lists that collides with nothing and stands in
  a building floor's boxes; for one that collides it shows ticked and greyed (the rule lists it anyway), and greyed for
  one in no building floor. The compiler sends one of the map's pieces where it stands to the native edit's
  `floorListings` lane and marks a moved or added copy (`hidesWithFloor`), with notes for a piece in no building floor
  (`floor-listing-none`) or one that collides (`floor-listing-collides`). The Build's rule skips its collision test for
  such a piece (`buildings.rule`, forced): in a building made from nothing or edited in place it is listed by the rule,
  the map's saved listing carried where it has one; in the map's other buildings `native_copy.list_forced` appends its
  entry (written from its fields, F-234) to the floors the rule gives, where the building lists it nowhere. Only that
  floor's list grows: no volume, tile or light changes. The editor's cutaway hides it with its floor the same way
  (floor_listings.js). Checked offline: URB_PoliceStation's `XComLevelActor_170` (no collision, in
  `XComBuildingVolume_2`'s floor 0) listed there where it stands, a copy of it marked listed where it stands, an
  unmarked copy listed nowhere, the building's boxes and the map's other buildings as they were; headless on a test
  server, the tick, its record, its undo and the cutaway's listing. The train station's far gable (`_201`) gets floor
  2 by the rule (it touches only that floor's box).

### F-149: A tile the battle rebuilds loses its diagonal cover, so a build lost it wherever its rebuild volumes reached
**Fixed: verified in the game for the tiles an edit's own tiles do not hold; the tiles they hold since stage D2
(F-155)** (22 November 2026: a user's report that maps saved in the editor lose diagonal cover; read offline from the install's
maps and four builds with [`diagonal-cover.py`](evidence/diagonal-cover.py), the counts in
[`diagonal-cover-2026-11-22.json`](evidence/diagonal-cover-2026-11-22.json); three hidden runs of a grown
CSmallScout_Farm the same day, the tiles read from each run's save: the build as it was, a first fix that failed,
the fix).
- **What diagonal cover is**: a tile whose cover flags carry `0x10000` (COVER_Diagonal) gives cover along the four
  diagonals, for a unit standing in the corner of a slanted wall. A map marks such tiles with `XComCoverSeed` actors
  (`bDiagonalCover`); the map's full build, in the game's own editor, writes the flag on each seed's tile before it
  works the cover out ([cover-build.md](native/cover-build.md), section 1).
- **Where the game has it**: 19 of the install's maps carry it in their bake, 4 to 34 tiles each (299 in all), a seed
  in every one: the large scouts (19 to 34), the Overseer maps (19), CSmallScout_DirtRoad, CSmallScout_Farm and
  LSmallScout_Rivervalley (8), the supply ships (4), EWI_ChryssalidHive (16); on the ground and on upper decks (levels
  0, 2, 5 to 7 and 9). Five maps have seeds and no such tile in their bake (CSmallScout_Badlands, _Marshlands,
  _Quagmire, _Roadhouse, LSmallScout_River): they play without it as the game ships them.
- **Why a build lost it**: the tile rebuild a battle runs when it starts, for each `XComRebuildWorldDataVolume`
  (`XGBattle.DoWorldDataRebuild`), clears each tile it takes (static flags, cover flags, floor data, cover location)
  and works it out again from what stands there. The pass that reads the seeds is the full build's alone, so the flag
  does not come back. A build keeps the map's seeds and its baked flags (CSmallScout_Farm's 8 are in every build
  read); it lost them in the battle, where its rebuild volumes reached:
  - **a grown grid** (Map grid) got one volume over the whole grid (`shell.py resize`): every diagonal tile of the
    map;
  - **a cleared map** gets one too, and its seeds are taken out with the pieces (`native_copy.CLEAR_OUT`), which is
    right: the walls are gone;
  - **a copy, a made piece, a cover block, a deleted or moved piece, a moved mission object** got a volume over their
    tiles, and the battle rebuilds much further than the volume's box: its brush's sphere times its largest scale
    (F-150). The farm's ladder build's volumes, over 4 by 5 tiles and seven levels, reached 36 tiles from their
    centres and took the scout's four west diagonal tiles some 30 tiles away (its save: those four without cover, the
    four east ones, past the reach, with theirs); the farm's EXP-25 build's volumes reach all eight.
- **In the game, before the fix** (`CSmallScout__Farm_ec8f`, CSmallScout_Farm grown from 67 by 70 by 17 to 67 by 91
  by 18, LWR, a save at turn 1 before any unit moved): of the 8 baked diagonal tiles none has `0x10000` and none has
  any cover entry at all. So a rebuilt diagonal tile gets no cover, not the straight cover the native reading
  expected. The cover sweep's facing test explains it ([cover-build.md](native/cover-build.md), section 4, step 2): a
  hit counts when `|normal · direction|` is 0.71 or more, and a wall at 45 degrees gives 0.7071 to every straight
  direction, which is why such corners need the flag at all. Each also lost its pathing bit toward the hull
  (`0x43a824` to `0x43a820`, `0x53a830` to `0x53a820`). A soldier put on tiles (49, 22, 0) and (51, 20, 0), the
  scout's intact north-east corners (by the console's teleport, then walked there by an ordered move), read
  `m_bInCover` False, `m_iCurrentCoverValue` 0, `CurrentCoverPointFlags` 0 on each, both ways, and the pictures
  showed the empty shield; the Sectoids the move revealed read `m_bInCover` True on their tiles.
- **The fix**: a rebuild volume whose reach would take a diagonal tile that its own box does not hold is made as
  several smaller volumes that take the box's tiles and none of those, nor the two tiles over each (their
  standing-room marks are the floor tile's): `native_copy.add_rebuild_volume` with `rebuild_spares`, the volumes
  worked out by [`rebuild_fit.py`](../tools/bake/rebuild_fit.py) and placed by the sphere the game reads
  (`reach_box`). A grown grid's whole-map volume leaves every diagonal tile out. A volume that reaches none is made
  as before. The farm's grown build has 20 rebuild volumes in place of 3, and the Build's reading of the battle's
  work (`rebuild_order`) is the old build's less those 8 tiles.
- **What the fix leaves**: a diagonal tile **inside** an edit's own box was rebuilt and lost its cover. The box is
  the tiles the piece crosses and the ring of one tile round them, with a quarter tile's margin. Since stage D1 of the
  diagonal cover plan (22 November 2026, F-152) a tile in the ring, next to the change and not under it, is left out
  of the rebuild too and written by the Build (`diagonal_keep.py`: its blocking bits, its diagonal cover and its links
  worked out against the built map; the record's `diagonalCover`, the volume's `diagonalWritten`). Since stage D2
  (F-155) a tile the change stands on is left out too and written whole (`diagonalWhole`), and a copied or moved
  slanted wall carries the map's marks to its new place; a made wall or a turned cover block gets the corners the
  finder takes. What a volume made without the change's boxes still takes (a ladder's tile volume, a cleared map's
  whole-grid volume) is named `diagonalRebuilt`.
- **In the game, after the fix** (the same project built again, a save at turn 1): 7 of the 8 tiles have their baked
  static and cover flags unchanged. The eighth, (41, 10, 0), was rebuilt by the game itself: a Meld canister stood at
  (1295, -2737), tile (39, 8) (read in the running game), and its rebuild, 288 units each way, takes tiles 36 to 42 by 5 to
  11: (41, 10) and not (39, 12).
  Soldiers put on (49, 22, 0), (51, 20, 0) and (41, 22, 0), by teleport and then walked off and on again, read
  `m_bInCover` True and a cover value of 50 each time, the pictures showing the full shield; on (41, 10, 0) False and
  0. A second save after the moves reads the 8 tiles the same.
  Across the whole map the two battles (the build before the fix and after) differ from their bakes on the same
  tiles but for the scout's corners and their neighbours (11 tiles the first battle changed and the second left) and
  for a few clusters of three by three tiles in different places (what each battle placed at random): the fix
  takes nothing else out of the rebuild. A soldier walked nine tiles
  into the grown strip (y 3407, then 3695), so the new area is still worked out.
- **In the game, a tile the Build wrote** (stage D1, a hidden run the same day: CSmallScout_Farm with a wooden barrel
  copied onto (38, 12, 0), beside the corner (39, 12, 0), which the Build kept out of the rebuild and wrote; LWR):
  two soldiers on (39, 12, 0), teleported and walked on, read `m_bInCover` True, value 50,
  `CurrentCoverPointFlags` 0x10004 four times, the written cover; one step east they read no cover. The saves at
  turn 1 and after the moves hold all eight corners with their written or baked flags. A soldier ordered onto the
  barrel's tile did not move; whether one walks round the barrel was not read (a Sectoid took the tile past it).
- **A first fix failed in the game**: its volumes were sized by the diagonal of their boxes, the Build's reading of
  a volume's reach until then, and on the farm each reached 8.6 times further; all 8 tiles were rebuilt again. The
  failure is what showed the rule (F-150).
- **The game does it to itself too**: the same rebuild runs round a Meld canister and a radar array at the start
  (288 units each way), round a door that opens and wherever something is destroyed (read from the scripts; the
  canister's seen in the run above). A map's own diagonal cover is lost that way in the game as shipped, wherever
  that battle's canister lands by a slanted corner.
- **Known bug** [KB-14](../KNOWN-BUGS.md), for what the fix leaves.

### F-155: The Build writes a whole tile as the game's build would: every seeded tile of the install's maps comes back as baked
**Verified in the game** (22 November 2026: diagonal cover plan, stages D2 and D3, and a hidden run of a farm build;
[`whole-tile-check.py`](evidence/whole-tile-check.py) over the 97 base maps, the record in
[`whole-tile-2026-11-22.json`](evidence/whole-tile-2026-11-22.json); the writer in
[`diagonal_keep.py`](../tools/bake/diagonal_keep.py); the Build's tests in `test_native_copy.py`, DiagonalCoverKept).
- **What**: a tile worked out whole from a map's pieces, as the game's full build makes it: pass 1 (occupancy,
  floor), pass 2 (standing room, cover, the blocking bits; F-152, F-153), the link step and the ladders (F-154), the
  tiles round it as the battle will have them (worked out where its rebuild takes them, the bake's elsewhere). A
  seeded tile is worked out as the build works one out: its four diagonals only.
- **Seen, on maps nobody changed**: of the 299 tiles with diagonal cover on 19 maps, all 299 get their static flags,
  cover flags, cover location and links back exactly, 293 their floor records too (the six others name the other of
  two ground pieces whose faces lie at the same height, on the three supply ships). Of 3,840 floor tiles picked at
  random (40 a map), 3,440 come back whole (89.6%): static flags 97.6%, cover 98.7%, cover location 95.7%, floor
  records 93.4%, links 98.9% (the misses are F-152's and F-154's).
- **What the Build does with it**: a seeded tile a change stands on is kept out of the battle's rebuild and written
  whole (`diagonalWhole`). A copy or move of one of the map's own pieces carries the map's marks: a tile it stands
  on whose place on the original had diagonal cover is written with it where a diagonal still gives cover there
  (`newCorner: carried`), and the wall's other tiles get none, as at home. A piece with no place of its own in the
  map (made from numbers, a cover block, a piece from another map) gets the corners the finder takes (F-153;
  `newCorner: found`, a free-standing wall on both its faces). A rebuild volume that would reach a new corner is made
  as several that do not, in its place in the level's list (`refitted`).
- **On the farm** (`test_native_copy.py`): the scout's hull chunk moved onto open ground carries its two seeded
  corners there ((45, 42, 0) and (47, 40, 0), cover toward the east as at the scout); a 45-degree cover block gives
  four found corners; the chunk hidden with the inner hull layer behind it leaves the corners open ground with the
  seed's flag alone, as a full build would; a barrel on a corner fills it (no floor, the seed's flag alone).
- **In the game** (a hidden run the same day, LWR: CSmallScout_Farm with the hull chunk XComLevelActor_3 moved onto
  open ground, built before the carry rule, so the finder decided the chunk's tiles and its inner face was written
  too; saves at turn 1 and after the moves): soldiers walked onto each written tile read `m_bInCover` True, value 50
  and `CurrentCoverPointFlags` equal to the written cover flags, the diagonal bit included: (45, 42, 0) and
  (47, 40, 0) at the new place 0x14404, walked in, out and back in; the inner face's (45, 41, 0) 0x11101 and
  (46, 40, 0) 0x12202; at the scout, the whole-written (39, 12, 0) 0x10404 (in, out, back in) and (41, 10, 0)
  0x14004. A step off read no cover ((48, 40), (40, 12)), or the map's own half cover where a piece stands beside
  ((44, 42), as in the game's map). The written tiles' links carried every walk; both saves hold the six tiles as
  written.
- **Since 23 November 2026** the finder decides nothing in the Build (it took door openings for corners, KB-20):
  a piece with no place of its own in the map gets diagonal cover where the project marks it, and the project's
  marks are written whole with the same writer, along their marked corners only (`mark_cover`; a marked corner with
  no wall gets cover as marked). The tests on the farm (`test_native_copy.py`) mark a turned cover block's corner,
  two corners with one against nothing, a map's corner turned and one taken away.
- **Since 23 November 2026, later the same day, the editor carries the marks** (export 40): the cover rule names each
  marked corner's wall piece (`mark_walls.py`), the page moves a mark with its piece, turns it with a quarter turn,
  takes it away with a delete and gives each copy one, and a piece of another map brings the marks it gives at home
  (the library's piece record 11). A project of schema 7 saves them, and its Build carries none of its own
  (`pageCarries`): it writes the marks the view shows. On the farm, a copy of the hull chunk placed where the Build's
  own carry put its corners, (45, 42, 0) and (47, 40, 0), gets the same two tiles from the page.
- **Left**: a volume made without the change's boxes (a ladder's tile volume, a cleared map's) still rebuilds what it reaches; the
  game's own rebuilds during play take a written tile like one of its own (F-149).

### F-154: The neighbour links read from the exe: 99.96% of the bakes' links worked out, every typed link
**Verified offline over the install's maps** (22 November 2026: diagonal cover plan, stage C2;
[neighbour-links.md](native/neighbour-links.md), the reading of `0x905780` and its callees from the exe copy;
[`neighbour-links-check.py`](evidence/neighbour-links-check.py) over the 96 base maps with a level volume, the record in
[`neighbour-links-2026-11-22.json`](evidence/neighbour-links-2026-11-22.json); the rule in
[`tile_links.py`](../tools/bake/tile_links.py)).
- **What**: each floor tile's Neighbors (its links to the tiles round it, with their kinds, costs, positions and path
  objects) and the static bits the same step writes, worked out from the map's baked tile data and its pieces.
- **Seen**: 2,139,524 of 2,140,357 baked links (99.96%) the same in target, cost, kinds, path object and positions to
  0.1 unit; 324,522 of 325,914 tiles' whole lists the same, in order; every one of the 94,766 typed links (ClimbOnto
  16,775, ClimbOver 3,992, DropDown 37,947, JumpUp 19,347, WallClimb 14,637, KickDoor 1,172, ClimbLadder 896); bits
  0x100000 (176,630 tiles) and 0x200000 (20,538) exact on every map. 26 maps identical; the lowest
  URB_ConvienienceStore_Terror, 99.43%.
- **The rule**, in short: dz -1, 0, +1 outside, the eight directions inside; a plain link where the target has a
  floor, neither tile's pathing bit blocks, the tile above has no bit that way (and the tile is not on the top level),
  a step across levels joins a ramp or parallel floors under 32 apart, and a diagonal's sweep (a box 24 by 24 by 4,
  24 over each floor) meets nothing; the typed links from four callees (climbing from the cover step's climb bits,
  doors from interact points and lines, drops down the neighbour's column, jumps up the columns), then the ladders.
- **What it corrects**: the runtime rebuild makes typed links too (the same function: native-code-notes.md said plain
  only); a ladder takes only the first DropDown of its top tile; a ladder's height is its component's Bounds' (the
  editor's tools/viewer/ladders.py was 0.1 to 33 units short; since 28 November 2026 it counts from the actor's place as
  the game does, and is up to 0.13 short: the collision's box, not in the export); bit 0x100000 does not test the tile's own floor and its
  reads wrap at the grid's +X edge.
- **Left**: 1,815 diagonal sweeps of 1,111,854 disagree (pieces tile_world does not model: bushes saved without
  collision, skeletal meshes, fracturing pieces' fragments; and slope faces the bake's sweep passes); four links into
  AlienBase02 (58, 19, 6); the units' part of the rule (runtime only) read, not checked.
- **What it is for**: the Build can now write a whole tile (stage D2 of the diagonal cover plan).

### F-152: The tile build's static flags worked out from a map's pieces match the bake on 98.3% of tiles; four things the exe reading lacked
**Verified offline over the install's maps; one stage of the plan rests on it** (22 November 2026: diagonal cover
plan, stage C2; [`tile-build-check.py`](evidence/tile-build-check.py) over the 96 base maps the install lists, regions
round the marked tiles and three sampled boxes a map, the record in
[`tile-build-check-2026-11-22.json`](evidence/tile-build-check-2026-11-22.json); the passes in
[`tile_build.py`](../tools/bake/tile_build.py)).
- **What**: passes 1 and 2 of the game's tile build ([cover-build.md](native/cover-build.md), sections 2 and 5:
  occupancy, floor, standing room, the cover step, the twelve blocking bits) run on regions built from nothing, each
  tile set beside the bake.
- **Seen**: 195,436 of 198,802 tiles have the bake's static flags bit for bit (less the bits these passes do not make:
  the 2-by-2 bit, the drop bit, the edge bits, water). 39,812 of 42,814 floor records have the bake's place (0.1
  unit) and floor piece, 40,643 its place; 5,999 of 6,418 straight cover tiles the bake's cover flags and location.
  The weakest maps are URB_HighwayFallen (60% of its tiles) and URB_Highway1 (78%), not looked into; on
  CsmallScout_Farm about 17 tiles under the scout's roof keep the floor of a roof placed 9 units lower than the map
  places it now (a bake older than the roof's last move).
- **What the reading lacked**, found from the bake's occupied tiles and floor records (the exe was not read for any
  of it):
  - **A check that starts inside a solid.** A box sweep meets a convex solid at once when the solid's face behind it
    is nearer than the face ahead (it moves deeper), its normal the face behind's, and passes through moving out:
    on the farm, 18 of 18 blocked directions of three occupied tiles. A line meets it at once whichever way, its
    normal straight back along the line (a floor found at the line's start: (41, 6, 0)'s floor is 30 over its
    position, as the line starts). A line that starts inside a box element (KBoxElem, a routine of its own) passes
    through it on most maps; taking it as a hit there too put the highway maps right (URB_Highway1 from 78% to
    100%) and the rest wrong (all maps from 98.3% to 95.4%, 3,772 floors the bake lacks). Over four maps, of the
    floor lines starting inside a box element, 1,490 have the bake's floor at their start and 12,544 have none,
    with no split by which face is nearer: not read. The cover step's floor under its location meets a box
    element it starts inside (F-382).
  - **"Something near" (0x20000) is on every tile** but a PathBlockingVolume's: the octree query always meets the
    level's volumes that span the grid (the level volume, the cursor volumes). All of URB_Bar's 24,336 tiles have
    it but the 4 under its two PathBlockingVolumes, whose flags are 0x803F and nothing else.
  - **UWorld's line check of the cover and floor steps (0x860C0) meets only `bWorldGeometry` actors** (F-153's
    debris, saved with it off by its archetype inside the map).
  - **The step-outs' floor test and the visiting order** (F-153).
- **Links are not worked out from the flags**: a floor record's plain links (to the 8 tiles round it, a level up or
  down) never exist without a floor on the target and no pathing bit toward it (0 exceptions in about 55,600 on
  URB_Bar, CsmallScout_Farm and URB_PoliceStation), but that rule gives about 3% links the bake lacks, with the same
  flags and heights as links it has: the neighbour step (0x905780) traces geometry. Read since: F-154.
- **What the Build does with it** (D1, F-149): a diagonal tile next to a change is written by the Build from these
  passes rather than rebuilt by the battle.

### F-153: The game's cover rule worked out from a map's pieces gives its marked tiles' diagonal cover exactly; where the marks go is the designers' choice
(Numbered F-151 in commit b8b4fa6; F-151 is the large map files', recorded first.)
**Verified offline over the install's maps** (22 November 2026: diagonal cover plan, stage C1;
[`diagonal-finder.py`](evidence/diagonal-finder.py) over the 97 base maps the install lists, the record in
[`diagonal-finder-2026-11-22.json`](evidence/diagonal-finder-2026-11-22.json); the rule in
[`tile_rule.py`](../tools/bake/tile_rule.py), the pieces and sweeps in [`tile_world.py`](../tools/bake/tile_world.py)).
- **What**: the cover step of the game's tile build ([cover-build.md](native/cover-build.md), sections 3 and 4) run
  against each map's own pieces, with the map's baked static flags and floors as its inputs: on the tiles the
  designers marked with cover seeds (the bake's 0x10000), the diagonal cover the build gives them; on every tile, a
  finder for tiles to give diagonal cover to.
- **The rule matches the game**: of the 299 marked tiles on 19 maps, the 293 the build works cover out on all get
  the baked cover flags bit for bit (directions, low, both step-outs, climbing) and the baked cover location to 0.15
  unit. The other 6 have no floor of their own (fully occupied): the seed sets the flag and no cover is worked out.
- **Two things the reading did not have, found by the misses**:
  - the build's second pass visits tiles x fastest, then y, then z, and takes a tile's floor away (standing room)
    just before that tile's cover step. A step-out's floor test on a neighbour not visited yet sees the floor its
    first pass found. Four of the farm's step-out bits came out only with that;
  - UWorld's line check of the cover step (flags 0x860C0) meets only actors that are `bWorldGeometry`. The farm's
    wall-cap debris (`ARC_AlienCoverDebris_DestroC`, an archetype inside the map) saves it off, and the floor line
    under a cover location passes through it to the ground.
- **The marks are not a rule**. On every tile a diagonal passes on, marked against unmarked (counted again with
  F-152's engine; the first count differed by a few unmarked tiles):

| Condition | Marked (of 289) | Unmarked |
| --- | --- | --- |
| no straight cover | 268 | 2,773 |
| and the tile partly occupied (the wall crosses it) | 245 | 440 |
| and the wall at 45 degrees (facing 0.999) | 245 | 114 |
| and high cover (the finder) | 245 | 111 |
| partly, 45 degrees, high, straight cover or not | 250 | 256 |

  The unmarked ones in the finder's row are the same kind of corner on the same UFO maps: small scout columns
  (`SScout_ColumnARev`), large scout door frames and walls (`LSIntWall_192_Door`, `LSCornerDoorFrame`), energy
  fields, supply ship columns, the Abductor maps' hull columns (none marked on any Abductor map). The marked ones it
  leaves are the large scouts' roof edges (low cover, 0.961), the supply ships' corner ramps (0.98, straight cover
  there too) and the Chryssalid hive's whale boat.
- **Seeds that baked to nothing**: 50 of the 351 seeds stand under the grid (their tile is level -1), all of those
  of CSmallScout_Badlands, _Marshlands, _Quagmire, _Roadhouse and LSmallScout_River, which is why those five scouts
  have no diagonal cover as the game ships them; two more (Act2_Pier, URB_Bar) save `bDiagonalCover` off.
- **So, for the Build**: a tile nothing of a project changes keeps its bake (the designers' marks as they are, the
  five scouts without). The finder's condition (the fourth row) decided, from 22 to 23 November 2026, only for tiles
  a project's own pieces stood on: a corner of the kind the designers usually marked, where the straight rule gives
  no cover at all. Since 23 November it decides nothing (KB-20, below): the finder lives in the research script, and
  a project marks its diagonal cover by hand.
- **The unmarked tiles by kind** (23 November 2026, after a user's report of cover in a UFO door, KNOWN-BUGS.md KB-20;
  counted from the same record): of the 111, 25 are door openings (the tile between a door's two jambs, on 11 large
  scout maps), 31 are further tiles along a slanted wall the makers marked elsewhere (energy fields 20, inner walls
  11), 52 are columns (small scouts 27, supply ships 15, Abductors 10) and 3 are odd ones. What tells a door
  opening: two opposite diagonals pass on 17 of the 25 and on none of the 245 marked tiles the finder takes, and its
  face lies 37.8 to 46.4 from the tile's middle where a marked tile's lies 46.6 to 65.2. Both step-outs are free on
  80 of the 111 and on 10 of the 245 (small scout columns and a crash corner). So two conditions (no two opposite
  diagonals, the face no closer than 46) would drop 30 unmarked tiles, the 25 door openings among them, and no mark,
  by a margin of 0.2 unit, and 81 unmarked tiles would stay: the finder is to leave the Build and diagonal cover to be
  placed by hand.
- **Inputs not read** (none met on a marked tile): pieces of streamed levels, pawns, PathBlockingVolumes, terrain,
  a fracturing piece's lost fragments. Over the 97 maps the world reading met 371 per-triangle meshes, 55 cover
  pieces without a BodySetup and 4 sphere or capsule elements.

### F-150: A rebuild volume reaches its brush's sphere times its largest scale, not its box's diagonal
**Verified against a battle's save; the Build's reading corrected** (22 November 2026: found when F-149's first fix
failed in the game; read off the save of EXP-22's farm build; [`rebuild-reach.py`](evidence/rebuild-reach.py) over the
install's base maps, [`rebuild-reach-2026-11-22.json`](evidence/rebuild-reach-2026-11-22.json)).
- **What**: the battle rebuilds, for each rebuild volume, the cube its bounds' centre ± its bounds' sphere radius
  (`XGBattle.DoWorldDataRebuild`). The Build took that radius to be the diagonal of the volume's scaled box
  (`native_copy.volume_sphere`, and through it `rebuild_order`, `ladder_order` and the single-tile volume's "radius
  24").
- **Seen**: the farm's ladder build clones its volumes from a slab-shaped volume of the map (brush half-size 1008 by
  1008 by 96, sphere 1428.8). Its three copy volumes are stretched over boxes of half-size 200 by 248 by 232: scales
  0.198, 0.246 and 2.417. By the box's diagonal their radius is 394, 4.1 tiles. In the save of its battle the map's
  edge tiles (a rebuilt edge tile loses its edge marks, so it shows) changed along y 0 for x 0 to 47, along y 69 for
  x 0 to 42 and along x 0 for every y, on levels 1 and 2. That is the cubes of radius 3,453 (36.0 tiles), 1428.8
  times 2.417, about the volumes' centres at x 12.0 and x 7.0, to the tile. The scout's four west diagonal cover
  tiles (x 39, 41) lost their cover and the four east ones (x 49, 51) kept it: the same line.
- **Why**: the engine moves a component's bounds with its transform (UE3's `FBoxSphereBounds::TransformBy`): the
  box is transformed, the sphere's radius is multiplied by the largest scale of any axis, and nothing brings it back
  down to the box. A flat brush stretched upward gets a sphere many times its box.
- **How far off**: for a box of 3 by 3 tiles, four levels up from the grid's bottom (diagonal 254, 2.6 tiles), over
  the 95 base maps with a volume to clone: 1.6 to 77.7 tiles from the centre, 5.1 at the median, over 10 tiles on 25
  maps and over 30 on 4 (URB_StreetHurricane 63.5, its template 8 units thick; URB_TrainStation 54.1; CsmallScout_Farm
  21.1; URB_Bar 4.4). Never short of the box: a brush's sphere is at least each of its half-sizes.
- **What it meant**: every build asked the battle to rebuild more of the map than its record said, on some maps most
  of it, which is how any edit took a map's diagonal cover (F-149). A ladder copy's single-tile volume took more than
  its tile wherever the template is no cube (the farm's: radius 119, three tiles by three), so the order
  `ladder_order` checked was not the game's; EXP-22's ladders climbed in the game all the same.
- **Fix**: `volume_sphere` reads the sphere as the game does; `box_reach` gives the radius of a clone placed over a
  box and `reach_box` the box that gives a wanted radius (the template's brush scaled alike on every axis);
  `tile_volume` is placed by its sphere, 24 on every template; a volume's record gives the game's radius
  (`rebuildExtent`). An ordinary rebuild volume is still placed over its box and reaches as the game makes it: only
  one that would take a diagonal cover tile is made to measure (F-149).
- **Left**: making every rebuild volume to measure, so a battle starts with fewer tiles to work out; not measured,
  not built.

### F-114: Five flags on a piece decide how the game's tiles and mouse use it
**Open** (16 November 2026: read from the decompiled scripts, the game's script packages and the native reading of
the tile build; surveyed over the 153 listed maps; played in EXP-60, EXP-61 and EXP-62). A reference fact, and what
the editor's Flags group edits (piece flags plan). [native/piece-flags.md](native/piece-flags.md) has the detail.
- **The flags:** Blocks walking (`bAlwaysConsiderForCover`), Gives cover (`bIgnoreForCover` off), Blocks sight
  (`VisibilityBlockingData.bBlockUnitVisibility`), Floor (`bPathColliding` and `bCanStepUpOn`), Mouse picks it
  (`bIgnoreFor3DCursorCollision` off). Settings, the inputs the filters read; geometry and other pieces still count.
- **Classes:** a prop, a collectible, a ladder and a door are `XComLevelActor` children and read its flags; a
  fracturing piece has its own copies. A static mesh actor and a KAsset are never counted for walking, cover or
  sight, and the mouse never picks them; they can be floor. The mouse never reads a door's flag. A ladder never gives
  cover by the normal test.
- **Class defaults** (the game's `Default__` objects): props, ladders, doors and fracturing pieces save
  `bPathColliding` false, so they are no floor unless the map sets it; fracturing pieces also `bCanStepUpOn` false;
  doors `bInteractive` true.
- **A prop's gate:** `bIgnoreForPathing` makes every world trace pass a prop (pathing, cover, sight) but not the
  occupancy step. Turning any of the three on needs it cleared, which turns the others on unless they are written off.
- **The maps:** 29,523 drawn, colliding pieces of 925 meshes have walking, cover and sight off (bushes, rubble,
  signs, posters); the same TV mesh is set differently from place to place (10 of 13 maps with TVs set them more than
  one way). 65 actors take settings from an archetype in another package the map doesn't carry.
- **Played:** Mouse picks it on, written by the editor's Build on 68 of Temple Ship's level actors, the arches among
  them: the cursor lands on an arch and a soldier is sent onto it ([EXP-60](experiments/EXP-60-temple-arches-mouse.md),
  F-102). Every flag off on Act1_IntroLevel's statue and its plinth, where they stand: a soldier walks through
  them and the cursor passes them ([EXP-61](experiments/EXP-61-intro-statue-flags-off.md)).
  On URB_Bar's copies ([EXP-62](experiments/EXP-62-piece-flags.md)), each flag alone does what the panel says: a box
  stack with Blocks walking off is stood in, one with Gives cover off gives none, one with Floor on has its top as
  floor (the tile over it); tall fences give high cover with Gives cover on and are seen across with Blocks sight off.
  They break and save as the map's own. The bar's door with Blocks walking and Blocks sight off is walked through
  shut, without opening: its edge's pathing and sight bits are gone. The ladder with Blocks walking off climbs as
  before and changed no tile.
- **Blocks walking on a low piece stops no one** (EXP-62): a 36-unit hedge with it on (its gate opened) leaves its
  tiles partly occupied (the low occupancy box only, the floor kept) and under the crossing sweep, so units walk
  in. It stops units only on a piece that reaches the crossing sweep (64 over the floor). The editor names such a
  piece under its Blocks walking row and warns when a project turns it on (`flags-low`, piece flags P8).
- **Not known:** what opening the gate does to the sweeps on a prop tall enough to meet them (the hedge and the
  parking blocks are too low); whether a ladder still gives cover beside it; a door's flags after it is opened and
  shut; a shot across a fence with Blocks sight off; why EXP-62's control box stack and its Gives cover off copy
  each occupy four tiles. A low piece with its flags off can still change the floor under a cover location (plain
  engine traces).


### F-111: Cover, step-outs, flanking and sight inside sight radius are decided from the tiles' data alone
**Open** (15 November 2026: read from the exe copy and LWR's scripts, checked against baked data, not compared
with a battle; [native/cover-and-sight.md](native/cover-and-sight.md) has the summary, the checks and the open
points). A reference fact, not a defect.
- **Sight inside sight radius is a walk over tiles**, from the viewer's eye tile (one level over its floor tile),
  stopped where either tile of a step has its sight bit toward the other. No collision is traced, units don't
  block, smoke doesn't matter. Beyond sight radius (squadsight) it is a line check against level pieces with
  `bBlockUnitVisibility`. This is what F-29 and F-25 showed in the game before it was read.
- **The blocking bits are `0x7E` (pathing) and `0x1F80` (sight)**, in the order −X, +X, −Y, +Y, down, up. The
  script's `0x3F` and `0xFC0` are one bit low; the rebuild's queue test (any bit of `0xFFF`) uses them as they are.
- **The cover table's East is −X and its West +X** (cover flags `0x4` and `0x8`); North is +Y.
- **Step-out sides are baked** in the cover flags; a step-out is sight from the tile to that side.
- **Flanked** needs every cover direction of the target to have the attacker on its far side.
- **A tile's cover is built by one rule** in the game's editor and in the battle's rebuild: a thin box swept from
  the tile's middle at 44 to 60 over the floor, toward occupied neighbours only; high cover when the same sweep
  96 over the floor hits. F-49 (no cover from a piece lifted a level) follows from the sweep's height.
- For the editor: the map's own tiles can show cover, blocked edges, step-outs and sight from the baked data with
  no predictor. Edited tiles need the build's rule run on the project's pieces; on URB_Bar the rule gives the
  baked cover location on 209 of 213 tiles tried and high or low on 199 of 209. The plan is
  game-reference-plan.md.

### F-04: Spawned objects aren't in the tile data
**Verified** (EXP-05 run 5: cover shields beside the row).
- Cause: cover, pathing and visibility tiles are baked into the map. A spawned object isn't in them, so it gives no
  cover and units walk through it.
- Fix: `XComWorldData.RebuildTileDataExtents` over a box around the spawn (`RebuildExtent`, default 192 × 256 × 160
  half-size).

### F-05: Level-start placement doesn't see our objects (a Meld canister inside the row)
**Fixed**; timing verified (EXP-05 run 11); placement not yet seen over several missions.
- Symptom: a Meld canister spawned between cars 7 and 8 (run 10). The game never puts one inside things.
- Cause:
  - LWR places Meld canisters and alien pods (`XComLZMutator.XComMeldSpawnMutator` and `XComPodSpawnMutator`) on
    random tiles that the tile data calls open floor. They run in `XGBattle_SP.PostLevelLoaded`, about 0.15 s after
    our objects spawn.
  - Our tile rebuild ran on a 1 s timer, and rebuilds are spread over frames, 16 tiles a frame by default
    (`DEFAULT_REBUILD_TILE_RATE`). So ten cars were only in the tile data about two seconds after spawning.
- Fix: the spawner rebuilds its tiles in `PostBeginPlay`, in the frame it spawns, with the rate raised to 100000
  tiles an update; `WaitForTiles` sets it back to 16. Run 11: rebuild done at 28.33 s, mutators at 28.34 s.
- Check: `CheckPlacements` logs a WARNING for any canister, canister spawn point or unit inside a car, 1 s after
  spawning. It missed the squad in run 11 (F-06); the soldiers probably arrive later than that.

### F-06: LWR's landing zone can put the squad on our objects
**Open** (EXP-05 run 11, `look-001215.png`).
- Symptom: soldiers spawned on the car roofs, and the SHIV got wedged between two cars and couldn't move.
- Cause:
  - LWR's `XComLZMutator` picks one of a fixed list of landing zones per map (`XComLZMutator.ini`, `LZArray`: a
    start point and a facing).
  - It builds six spawn points in front of the chosen landing zone without looking at the tiles. The game then puts
    each unit at the nearest place it can stand, and a car roof counts.
  - URB_Bar has 7 landing zones. The one at (719, −1681) facing North makes spawn points at x 527–911,
    y −1201 to −1489. Those are the map's own start positions (`XComSpawnPoint_18`–`_23`), and they lie on our row
    (cars 3–5). That makes it about 1 mission in 7.
- Options:
  1. patchtool warns, or refuses, when an object covers a landing zone's spawn area or one of the map's
     `XComSpawnPoint`s;
  2. the editor moves or drops the landing zones it covers (EXP-06: move landing zone, spawns and pods);
  3. a mutator of our own that runs after LWR's and moves blocked spawn points.

  For the test patch, the row can simply move.

  The editor now warns when an added piece covers a soldier point (`landing-blocked`) and lets the author move
  the zone. A moved and an added zone played on the cleared Bar under LWR. The original car-row obstruction
  remains a separate case. [EXP-51](experiments/EXP-51-cleared-bar.md)

  A piece the soldier can't stand on (a trash can) leaves that soldier in the air where the landing intro set the
  squad down: F-352, [EXP-130](experiments/EXP-130-intro-chain.md).

### F-85: When LWR uses the map's authored spawn points

**Partly observed in game.** The installed scripts and config were read on 11 November and checked again on
18 November 2026. A fresh SP battle dispatches the `PostLevelLoaded` mutators before the battle selects Meld
points and initialises pods. Scripted reinforcements use a later hook.

- **Landing.** On a matching map/mission/council line, the LZ mutator hides the recognised grounded dropship
  before it checks the zone kind and templates. Normal placement needs a frame, evac volume and six soldier
  templates. Covert extraction, capture and hold, and council extraction/rescue skip randomisation. A council
  bomb requires the bomb mutator. The cleared Bar with a moved landing and an extra LWR line played. The report
  does not distinguish individual landing observations. [EXP-51](experiments/EXP-51-cleared-bar.md)
- **Pods.** HQ assault, the final mission and an empty squad skip the normal rewrite. Insufficient generated
  locations leave ordinary map pods available. The alien base, battleship and overseer reserve the commander.
  Other crashed/landed UFOs try to place a commander before the remaining location count is checked. Both the
  small-map fallback and the UFO commander-location search have been observed. [EXP-43](experiments/EXP-43-blank-map-stage.md)
  [EXP-53](experiments/EXP-53-mission-kinds.md)
- **Meld.** An eligible mission and sufficient generated places allow the mutator to replace the map's points.
  The checked config requests three candidates. The battle then selects by spawn group, difficulty and roll.
  Meld appeared in the enlarged area in EXP-43 run 3. [EXP-43](experiments/EXP-43-blank-map-stage.md)
- **Scripted drop-ins.** When a `SeqAct_SpawnAlien` fires, the mutator can supply a temporary point near a
  soldier. The final mission, a running map named in `ExcludeMaps`, a missing or ambiguous action, or failure
  to find a soldier or location can leave the action using its own points. Wave groups have their own ordered
  destination/origin lists, and Long War's mutator leaves them alone: a wave group's destinations moved by a
  project are where its units dropped in (EXP-72 run 5). Where a scripted action's drop-in lands under the mutator,
  and on its own points with the variant in `ExcludeMaps`, is EXP-72 runs 3 and 4 (with the map's points as they
  were; a moved scripted point is not played).

The editor already writes the variant's landing lines. A per-variant scripted drop-in exclusion and an optional
pod/Meld runtime experiment remain in the private spawns plan. Deployment counts, exact placements and reload
behaviour for these proposed edits still need direct observation.

### F-143: A cover block grouped with a made wall keeps its cover when the wall goes
**Open** (20 November 2026, [EXP-88](experiments/EXP-88-review-fixes-in-game.md) check 1, LWR lab copy).
- **Seen.** A one-storey made wall four tiles long in a group (Break together) with a high cover block over the tile
  beside its middle. The Build lists the block in six of the wall's columns (`groupListings`). An HE grenade at the
  wall's other face took the whole wall out. The log has six `XComDamageType_DestructibleActorClear` hits of 500 on
  the block's actor (each with `Accessed None 'EventInstigator'` in `XComDestructibleActor.ApplyDamageToMe`): the
  columns did send their clear to it. The block stayed: its `Health` read 3 before and after, and three units on the
  tiles round its tile (one placed there after the wall had gone) each read high cover (50) toward it alone.
- **Why, as far as known.** A block that breaks with its group is a hidden prop whose toughness is `bInvincible`
  (`cover_blocks.BREAKING`, F-101), so `ApplyDamageToMe` returns at once: it goes only when a prop of its group is
  destroyed and the game's `AffectedChildren` link moves it (`SyncChildStates`). A made wall's column reaches what it
  lists by damage, which the block ignores. Props in such a group are not invincible and went with their wall parts
  in the same run (the ATM's copy cleared by its columns, Health 0).
- **Left.** A block grouped with a made wall and no prop is an invisible wall once the wall is gone. Not fixed here.
- **What a fix has to get round** (the game's decompiled script, read the same day). `ApplyDamageToMe` returns for an
  invincible toughness unless it also sets `bSuccumbsToDamage` and the hit's class is its `SuccumbsToDamageClass`. So
  the block could succumb to `XComDamageType_DestructibleActorClear`, the columns' damage, and die on their clear (its
  health is the default 3; the clear class extends flame, which causes fracture). But the same class is sent by other
  things: a soldier's projectile that touches an object (`XComProjectile`, three places), a dying unit
  (`XGAction_Death`), a unit pawn pushing through (`XComUnitPawn`), the MEC's kinetic strike, and a destroyed prop's
  surrounding-area damage (`DestroyedDamageClass`). A block made that way could go under ordinary fire or a nearby
  death while its wall stands. Only `XComDestructibleActor` carries `AffectedChildren`, so a fracturing wall cannot
  name the block itself. A way round both: the Build adds a hidden helper prop to such a group with no collision (no
  projectile or radial damage finds it), low health, listed in the wall's columns like a prop, and naming the block in
  its `AffectedChildren`; when a column clears it, the game moves the block with it. Not tried.

### F-137: A made patch on the blank map lay under its floor planes
**Verified** (19 November 2026, [EXP-79](experiments/EXP-79-looks.md) run D3; fixed the same night, played in run D4).
- **Seen.** The red stone's made patch, on the blank map's ground beside its donor, was not drawn in runs D, D2 and
  D3, though the cursor read its top (65 against the ground's 64).
- **Why.** The blank map's floor planes (`CFloor_864`) are drawn from 0 to 2, and their collision, which the game's
  floor and the editor's height go by, is at 0. A patch's top stood a unit over the floor it lies on, so it lay under
  the drawn plane. The editor would have placed one drawn there the same way, and snapping to the storey too. The
  other patches stood on copies of their donors' planes, whose drawn tops are their floors.
- **Fix.** A patch's top stands 3 over the ground it lies on (`ground.PATCH_LIFT`; the compiler's and the page's
  boxes the same). In run D4 the red stone's patch is drawn flat on the ground and the cursor reads 67 on it; the
  painted dirt's and the sidewalk's patches look as before.

### F-136: A painted ground look was made in a small part's layer
**Verified** (19 November 2026, [EXP-79](experiments/EXP-79-looks.md) re-check; fixed the same day, played in run D3).
- **Seen.** The made block and patch on URB_GasStation_EWI's dirt-and-asphalt plane were the asphalt grey of the
  plane's edge, where the plane is mostly dirt brown. (A painted look is made in one colour, D14.)
- **Why.** The colour was the commonest exact painted value. A painted plane has many: 94 values on this one's 121
  vertices, and the commonest (000000ff, 14 vertices) is its edges'. Grouped by the layer each leans to, the values
  leaning to ffffffff hold 47% of its top and 000000ff's 19%.
- **Fix.** measure_common.main_colour: the values are grouped by the layer each leans to (each byte that varies taken
  as under or over 128), the group with the most area wins, and the colour is its values' mean by area. The ground
  catalogue was built again: 64 of its 110 painted looks changed colour, most by a few steps. In run D3 the dirt's
  block and patch are dirt brown like the plane. The concrete look's colour moved to another layer by these numbers
  (48% against 39%) and looks exactly as before.

### F-135: The mouse picks a walkable top outside every building on every storey
**Explained: the game's own rule** (19 November 2026, [EXP-80](experiments/EXP-80-made-cursor-floors.md) run H).
- **Seen.** EXP-76's long floor (a made floor 10 by 3 tiles, its top at 194, in no building, the ground under it) is
  picked on floor 0 as on floor 1 (the readout 258), in run G with its cursor floors breaking at its top and in run H
  with them 2 under its underside. The lone roof (2 by 2 tiles in the air, its top at 386) is never picked: floors 1
  and 2 both read the ground under it (64).
- **Why.** The mouse picks in `XComTacticalHUD.GetMousePickActor`. Along the mouse's ray, nearest first, the first
  hit on a walkable tile (`IsPositionOnFloorAndValidDestination`) outside every `XComBuildingVolume` wins at once,
  whatever the storey. Only otherwise does the storey rule apply: a later hit takes the best one's place when the
  best's cursor floor (`WorldZToCursorFloor`, from the cursor volumes) is above the storey asked and the hit's is
  lower. So the cursor volumes decide only inside buildings. The game's maps have the same: in the exports of 33 maps,
  6,214 of the 24,809 walkable tiles over another floor are outside every building's floor volumes (URB_StreetOverpass's
  deck, the canopy of URB_TruckStop_EWI, a fracturing slab as ours are, the forest maps' ledges).
- **The lone roof.** The cursor's height is the floor of the tile it is on (`GetFloorZForPosition`), and on the lone
  roof's tile it read the ground's, so its top is not a walkable floor, where the room's roof (the same look, inside
  its building) reads 450. Why not is not known; it stands in the air with nothing under or round it.
- **What the editor does.** The compiler warns `slab-outdoors` of a made floor or roof in no building over the map's
  floor 150 or more under it, naming the tiles. In a building (the Room with a roof tool, or a building drawn round
  the slab) the storeys are picked one at a time.

### F-132: Pieces of other maps and made ground on the blank map were drawn black
**Verified** (18 November 2026, [EXP-79](experiments/EXP-79-looks.md) run D; fixed the same day; the re-check of 19
November drew every ground look lit).
- **Seen.** On the floors map (the blank map `CB2_MP_Blank`, built with the lighting baked) every made ground block
  and patch was black, and so was every copy of another map's ground plane but the two StaticMeshActors. The made
  walls and slabs were lit.
- **Why.** The blank map's only light is a baked `DirectionalLight`, which its own pieces' lightmaps list. A piece
  brought from another map is given this map's lights by native_copy.extra_lights, which offered only the point and
  spot lights of the light registry. So those copies, and the ground shapes made on them, listed no light, and the
  relight gave them bounce light alone (medians about 0.001 against the stage's own lit tops). The game's own maps
  light by a dominant directional light (shadow maps, not a lightmap's list), so this showed only on the blank map.
- **Fix.** extra_lights also offers the map's baked directional lights. Rebuilt, every such copy lists the light and
  its top is relit at about 8.7. Relit with direct light only, our light on one of the stage's own planes is the
  game's bake texel for texel (correlation 1.00, 4.37 against 4.39 at the median of its texels, half of which face
  sideways), so the copies' tops match the stage's.

### F-133: Ground shapes on donors saved without world geometry or stepping up
**Verified** (18 November 2026, [EXP-79](experiments/EXP-79-looks.md) run D; fixed the same day; in the re-check of 19
November the cursor read the grass block's top and soldiers stood on both blocks at 135).
- **Seen.** A made block on URB_Demolition_EWI's grass plane (`XComLevelActor_13`) could be walked into, a soldier
  standing sunk inside it, and the cursor read the ground on its top. A made block on URB_CommercialAlley's asphalt
  (`StaticMeshActor_50`, made an XComLevelActor by F-130's fix) had its top picked by the cursor, and gave cover beside
  it, but soldiers ordered onto it from beside it did not move, twice.
- **Why.** native_copy.ground_collision turned the donor's collision and cover back on, but the grass plane also
  saves `bWorldGeometry` off and the asphalt `bCanStepUpOn` off, and the copies kept them.
- **Fix.** ground_collision turns both on where the donor saves them off (test_frac_walls GroundOnBackdrop and
  GroundOnStaticMeshActor).

### F-134: A made slab read its donor's texture from its own corner
**Verified** (18 November 2026, [EXP-79](experiments/EXP-79-looks.md) run D; fixed the same day; in the re-check of 19
November the made subway roof showed the donor's tread across its top).
- **Seen.** The made twin of the subway car roof (`SubwayCarRoof_FRACTURED`) showed the car's white side panel over
  half its top, where the donor shows its tread.
- **Why.** A slab look's texture maps are measured in the donor mesh's frame, whose origin is the donor's pivot (the
  middle of the subway roof). A made slab is built from its own corner, and the maps were read at its own points. A
  texture that repeats hides it; the subway roof's top is a window of an atlas that holds the car's sides beside it.
- **Fix.** slab_measure records the donor box's centre (`measured.centre`), and frac_slab reads the maps with the
  made slab's centre on it. The twin is built round the donor's centre, so the twin check compares the maps at the
  same points. The made subway roof's top now spans the donor's window (v 0.015 to 0.509, the donor's 0.017 to
  0.507). The slab catalogue was built again with the centres.

### F-130: The 3D cursor goes through a ground shape copied from a StaticMeshActor
**Verified** (18 November 2026, [EXP-78](experiments/EXP-78-farm-ground.md) run F part 2; played again with
[EXP-79](experiments/EXP-79-looks.md) run D: the cursor read the farm block's top on all four of its tiles, and a
soldier walked onto it from the crater and stood on its top; on the blank map the asphalt block's top was the
cursor's too).
- **Seen.** On the farm, a made block and ramp in Dirt (copies of URB_MilitaryAmmo's `StaticMeshActor_67`): the
  cursor read the crater's height on most of the block's tiles, and a soldier sent onto its top stood at z 20.7, his
  legs inside it. Soldiers walking onto it from the field stood on its top, level with the field: its top is floor.
- **Why.** XComLevelActor extends StaticMeshActor, and the game's mouse and 3D cursor never pick a StaticMeshActor
  ([piece-flags.md](native/piece-flags.md)): the tile rebuild takes its top as floor, but the cursor passes through it to
  the ground under it, and an order goes to a tile there. EXP-77's block, a copy of an XComLevelActor, read the cursor
  on its top. 38 of the 193 ground looks are StaticMeshActors, the Ground tool's own Dirt among them.
- **Fix.** The Build makes a ground shape's copy of a StaticMeshActor an XComLevelActor: its class and its mesh
  component's archetype become XComLevelActor's, its properties (all a StaticMeshActor's) kept
  (frac_walls.retype_ground_copy). To be played.

### F-131: A deleted piece in the ground level alone got no rebuild volume
**Verified** (18 November 2026, [EXP-78](experiments/EXP-78-farm-ground.md) run F part 2; the re-check with
[EXP-79](experiments/EXP-79-looks.md) run D read the save: at the old mound's tile (1871, -3025) the baked floor on
level 3, the mound's top, is gone and a floor at about 0 stands on level 2, so the tile was rebuilt).
- **Seen.** The farm's deleted ground plane (`XComLevelActor_145`, at -128 on a grid whose bottom is -129) was
  "outside the map's tiles" in the build's record and got no rebuild volume. Its tiles' baked floor stayed in the map;
  in the game the cursor landed at about -121 in the hole, with no path into it.
- **Why.** The tiles a hidden piece's volume covers were counted as a copy's seeds are, from level 1 up; a flat box in
  the ground level gave an empty range, taken for a piece outside the map. The volume itself always reaches down to
  the grid's bottom.
- **Fix.** native_copy.hide_tiles counts such a piece's tiles from its own level, so it gets its volume. The game
  rebuilds the ground level's tiles at load anyway (F-46), so this may change nothing in the game; the record is
  right now.

### F-129: A made ground block a storey high is climbed onto from its side
**Open: the cause is not read** (18 November 2026, [EXP-77](experiments/EXP-77-ground.md) run F). In run D
([EXP-79](experiments/EXP-79-looks.md)) a 64-high block whose copy kept its donor's `bCanStepUpOn` off was not
climbed onto (F-133): stepping up is the actor's `bCanStepUpOn`, on for an XComLevelActor by default.
- **Seen.** A soldier east of a 96-high made block (in Asphalt, on URB_Bar's lot) ordered onto its top moved one
  tile and stood on it, 96 over the lot, with no detour by the ramp beside it. Beside the block he had high cover.
  The tiles beside a 64-high cover block read low cover with the climb-onto bit toward it.
- **Why, as far as known.** Not read. The cover build gives its climb-onto bit only beside low cover
  ([cover-build.md](native/cover-build.md) step 12), so the climb onto a block a storey high comes from another part
  of the path build. Either way, a ramp is a way up a block, not the only one, and a block meant to stop units may
  have to be taller than a storey (not tried).

### F-128: The cursor takes a room's made floor on floor 0, and the room isn't cut away on floor 1, where the map's cursor floors break higher than the room's
**Verified in a building** (18 November 2026, [EXP-76](experiments/EXP-76-floors-and-roofs.md) run E, second pass; the fix the same night, custom geometry plan M5b; played in [EXP-80](experiments/EXP-80-made-cursor-floors.md) runs G and H, 18 and 19 November). Out of buildings the mouse's own rule decides (F-135).
- **Seen.** In a room of made walls with a made floor (top 194) and roof (top 386) on URB_Bar's lot, the cursor on
  floor 0 lands on the made floor and on floors 1 and 2 on the roof, from inside the room or outside it. With a
  soldier on the ground inside, floor 0 cuts the room away as it should; floor 1 draws it whole, roof and all.
- **Why, as far as known.** The cursor's floors on URB_Bar are four map-wide floor volumes breaking at 210, 402 and
  594 (the export's cursorVolumes), matched to the bar's own floors, which stand 16 up (its upper floor's top at 210).
  The room stands on the lot at 0, so its floors break at 192 and 384: floor 0's cursor, looking down from 210, meets
  the made floor first. The room's building has floor volumes of its own at its floors (buildings.py), and the cursor
  does not follow them.
- **Ways to fix it.** The made slabs keep to the map's cursor floors (the made floor's top on a break, as the
  game's slabs are), or each made floor and roof brings cursor floors of its own over its footprint. A room's walls
  can be dragged to any height, so the second was chosen (18 November 2026).
- **Fix** ([made_cursors.py](../tools/bake/made_cursors.py), the Build's copy stage). Each of the map's plain cursor
  volumes that a made floor or roof crosses is taken out of the level's list and stands again as clones of itself
  round the made slabs, the same floor and heights. Over the made slabs the floors are made again: each slab's
  break, 2 under its underside, takes the nearest break within half a storey (96, never the bottom) or adds one.
  Nothing overlaps, as in the game's maps. At first the floors broke at the slabs' tops; on the long floor, with no
  building to cut it away, floor 0's cursor looked down from the slab's top and landed on it (EXP-80 run G), so they
  break under the undersides now. On URB_Bar with EXP-76's room the cursor floors over the room break at 190 and
  380, and round it at 210 and 402 as before. The compiler's
  `slab-under-cursor-break` is gone: `slab-headroom` warns of a made slab less than 150 over the map's floor tiles
  under it (F-71), `slab-cursor-volume` of a made slab over a stair's cursor volume, which stays as it is.
- **Played** (EXP-80: run G with the floors breaking at the slabs' tops, run H with them 2 under the undersides).
  - In the room, at both tiles, floors 0, 1 and 2 read 64, 258 and 450 (the ground, the made floor, the roof), in both
    runs.
  - On floor 1 with the cursor held in the room the roof is cut away (run G). Whether the made floor is drawn then
    could not be told from the hidden game's straight-down pictures. By the game's rule it is: the cursor's floor-1
    volume there ends at 380, so the building shows its floors 0 and 1 ([building-cutaway.md](native/building-cutaway.md)).
  - With the cursor elsewhere on floor 1 the room is drawn whole, roof and all. In mouse mode every building is cut by
    the cursor's volume at the cursor's place, which there is the map's (its top 402), and a building shows each floor
    that starts no higher than 16 under that top. The room's roof floor starts at 384, within it; the bar's own start
    at 400.
  - The bar's upper floor strip reads 274 on floor 1 on the build and on plain URB_Bar alike (run G's 80 was aimed
    from too far).

### F-127: A made wall's upper storey stays over a hole broken through the storey under it; a wall on another stays when that one goes
**Explained: the game's own walls do the same** (18 November 2026, [EXP-74](experiments/EXP-74-wall-light.md) run B; [EXP-75](experiments/EXP-75-joined-walls.md) run C).
- **Seen.** A grenade by a 16-tile made wall took its lower storey out over about four tiles; its upper storey still
  spans the hole. A grenade by a one-storey made wall (W1a) with another standing on it (W1b) took W1a out along its
  length, and W1b stayed in the air.
- **Why, as far as known.** A wall's columns are a tile by a storey (the game's rule, F0), and the game destroys a
  column when a fragment within 30 units of its bottom breaks ([frac-neighbours.md](native/frac-neighbours.md)): the
  upper storey's columns have their own bottoms, which the blast did not reach. No fragment of the donor is a root
  (nor of URB_Bar's other inside wall), so no island-support check holds them up or drops them, and the made walls
  are the same. W1a and W1b listed nothing of each other in that build: each broke only where the blast reached it.
- **Since.** Joined made walls and a made wall on another list each other's columns (M3 item 3, 033a5d7): a blast on
  one passes the same damage, up to its height, to the other's listed columns.
- **Run C.**
  - A grenade inside the bar holed the back room's outside brick wall, one of URB_Bar's own, through its lower part.
    A band of its upper storey was left spanning the hole: the game's walls keep a storey over a hole broken under
    it, as the made walls do.
  - With the listings, W1a went along its whole length and W1b still stayed in the air. The listing passes damage
    only up to the height the blast reached ([frac-neighbours.md](native/frac-neighbours.md)), and W1b's fragments
    start above it.
- **[EXP-84](experiments/EXP-84-made-flags-rocks-gaps.md) run A** (19 November 2026): a two-storey made wall with one
  gap the whole wall long, from 72 to 168. An HE grenade at the floor beside it took the strip under the gap out
  along its whole length; the strip over it (12 fragments of its own, from 168 up) stood whole over the open gap. Its
  fragments' bottoms are above the height the blast reached, as an upper storey's are.
- **Fix.** None to make: the made walls break as the game's own do. The compiler notes a made wall standing on
  another (`wall-on-wall`): it stays standing when the one under it breaks.

### F-126: A window in a made wall is climbed through, as the game's windows are
**Verified** (18 November 2026, EXP-73 run A: a soldier walked one tile through W1's window, sill 72, top 168).
- **What the game does.** A wall under a window is low cover (its tiles read 30 in LWR: cover 44-60 hits the wall,
  the high-cover sweep 88-104 passes through the opening), and the game's tile rebuild gives a low-cover tile its
  ClimbOver bit toward it (flags 0x200111 on W1's window tile, 0x1000888 on W2's): units vault through, as through
  the game's own windows. The walking sweep at 64 does meet the wall under the sill, so they don't walk through
  plainly; they climb.
- **What was wrong.** Stage M1's words (the piece panel's and the compiler's) said units can't walk through a window
  and took that from the game's glass; the run found the climb. Fixed the same day: a window with low cover under it
  says units climb through it (walls.js `openingPlay` gives `climb`; the compiler's window note says so).
- Also from the run: sight and shots pass through the window (a Sectoid 192 north targeted at 100% and killed); a
  doorway is walked through; a one-storey-high hole under an upper storey is walked under; a quarter-turned wall and
  a wall on a roof give high cover beside their solid tiles.

### F-125: Edited no-spawn volumes keep a pod's other aliens out; with their aliens switch off they let them in
**Verified** (18 November 2026, EXP-72 run 17: the volume edits of export 34).
- **What the game does.** `XComAlienPod.GetSpawnPoint` puts a pod's first alien on the pod's own place and each other
  one on a ring round it (radius 96 x N / 3 for N aliens), moved by `GetClosestValidLocation(..., bAvoidNoSpawnZones =
  true)` to the nearest valid place outside every `XComNoSpawnVolume` whose `AlienNoSpawnZone` is on. The first alien
  is never moved. The tiles carry no no-spawn flag (the Bar's tiles inside its volumes share no bit the rest lack), so
  the volumes are read as they stand.
- **Played.** `X72Volumes`, a build of URB_Bar: its five pods deleted, four copies of a deleted pod on its old pod
  places, Long War's pod and Meld mutators out of the lab loader. Pod 5, in `XComNoSpawnVolume_0` stretched to 7 by 7
  tiles, and pod 7, in a 7 by 7 copy of another volume, each had their second alien put on the first tile past the
  box's edge, 4 tiles out (run 6 had aliens within 1.3 tiles of those places with no volume there). Pod 6, in a 5 by 5
  copy with `AlienNoSpawnZone` off, had its other two on the ring a tile out, as had the control pod 8 with no volume.
  So a stretched volume (its `DrawScale3D` over the shared brush), a cloned one and the switch are all read as the
  Build writes them.
- **How to read it.** Before XCOM's first turn the game revealed all four pods and their aliens moved to cover, so
  where they stand at turn 1 says nothing. The places the game first worked out stay in the level as
  `XComSpawnPoint_Alien` actors (`getall XComSpawnPoint_Alien Location`), in pod order.
- **Not played:** civilians (`CivilianNoSpawnZone`), volumes under Long War's own pod and Meld placement, and plain
  Enemy Within.
- **Under Long War** (3 December 2026): Long War Rebalance's makers confirmed that the volumes work there too, its own
  pod placement keeping out of them. The editor said before that Long War's pod and Meld places don't look at them; its
  Spawns panel now says only what a volume keeps out, and the guide that Long War keeps out of them too. Still not
  played here.

### F-124: A moved bomb leaves its helper point behind, and Long War then places nothing
**Verified** (read offline on 18 November 2026, from the decompiled bomb mutator and the installed Slaughterhouse
stream; fixed in export 33 the same day and played in EXP-72 run 1).
- **What the mutator needs.** `XComBombMutator.FindBomb` counts the bomb, its button, its floor marker, five
  emitters, the nearest rebuild volume and the squad's visible point, and every `PointInSpace` within 128 units
  of the bomb across. With fewer than eleven it logs "can't find the bomb, skipping to defaults" and moves
  neither the bomb nor the power nodes.
- **What the editor moves.** Its bomb group is the first ten (`scene_metadata.mission_objects`). The stream's
  `PointInSpace_0` stands 2.5 units from the bomb across and 204.5 above it, and is not in the group. Five Kismet
  actions name it: the arrows pointing at the bomb, a camera look-at and a visibility viewer.
- **So.** A bomb moved by one tile (96 units) is still found. Moved two tiles or more, the count is ten: under
  Long War the bomb and its nodes play where the project put them, and the arrow and the camera point at where
  the bomb was. On plain Enemy Within the bomb plays where it is put either way, with the same stray arrow.
- **Fix, planned:** the helper joins the bomb's group in the next export, so it moves with the bomb and keeps its
  offset (the mutator itself puts it 206 units above the bomb). Long War then finds the bomb again and places it
  and the nodes itself wherever it finds a place for each, so the project's place becomes the fallback. A project
  saved with the bomb moved gets the helper's move when it opens.
- **Fixed** in export 33 (`scene_metadata.mission_objects`): every `PointInSpace` within 128 units across of the
  bomb joins its group with role `point`; a project saved with the bomb moved gets the helper's move when it opens.
- **Verified in EXP-72 run 1:** the bomb moved three tiles on URB_SlaughterhouseA; the mutator's log lists twelve
  actors found near it, `PointInSpace_0` among them, finds 8 nodes, moves the bomb to a place of its own with the
  helper 206 above it, and places each node; no "can't find" line. The arrow was not seen in the run's shot.

### F-103: A piece whose component is turned apart from its actor was refused for every copy
**Fixed in the tools, checked offline** (14 November 2026; not played in the game).
- **Found by:** the Landed Large UFO prefab (520 pieces, from another user), whose test was refused over one fence:
  `XComFracLevelActor_201` of `LSupplyShip_ForestGrove`, whose mesh component has `Rotation` (0, 16384, 0).
- **Cause:** the compiler's `component-offset` error dates from the UnrealScript copier, which could not set a
  component's own translation or turn. The Build has made every copy in the map itself since then, as a clone of
  the actor with every export under it, the component's `Translation` and `Rotation` among them.
- **How common:** in the 23 maps exported in the cache, 4 pieces (three `XComLevelActor`, one `XComFracLevelActor`).
- **Fix:** the refusal goes for every class the Build makes in the map (`compiler.NATIVE_CLASSES`) and for pieces of
  other maps; it stays for a class only the patch's copier would make (none builds today).
- **Checked offline:** the Large UFO's test project built (quick build, 460 copies). In the package the fence's
  clone has the donor's component values, its world vertices are the donor's moved by the copy's rigid move
  (largest difference 0.0000 units over 936 vertices), and its box is the one the compiler reported.
- **Not checked:** the game. The one point with a real doubt is whether the fence's fragment columns land on the
  tiles its turned mesh covers (`move_columns` moves them by the actor's move).

### F-102: Temple Ship's arches are floor but can't be clicked
**Fixed** (14 November 2026, read offline from the shipped `TempleShip.upk`; a modder's report.
The patched map is made, not played). **Played** with the editor's Flags (16 November 2026,
[EXP-60](experiments/EXP-60-temple-arches-mouse.md) run 1): Mouse picks it on for 40 arches and 28 other pieces, a
quick build; the cursor lands on an arch and a soldier is sent onto it and along it.
- What: soldiers can't be sent onto Temple Ship's arches with the mouse, though aliens walk on them and the grapple
  lands on them. The modder had lined the floors up with the cursor storeys, with no change.
- **Cause:** all 273 placed `KnuckleWorm_A` pieces (the arches, ten archetypes) save
  `bIgnoreFor3DCursorCollision = 1`, on an editor layer Firaxis named "Ignore by 3d Cursor". The mouse's pick ray
  (`XComTacticalHUD.GetMousePickActor`, [mouse-cursor.md](native/mouse-cursor.md)) skips such pieces and lands on
  whatever is under them. The arches' tiles are floor in the tile data, which is why pathing and the grapple work.
  The cursor storeys play no part: the hit is dropped before its storey is looked at.
  - The map's other pieces mostly have the flag too (walls, trim, pillars, the four `alienSectopodArch` pieces);
    the floors do not.
- **Fix:** first `tools/upk/cursor_pick.py` (retired 16 November 2026 for the editor's Mouse picks it; in the
  history before that day) cleared the byte on the matching placed pieces, a fixed-size edit (`package_edit.py`):
  273 bytes change, from 1 to 0, and the chunk table. The patched map is
  `dist/templeship-clickable-arches/TempleShip.upk` (SHA-256 `3270f434…183850`).
- What to expect, from the pick rules (not played):
  - with the cursor on a storey below the arch, a hit further down still wins, so the floor under an arch stays
    clickable and the cursor must go up a storey to stand on the arch;
  - where an arch's top lies in the same cursor storey as the floor under it, the arch wins wherever it is a valid
    tile, and the tiles under it become hard to click (likely why Firaxis turned the arches off). There the cursor
    storeys do matter;
  - hits on the arches' curves count only where they meet the tile's floor height
    (`IsPositionOnFloorAndValidDestination`).
- Not checked: what the editor's Build does with the flag on a copied arch (EXP-60 turned it on for the map's own
  pieces where they stand), and whether the floor under an arch can still be clicked where the arch's top is in the
  same cursor storey.
- **Correction (16 November 2026):** the flag holds for props, collectibles and ladders too, not only for
  `XComLevelActor` and `XComFracLevelActor`: the pick's tests are casts, and those classes inherit the mouse
  interface and the flag from `XComLevelActor`; only a door is tested apart and never reads it
  ([native/piece-flags.md](native/piece-flags.md), section 3; F-114). `cursor_pick.py` matched only the two
  classes it named.
- **Now (16 November 2026):** turn **Mouse picks it** on for the pieces in the editor's Flags; the Build writes it on
  each piece, any class but a door (EXP-60 played it on the arches). `cursor_pick.py` is retired.

### F-314: The compiler warns of floor taken from a copied bush, which gives no floor
**Open** (4 December 2026: the made shells S8 high ground's second version; its compile reports and the donors'
flags read offline. No game run.)
- **Seen.** The high ground's generator put bushes and ferns 22 to 60 in from its crests and more at its feet. The
  compile gave 40 floor-headroom warnings of the form "Bush_A_B's copy has Bush_B's copy less than 150 units over 1
  of its tiles: the game gives no floor to a tile a soldier can't stand on, so they won't be walked on".
- **Cause.** `floor_edits.added_floors` takes every copy no more than `FLOOR_THICK` (40) high as a floor, unless a
  flag edit on the copy turns its floor off (`floorAfter`). A copy with no flag edit keeps its donor's flags, and the
  rule never reads them. Bush_A_B (36 high), fernBig (40) and the RockPile pieces (11) are thin enough. Their flags
  give them no floor: `bPathColliding` off, so the tile build's floor line passes them by (`tile_build.find_floor`),
  and Floor off in the piece flags roles. A crest bush whose box hangs over a foot bush's tile middle therefore
  raises a warning about a floor that is never there. The page's `selection.js` takes its added floors by the same
  rule.
- **What follows.** A warning only: the Build makes the same map either way. The fix would read the donor's floor
  role for a copy with no flag edit, in both the compiler and the page (their added-floor cases are shared in
  `tools/viewer/tests/added_floor_cases.json`). The S8 generator keeps its dressing clear of the rule instead.

## Damage and glass

### F-423 · Custom durability and Indestructible work on made walls and destructible props
**Verified** on 18 December 2026 in [EXP-178](experiments/EXP-178-piece-durability.md), LWR 3.00.01.
Four identical walls started at 1, 80 (default), 300 and protected 80 HP per fragment. One 35-point
explosion per wall broke 13, 2, 0 and 0 of the 15 fragments respectively. One fragment lost 210 HP
on a single 35 hit because six affected columns listed it. Two hits opened a gap through the default
wall while the 300 HP wall still blocked every crossing. Four identical cans started at 1, 90 (default),
300 and protected 90 HP. The first hit left 0, 73, 283 and 90. A final 1000-point blast at each site
left only the protected wall and can intact, with their original HP and blocking flags. Debris can
block a crossing even after every fragment is gone. No save reload or linked destruction was tested.

### F-294: A made floor broke under a rocket from below and left a floor no one sees
**Verified** (3 December 2026: a user's report of a battle on a generated map built with 0.8.3, read offline;
4 December: the cause read in the executable, [frac-hold.md](native/frac-hold.md), reproduced in
[EXP-120](experiments/EXP-120-holding-floors.md) run A, and the fix played in its run B.)
- **Seen** (the report). In the main office block, a soldier on the ground floor fired a rocket up: it broke the made
  floor of the storey above. The broken parts were gone, and soldiers walked and stood where they had been, in the
  air.
- **That floor as built.** `XComFracLevelActor_161` and `_162` of the built map (two slabs of 16 by 10 tiles at z
  208, look Core 512 SFloor B, donor URB_PoliceStation `XComFracLevelActor_1`): `bPreventChunkRemoval` saved on, as
  the donor's (F-138, F-139), toughness `Toughness_MASONRY` (80), no `bAlwaysFracture`. All 18 made floors and roofs
  of the map save the setting. A made mesh saved every fragment destroyable, none a root, no core.
- **Cause** (the executable, high confidence). The keep-whole setting never touches the damage: a blast takes health
  from every fragment its piece's columns list, a fragment at 0 is hidden, as on any piece. What the setting does is
  make the damage resolution skip working the tiles out again over the broken fragments, keep every triangle in the
  drawn mesh and answer every fragment visible to the game's queries. So the floor stays in the tiles. The broken
  parts are most likely cut out of the picture by the look's `_Destroyed` materials (medium confidence). Nothing in
  battle reads a fragment's not-destroyable flag, the component's root settings or a toughness's `bInvincible`; a
  fragment no column lists is never hidden.
- **Reproduced** (EXP-120 run A, LWR v3): a rocket fired up at a made floor of that look, and one fired down onto it,
  broke it with its tiles kept (a soldier stood on the hit tile, over nothing); an HE grenade on it and a burst under
  it broke nothing. The game's own URB_Bar strip without the setting broke with its tiles open; URB_PoliceStation's
  own floor with it was unclear (leaning broken, tiles kept).
- **Why a rocket and not a grenade.** Both count 35 on Long War (a projectile's hit counts its `WorldDamage`; any other
  causer 1000; F-68 as corrected). A slab's columns each list every fragment their cell touches and a fragment loses
  the hit once for every damaged column listing it, so a rocket's blast, twice the grenade's reach, can pass masonry's
  80 where the grenade does not. On plain EW its config gives the rocket 500 and the HE grenade 250.
- **Fix** (the holding floors plan, Parts B and C; [frac_walls.py](../tools/bake/frac_walls.py) `slab_holds`): a made
  floor or roof holds in battle by default: it saves no `FragmentColumns`, its fragments are saved not destroyable as
  the game marks its column cores, and its setting stays on. One with Breaks in battle (`generated.breaksInBattle`)
  keeps its columns and has the setting turned off, so its holes are real and their tiles open. Made walls keep posts
  at their joints the same way, their fragments in no column (Part D).
- **The game's own floors** keep the setting (164 of the 179 placed floors and roofs: every full one that names a
  toughness) and so can do the same under a heavy enough blast; copies of them are built as the game has them (the
  plan's D6).
- **The fix in the game** (EXP-120 run B, LWR v3): a made floor that holds took a rocket from below, one from above
  and a hit of 1000 with nothing broken, its tiles kept and walked on; one with Breaks in battle broke under a rocket
  from below with every tile over it opened.
- **Known bug** KB-54, taken out when the fix was merged into main (5 December 2026).

### F-324: Fragments that no damage column lists stand through any blast: posts at made walls' joints
**Verified** (4 December 2026, [EXP-120](experiments/EXP-120-holding-floors.md) run B, LWR v3; the executable's reading
in [frac-hold.md](native/frac-hold.md)).
- **What.** A made wall's posts (the holding floors plan, Part D: strips 32 along each wall from where made walls meet
  in an L, a T, three or more ends or a crossing, 20 at an L's mitred ends) are storey-high fragments that no
  `FragmentColumns` entry lists, saved not destroyable as the game marks its column cores. Hit by 1000 a corner of
  each kind, the walls round them broke and every post stood its full height; the upper storey stood on the posts
  over the hole. A soldier beside a standing post had high cover toward it and walked past it through the broken wall.
- **Why it works.** The game takes a fragment's health only through the columns that list it; one no column lists is
  never queued or hidden. The not-destroyable flag is not read in battle.
- **The Build.** [wall_posts.py](../tools/editor/wall_posts.py) and the page's twin work the strips out from where the
  walls meet; [frac_wall.py](../tools/bake/frac_wall.py) cuts the cells at them; [frac_walls.py](../tools/bake/frac_walls.py)
  lists their fragments in no column. A wall's Posts at joints tick (`generated.posts: false`) turns its own off.
- **Not told apart.** Whether the cover beside a standing post is the post's or left from the wall's tiles; the T's two
  strips in the pictures.

### F-262: What the game's DisableCollision turns off, and what a save keeps of a destroyed prop
**Verified** (28 November 2026: read offline for the broken props plan's D0, from the executable (`tools/re`) and the
lab's saves; played in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md) run A).
- **What the executable does.** `XComDestructibleActor.DisableCollision` (its native, `0x460E80`) calls a function of
  the actor with 1 (`0xB13380`): it sets the actor's collision type byte and its replicated copy (`+0x9D`, `+0x9E`) to
  1, `COLLIDE_NoCollision`, and calls the engine's rule for the type (`0xF42250`, which walks the actor's components),
  then compares `bCollideActors` (`+0xA8` bit 7) before and after: the engine's `SetCollisionType`, whose
  `COLLIDE_NoCollision` turns the actor's `bCollideActors` (and `bBlockActors`) off. The mesh component's
  `CollideActors`, `BlockActors` and the rest are not written by it (medium confidence: the rule's body was not
  followed to its end). The native `SetStaticMesh` calls it only with no mesh (a `Hide`); a mesh swap with
  `bDisableCollision` calls it after the swap.
- **What a save holds.** A tactical save of the lab (EXP-73 run A, 17 destroyed props and 2 damaged) keeps, for a
  prop out of `_Pristine`, its script record (`SavedStateName`, health, the events that ran and their turns) and no
  collision property: on load the events that ran are run again (`Load`), which swaps the mesh and turns collision
  off again. So a save shows the tiles the battle worked out (`tools/lab/save_tiles.py`), not the setting.
- **So** a piece built in a state whose swap turns collision off is written as the closest reading has it:
  `CollisionType` `COLLIDE_NoCollision`, `bCollideActors` and `bBlockActors` off on the actor, its component as it
  was, its tiles worked out again under a rebuild volume. Whether the battle's tiles then match a piece broken in play
  by a grenade is the plan's D5, item 5.
- **The Build** (28 November, the plan's D3): `tools/bake/prop_state.py` writes it so (`apply`), over the box of both
  meshes (`state_box`, `flag_tiles`), and reads it back (`check`).
- **In the game** (EXP-105): URB_Bar's box stack `XComDestructibleActor_12` built destroyed, beside its twin `_238`
  destroyed by a grenade: a soldier on the tile south of each has no cover, and the quicksave's tiles read the same
  flags for the two stacks' tiles and for the tiles south of them. The battle reads `bCollideActors` off on the stack
  and on the delivery van's back walls built destroyed, on as the game has it on the van's cab and on a sedan built
  destroyed (their destroyed swaps keep collision: the wrecks stand). A skylight section built damaged keeps its
  collision as its damaged swap does.

### F-263: A prop built destroyed keeps its full health
**Accepted** (28 November 2026, seen in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md) run A).
- **What.** The battle reads a prop built destroyed at its full health (URB_Bar's box pile 20 of 20, the delivery
  van's cab 500 of 500, the sedan 500 of 500), where a prop destroyed in play reads 0: the Build writes the state's
  look and empties the events, and the health stays as the map saved it. A quicksave and its load keep it.
- **What comes of it.** Nothing seen: the sedan built destroyed took an HE grenade's damage (500 to 111), and with its
  events emptied it neither burnt nor blew; the box pile gives the same cover and tiles as one destroyed in play
  (F-262). The plan left a damaged piece's halved health for later.

### F-261: A destructible's mesh component keeps the lighting of each of its swap meshes
**Verified** (in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md) run A; read 28 November 2026, the broken
props plan's D0: `research/evidence/prop-states-survey.py` over the install's
355 packages with a level, output `prop-states-survey-2026-11-28.json`; the executable's swap read with `tools/re`).
- **What.** Enemy Within's static mesh component saves, after its LODs, two mesh-swap LOD records and their two meshes
  (`native_fields.mesh_lods`): slot 0 holds the damaged state's swap mesh and slot 1 the destroyed state's, each record
  with that mesh's own shadow maps and lightmap, baked by the game's editor where the piece stands (the actor's
  `UpdateSMCWithSwapMeshes`). Of the install's mesh swaps, 2,660 of 2,661 damaged and 18,918 of 19,011 destroyed name
  their mesh in their slot (35 name another, 58 components have no records); 2,587 and 18,623 of the records hold a
  texture lightmap, the rest none where the whole mesh has none either.
- **What the game does with it** (`UStaticMeshComponent::SwapStaticMeshLODInfos`, `0x4ECB70`, and the copy it calls,
  `0xA6E1E0`): it finds the new mesh among the two swap meshes and copies that record's shadow maps, shadow vertex
  buffers, lightmap (unless told to keep the old one) and painted colours into the component's first LOD; the record
  stays as it was, and later LODs are not touched. 56 destroyed swaps' actors save `bReuseOriginalMeshLightMap`.
- **Why it matters.** A swap mesh's lightmap channel is there on all but one, but its lightmap resolution is smaller
  than the whole mesh's on 2,264 of 2,661 damaged and 15,549 of 19,011 destroyed swaps, and its vertices differ on
  all but 54: the whole mesh's lightmap does not fit it. The game never draws a swap mesh with it; it draws the
  record's.
- **So** a piece built in a state takes the state's record into its first LOD as the game's swap does (its own
  lightmap kept where the actor saves `bReuseOriginalMeshLightMap`): it is lit as the game lights it broken, with no
  bake of its own.
- **The Build** (28 November, the plan's D3: `tools/bake/prop_state.py`): one of the map's pieces built broken where
  it stands takes its record so, and a baked Build's relight leaves it as it is and swaps its old mesh's shadow on the
  receivers round it for its new one's (`relight.py --swapped-in-place`); a copy takes its record on a quick Build (its
  original's bake) and is lit from nothing on a baked one (its cloned textures are its own, the record's are its
  original's).
- **In the game** (EXP-105, a baked Build): URB_Bar's box pile built destroyed and its twin destroyed by a grenade,
  side by side, are the same brown and shaded alike by the railing's shadow, and cannot be told apart; the delivery van
  built destroyed is lit like the police car and the street beside it.

### F-260: A prop's broken looks are events on the actor; the maps place pieces broken by their mesh
**Verified** (the look the editor builds on it, in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md); read
28 November 2026, the broken props plan's D0; the survey of 27 November in the plan's research and
`research/evidence/prop-states-survey.py`, 42,435 destructible actors on 355 packages).
- **States.** A destructible's state is its script state (`_Pristine`, `_Damaged`, `_Destroyed`, `Dead`), entered by
  damage; `PostBeginPlay` enters `_Pristine` at full health. What a state does is two lists of events on the actor,
  `DamagedEvents` and `DestroyedEvents` (`{Time, Turns, Action}`), each action an object under the actor: a mesh swap
  (with or without collision), hide, a material swap, effects, sounds, a radial blast, damage over time, a remote event.
  Every placed actor saves its own lists and actions (2,161 differ from their archetype's).
- **What the looks are.** Of `XComDestructibleActor`: damaged a mesh on 2,661, a material on 44, gone on 44, the same
  look on 38,607 (a car's damaged state burns); destroyed a mesh on 18,879, gone on 22,212. Doors and collectibles
  have their own (gone when damaged, mostly).
- **No map saves a state** (`InitialState`, `SavedStateName` and the activation lists on none). The maps place 29
  pieces broken by their mesh alone: the component draws one of the actor's own swap meshes and the actor is otherwise
  ordinary (the dam's barriers on DLC2_2_Deluge and DEMO_SonOfFacemelt, shop pieces on the convenience stores, a bench
  on URB_StreetHurricane_Terror); DLC2_1_Portent's broken skylight corner is the corner's damaged mesh placed as a
  piece of its own.
- **Kismet.** `SeqAct_SetDestructibleActorState` is used 28 times, all on EWI_ChryssalidHive and for mission progress:
  it deals damage, so every event runs live. Long War's patch levels add events at load with
  `SeqAct_AddDestructibleActorEvent` (122 uses on 27 levels), finding pieces by archetype (`ArchetypeFilter`) or class.
- **So** the editor builds a prop broken by its look (the broken props plan, S21): the state's mesh, materials and
  collision written on the piece, its events emptied, as the maps' own pre-broken pieces are (F-261, F-262).
- **In the game** (EXP-105): a window built damaged is an empty frame from the start, a soldier goes through it with
  no second shatter, and a grenade then takes it; a skylight section built damaged has its sloping panes gone; a
  delivery van built destroyed stands as a wreck a soldier walks into; a sedan built destroyed neither burns nor
  blows when hit. Each loads with no error line naming it, and a quicksave and its load keep it as built.

### F-259: Loading a save replays each blown car's blast
**Accepted** (28 November 2026, seen in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md) run A).
- **What.** After a quicksave and its load on URB_Bar, a red car blown in play (not edited) burns again, though it no
  longer burnt before the save. The log shows the load applying each blown car's record and its radial blast again
  (`XComDestructibleActor_Action_RadialDamage` with `Accessed None 'm_kBattle'` and the blast's splash lines); the
  splash took the health of the car beside it, already 0, to -185.
- **Why it is the game's own.** The load runs again the events a prop ran (F-262's save reading); a car's destroyed
  events hold its blast. The sedan the editor moved without a door, blown in play, is replayed as the map's own car
  is, and nothing new is lost: no error line names a car part, and every edited piece reads the same as before the
  save.

### F-258: A moving van's roof does not cut away over a soldier inside
**Accepted** (28 November 2026, seen in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md) run A, the LWR
2.x lab copy; the cause not looked into).
- **What.** With a soldier on a moving van's cargo floor, active, and the cursor on the cargo tile beside him, the
  van's roof stays drawn and he shows as an outline under it. An unedited moving van on URB_Bar does exactly the same
  as the one built with two walls and its rear door deleted, whose building volume (`XComBuildingVolume_1`) is in the
  battle. The delivery van's roof cuts away over a soldier inside it.
- **So** the editor's moving vans behave as the game's own; the roof is not the editor's to change.
### F-257: A van's building lists its parts, not always its cab; whose it is, its parts tell
**Verified** (28 November 2026, the broken props and car parts plan's P2: read offline over every level package of the
install, LWR 3.00.00 beta 19, with `native_copy.level_cars` and `van_buildings`; played in
[EXP-105](experiments/EXP-105-broken-props-and-car-parts.md) run A).
- **What a van's building lists.** Of the install's 535 cars and vans (52 maps), 49 vans have a building of their
  own: one whose floors list mostly the van's parts (`piece_flags.van_building`, more than half). Its cab is listed in
  32 of them and its glass in 27; a moving van's building lists neither (URB_Bar's XComBuildingVolume_1 lists the van's
  five walls and rear door, its base and roof, not its cab 101 or glass 15). So the parts present cannot tell whose a
  building is once some are deleted, and before S22 the Build took a van's building out (or a copy left it behind) when
  more than half of what it lists was hidden (or missing from the copy), though the cab stood.
- **The rule now.** Whose a building is: the half rule over all the van's parts, the cab, its glass and every piece of
  the prefab instance that placed the cab (`level_cars`; for a copy of a van of another map, staged with no prefab
  instance, the pieces copied with it as well). What becomes of it: it follows the cab
  (`piece_flags.van_building_fate`, the page's `floors.js vanBuildingFate` with `van_building_cases.json`): out with
  the cab, carried by a copy holding the cab and its glass, kept while the cab stands. A kept building lets go of the
  van's parts taken out (its floors, its roof's mesh group, its floor volumes' lists: `tidy_van_buildings`, read back by
  `verify_van_lists`), and a copy made without a part drops it from the copy's lists.
- **Whole vans as before.** For each of the 535 the rule gives the building the half rule gave it before, deleted or
  copied whole and by its cab alone; a car parked in a building (CSmallScout_Roadhouse's two inside the roadhouse) takes
  none.
- **In the game** (EXP-105): URB_Bar's moving van with two walls and its rear door deleted keeps its building in the
  battle; a soldier walks onto its cargo floor, and a grenade breaks the walls left. Its roof stays drawn over a
  soldier inside, as an unedited moving van's does (F-258).

### F-256: A car's parts are actors of their own, linked four ways; the game's maps place cars with a part missing
**Verified** (what the editor builds on it, in [EXP-105](experiments/EXP-105-broken-props-and-car-parts.md); read 27
November 2026: a survey of every level package of the install, LWR 3.00.00 beta 19, for the broken props and car
parts plan; what the editor builds on since 28 November, S22).
- **No attachment.** A car's or van's parts are level actors placed by one prefab instance: no part has a `Base`, an
  owner or an attach reference to another. A part kept alone is an ordinary destructible prop (a door, a flat-bed's
  side cover, a van's wall: `METAL`, gone or a wreck mesh when destroyed) or plain scenery (a van's base and roof, a
  flat-bed's rear).
- **The links.** Over 535 car and van groups on 63 maps (526 prefab instances of 42 templates and 9 bare pairs; the
  grounded Skyrangers left out): the body's `HidingPartner` names its glass (535); the glass's fragment columns
  (`DestructibleCache`) name the body and parts (533); `AffectedChildren` of a body or a van's wall name its doors and
  panels (115: open-door cars and vans only); a van's building volume lists its parts in its floors' cached actors and
  mesh groups (53), its floor volumes' inclusion and exclusion lists a part (21).
- **The blast** is the body's own destroyed event (`RadialDamage`); nothing in it names a part, so a car without a door
  burns and explodes as a car.
- **The game's own cars without a part.** 31 of the 526 car and van prefab instances have a member with no instance:
  `PRE_FlatBedTruck` on EWI_ChryssalidHive without its left side cover, a `PRE_CarCompactAAllOpen` (DLC2_1_Portent)
  and a `PRE_SUVDriver` (URB_Highway1) without the driver's door, moving vans without doors, walls, or (two short
  vans) their building.
- **What the editor makes of it** (S22). An assembly's core always goes together: a car's or van's body and its glass,
  a door's leaf, a ladder (`compiler.assembly_core`, `families.json`'s `core`). The other parts go with it while the
  page's Linked pieces is on; with it off each is picked, moved, copied and deleted alone. The compiler builds the core
  with the parts the same edit takes along as one assembly, a part edited on its own as a piece of its own, and warns
  of a core edited in part. The Build already takes a deleted piece out of every other's `AffectedChildren` and every
  fragment column, and a copy of an assembly keeps only its own members' links.
- **In the game** (EXP-105): URB_Bar's sedan moved two bays without its deleted driver's door burns after a grenade
  and blows at the turn's change as one car (one 1000-damage blast, its glass cleared), with no error line; the farm's
  flat-bed without its left side cover leaves none of the cover's blocking in the battle's tiles (the quicksave against
  the original map's tiles), and its right cover moved to the ground stands alone, gives low cover, and is gone after a
  grenade. A quicksave and its load keep both maps' edits.

### F-139: A broken roof the game keeps whole broke further in battle
**Verified** (19 November 2026: fixed the same day, played in [EXP-83](experiments/EXP-83-kept-roofs.md) run A).
- **What.** F-138's fix turned `bPreventChunkRemoval` off on a broken piece that keeps its fragments, so its saved hole
  is drawn. The setting is all that keeps the game's roofs and floors whole: URB_Bar's roof mesh marks every one of
  its 81 fragments destroyable, as its walls' do, and 61 of the 63 slab components of the slab audit save the setting
  on. With it off, the roof breaks further under explosions, which the game's own roofs never do; broken roofs
  should behave as the game's.
- **What breaking further does** (the game's scripts, 19 November). A unit that isn't flying is put down on the ground
  below after destruction (`XComUnitPawnNativeBase.MoveToGroundAfterDestruction`; seen on a made floor in EXP-76 run
  E, T-47). A fracturing piece's columns list the props that go with them (`DestructibleCache`: the bar's roof lists
  its two air-conditioning units and three lamps), which then take the blast's damage; a made roof lists only its
  break group's. A dying unit's body can knock pieces out of such a piece and fall through it (the death scripts
  check the setting).
- **Fix** (`made_blasts.cut`, `frac_walls.cut_copy`, `broken_made`; `native_copy.break_component`). A broken piece that
  keeps its fragments keeps the setting and draws a mesh with the fragments out cut away: a made piece's own mesh made
  so (its name `<mesh>_Cut_<digest>`), a map piece's a copy of its mesh in our forced-export package `XComMapEdCut`
  (its vertices, so the lightmap still fits, its tagged properties, a copy of its body setup), one copy for each mesh
  and hole. The cut keeps every fragment's record, each section's kept triangles in order, moves the inside faces of
  the fragments beside the hole to a section of their own (drawn, as every fragment counts as shown), and makes the
  collision tree again from the kept triangles. The painted array and DestroyedChunks are still saved. The editor's
  Breaks further in battle (the record's `breaksFurther`) asks for F-138's way instead; the export says which pieces
  keep their fragments (`keepsPieces`, export 36), so the tick shows only on them and on copies made from them.
- **Played** (EXP-83 run A). The bar's roof built broken and kept whole loaded with the cut mesh and no log line about
  it; its hole drawn as in EXP-82, the tiles over it the bar's floor, the roof's tiles beside it walked. A grenade on
  that roof made no new hole. The roof's other piece, let break further, broke under a grenade into a hole about seven
  or eight tiles across, the tiles under it worked out again; the air-conditioning units on it stayed in place, drawn
  without their grilles. The soldier who threw from inside that hole stayed at roof height until her next move (T-47).
- **Not covered.** The simple collision boxes of a made roof still cover its hole (the game's tiles and lines of sight
  go by the triangles: EXP-81's made wall was walked and shot through such a hole).

### F-138: A piece that keeps its fragments drew its painted-out ones
**Verified** (19 November 2026: seen in [EXP-81](experiments/EXP-81-sizes-and-breaks.md) run A; fixed the same night,
played in [EXP-82](experiments/EXP-82-map-breaks.md) run A).
- **Seen.** A made roof (a copy of URB_Bar's roof `XComFracLevelActor_3` made from numbers) with 3 of its 15 fragments
  saved painted out (`EditorPaintedVisibleFragments` 0, `DestroyedChunks` their boxes) was drawn whole in the game,
  its paving running on over the middle. A made wall (a copy of the bar's inside wall) built broken the same way was
  drawn with the hole, and units walked, had no cover and shot through it. A grenade thrown on a made roof slab of the
  same look left it looking whole (not settled whether it burst on the slab).
- **Why, as far as known.** The roof's component saves `bPreventChunkRemoval` on (its donor's; 61 of the 63 slab
  components of the slab audit do); the wall's donor has no such setting, and a made floor from the bar's upstairs
  floor, which has none either, broke where a grenade burst (EXP-76). The game's own scripts read the setting only to
  skip such pieces when a dying unit falls on them; what the native code does with it is not known. The game draws
  painted fragments by the array when the component attaches (its checkpoint code sets the array, reattaches and
  clears it).
- **Fix candidate.** A piece built broken (a made one's blasts, or one of the map's: E5, E6) has
  `bPreventChunkRemoval` turned off where it is on, its own or its archetype's (`frac_walls.keeps_chunks`,
  `allow_chunk_removal`); the Build's log says so. Such a piece then breaks further in the battle, as walls do.
- **Played.** In EXP-82 run A the bar's own roof, broken where it stands, showed one jagged hole with the bar's inside
  seen through it, and a made roof of the same look showed a five-sided hole at its middle, both with the setting
  turned off. How such a roof breaks further in the battle: F-139 (EXP-83 run A), where a piece keeps the setting
  unless Breaks further in battle is ticked.

### T-47: Grounded units have a post-destruction landing event

**Answered for a made floor** (18 November 2026, [EXP-76](experiments/EXP-76-floors-and-roofs.md) run E). Was open for fractured floor tiles. The installed pawn script waits for the tile rebuild, skips units in flight,
snaps down to a collision surface and refreshes the tactical position. A destructible prop's mesh-swap action
dispatches the event for pawns based on it. A fragment disappearing from a floor has yet to demonstrate that
dispatch, a valid landing or a tactical HP loss. A fractured column can damage linked props and pass a hit to
one neighbouring column per link. A multi-storey support rule needs additional logic.
See the [floor collapse audit](experiments/EXP-28-floor-collapse-audit.md) for the donors, native caller,
Kismet options and gameplay controls.
- **Run E.** A soldier stood on a made floor (a copy of URB_Bar's upstairs floor, made from numbers) when a grenade
  broke it. The game logged "Extended Base tile is not a floor tile" and "Debugged invalid location" for him and put
  him on the ground below; on the next turn he was in play with his moves. Whether he took fall damage was not read
  (invincibility was on).
- **EXP-83 run A** ([EXP-83](experiments/EXP-83-kept-roofs.md), 19 November): a soldier threw a grenade from her tile
  on the bar's roof piece `XComFracLevelActor_7`, let break further, and the hole it made took her tile. She stayed
  at roof height (z 468, her marker drawn over the room below) through the aliens' turn and into turn 2, with no log
  line about her: no "invalid location", no fall, no damage. Ordered to a bar-floor tile on turn 2, she moved four
  tiles and ended on the bar's floor, not on the tile ordered. So the landing event is not sent for every unit whose
  tile goes: here, a thrower standing on a map roof. Open: whether a unit other than the thrower drops, and what
  decides it (the thrower's own action still running, the map piece against a made one).

### F-07: Explosions treat our cars exactly like the map's
**Verified** (EXP-05 runs 3 and 7). A reference fact, not a defect.
- Damage = the projectile's `WorldDamage` (35) × random 0.75–1.25 × distance falloff 0.5–1.
- `Toughness_SMALLCAR` gives 500 health. `_Damaged` begins below 75 %, `_Destroyed` at 0. One HE grenade takes about
  15–25.
- In run 7 the map's car and ours took the same damage from the same grenade.

### F-08: Health must be set after the archetype is copied
**Verified** (500/500 from run 4 on).
- Cause: `PostBeginPlay` runs during `Spawn`, before `CopyFrom` sets the toughness, so `TotalHealth` comes out wrong.
- Fix: `CopyFrom` sets `TotalHealth` and `Health` from the copied toughness.

### F-09: Damage and destruction actions act on their owner
**Verified** (EXP-05 run 14: car 7 burned down and its explosion damaged three of our cars, which caught fire).
- Cause: the archetype's `DamagedEvents` and `DestroyedEvents` actions act on the object they belong to.
- Fix: `CopyFrom` gives each copy its own action objects (`new(self) Class (Template)`).

### F-10: Glass needs fragment columns or damage breaks nothing
**Verified** (EXP-05 run 6).
- Cause: the editor bakes `FragmentColumns` into every placed `XComFracLevelActor`: one per world tile, with clipped
  bounds, the fragments sorted by height and the car for collateral damage. The archetype has none.
- Fix: `XComMapEdSpawner.BuildFragmentColumns` builds them at the first tile rebuild.

### F-11: Glass health must be sized for the mesh
**Verified** (EXP-05 run 10: 9 columns shattered, no errors).
- Symptom: every hit logged "CachedFrag.FragIndex >= ChunkHealth.Num" and "REBUILD PATHING!", and nothing broke.
- Cause: `ResetHealth()` runs in `PostBeginPlay`, before our glass has its mesh.
- Fix: `XComMapEdGlass.CopyFrom` calls `ResetHealth()` after `SetStaticMesh`.

### F-12: Firaxis-only settings can't be set from UDK script
**Accepted.** Firaxis added settings that UDK's compiler doesn't know: `bUseVertexColorDestruction`,
`EditorPaintedVisibleFragments` and the rain render channel set in `XComFracLevelActor.PostBeginPlay`. They keep
their defaults. No visible effect has been seen so far.

### F-68: What breaks a piece, and its health, come from the toughness it names
**Open** in part (9 November, offline: the install's 101 maps scanned, the game's decompiled script read in
`<lab>\reference\XComGame-decompiled`; `test_destruction.py`, `browser_smoke.check_destruction`). A reference fact
behind the editor's Destructible and Health lines (export 17, `scene_metadata.destruction`).
- **The toughness.** Each destructible piece names an `XComDestructibleActor_Toughness` cooked into the map
  (`GameData_Toughness.Toughness_METAL` and the like), directly or through its archetype. The install's maps have 23
  kinds, from 10 health (`GLASS`, `DECO`, `EXPLOSIVE`) to 500 (`SMALLCAR`, `TRUCKS`). `Toughness_INVINCIBLE` sets
  `bInvincible`; glass, decorations and foliage set `bFragile`. No placed actor sets `Health` or `TotalHealth` itself.
- **Props** (`XComDestructibleActor`, and the doors and collectibles built on it):
  - `PostBeginPlay` sets `TotalHealth` from the toughness, or with none (9 props on the install's maps) from the
    toughness class's default, 3.
  - `ApplyDamageToMe` takes no hit if the toughness is invincible, unless the hit is the one damage class it succumbs
    to. A non-fragile prop takes only hits whose damage type causes fracture: explosion, flame, laser, plasma, minigun,
    melee, nuke blast and drone suicide, not `XComDamageType_Bullet`. Each hit counts 0.75 to 1.25 of its damage
    (F-07).
  - A collectible blows itself up when it is first damaged (`BecomeDamaged`: its health plus 255 as explosion damage).
- **Fracturing pieces** (`XComFracLevelActor`, `XComDecoFracLevelActor`):
  - A hit whose damage type causes fracture, or any hit on a `bAlwaysFracture` piece, breaks off the parts within its
    radius (`BreakOffPartsInRadius`, then the native `ApplyDamage`). A hit whose causer is a projectile (a rocket, a
    grenade, a shot) counts the projectile's `WorldDamage`; a hit with any other causer (an exploding prop), and any
    hit on a `bAlwaysFracture` piece, counts 1000 (`RecordDamageEvent`, the same in plain EW and both Long Wars;
    corrected 4 December 2026, [frac-hold.md](native/frac-hold.md): this line said an explosion's hit counts 1000).
  - The health of each part is kept in native code (`ResetHealth`, `ChunkHealth`, F-11): each fragment gets its
    toughness's `Health`, or 1 with no toughness or a `bFragile` one, at every load; `bInvincible` is never read for
    a fracturing piece ([frac-hold.md](native/frac-hold.md)).
- **Open:** 852 fracturing pieces on 44 maps name no toughness, ordinary walls and railings among them (URB_FastFood_EWI,
  URB_ResearchOutpost). The native code gives each of their fragments a health of 1 (read 4 December 2026, not
  played on an unassigned donor). The editor now shows 1 HP per fragment. F-423 tested an explicit 1 HP.

## Models that break (the asset library plan, stage B0)

Read offline on 18 December 2026 over the 152 maps a project can be made on (41,262 props), with
[audit_breaking.py](../tools/upk/audit_breaking.py); the counts are
[asset-library-b0-breaking-props-2026-12-18.md](evidence/asset-library-b0-breaking-props-2026-12-18.md). The game run
that judges the Build's breaking models is EXP-194.

### F-610 · How the game's props break: a hide or a mesh swap, on events with no time, and a shared toughness
**Verified** offline (the reading; the props themselves are the game's).
- **What a destroyed prop does.** Of 41,262 props, 22,175 are gone when destroyed (`Hide` on 21,576, a swap to no
  mesh on 599), 18,822 swap to a wreck mesh, 252 keep their look. An event is a struct saving `Action` alone (663
  damaged events save `Turns` too); every event's `Time` is 0. The array holds the mesh change first, then the effects
  and sounds, then the blasts.
- **The toughness** is one of the game's shared objects (`GameData_Toughness.Toughness_*`) on all but nine props; none
  lies under its actor. The editor's durability puts one under the actor (`native_durability`), which F-423 played.
- **No prop saves `bDestroysSurroundingArea`**: all have the class default, on (a destroyed prop damages what stands
  where it stood, `DamageSurroundingArea`). `TimeBeforeDeath` keeps its default, 10 s, on all but six.
- **3,482 props save no archetype** (the class default), the UFO maps' alien cover among them: an actor of this class
  with no archetype is the game's own, as the breaking cover block is (F-101).
- **So** a model that breaks is built as those props are: an `XComDestructibleActor` with no archetype, one destroyed
  event list (Hide, or a mesh swap first), a toughness under the actor, `bDestroysSurroundingArea` saved off (the
  plan's choice, the one thing no game prop does: B0 keeps it so the break damages nothing but by a blast the user
  picks).

### F-611 · A wreck's light: the destroyed record names the wreck's mesh, with its own lightmap or with none
**Verified** offline; what the game draws for the Build's records is EXP-194's.
- **The record.** The component's destroyed mesh-swap record names the swap mesh on 18,786 of 18,822 swaps. It holds a
  texture lightmap on 18,491, listing exactly the whole LOD's lights on every one, in the whole LOD's own atlas
  texture on 16,689; one shadow map on 11,456, none on 7,315; never shadow vertex buffers or painted colours.
- **No lightmap on 330**, 310 of them on a prop whose whole LOD has a texture lightmap: the UFO maps' alien cover
  (`AlienCoverDestro` wreck meshes), props with no archetype, no light environment and collision kept on the swap.
  The game ships a lit whole and a wreck with no lightmap of its own, unlit by any bake.
- **So** a model's wreck needs no lightmap to be a state the game has: B0 writes the record so (`light` 'none', the
  default), and a second state for the game run to compare, the quick build's flat light of a made piece (the
  record's lightmap one texel of the nearest lit piece of the map, and one texel of its shadow map: `light` 'even',
  KB-41). A wreck baked where it stands is not built: the relight would need a scene with the wreck standing for the
  model (the whole would otherwise shadow it from inside) and a write into the swap record, which is left for after
  EXP-194.

### F-612 · Props never break as one by their components; several actors do, through AffectedChildren
**Verified** offline.
- No prop has more than one mesh component, and `Hide` and the swap act on the actor's one `StaticMeshComponent`.
- 3,312 props list children in `AffectedChildren` (one to 17; 4,890 of them props, 952 links both ways): things that
  stand on others (a pallet's barrels, what stands on a filing cabinet), and cars' doors (F-256). A child follows its
  parent's state by `GotoState` (`SyncChildStates`, F-101), so a child at full health is destroyed with its parent.
- **So** a model of several cuts is one actor a cut, each linked to the others both ways, as the editor's groups that
  break together are (`native_copy.link_children`): the first cut carries the wreck, the effects and the blast, the
  others hide. Each cut takes damage alone (its own toughness), and the first to break takes the others with it; a
  cut entering the damaged state takes the others there too, where each is capped at half its health. See F-616 for
  the Build.

### F-613 · The effects and sounds props play are cooked into each map; none is always loaded
**Verified** offline (the placing; how each looks and sounds is EXP-194's).
- 46 particle systems and 44 sound cues are played by props' events (`PlayEffectCue` 41,675 destroyed actions,
  `PlaySoundCue` 36,309). Every one is an export of each map that uses it: none is imported and none is in
  Startup.upk. A map that lacks one must have it brought from a map that has it (transplant.closure: a debris
  template 56 to 189 KB, a car's explosion 4.6 MB, the grenade's and gas pump's 4.4 MB, a sound cue 101 to 496 KB).
- The commonest by what a user would call them: debris templates (`FX_Destructible_Templates.Masonry`, `Metal`,
  `Wood`, `Glass`, `Foliage`, `Machine_Human`, `Machine_Alien`) with their debris sounds; `P_Sparks_Burst` with
  `SoundFX.ElectricalSparkCue`; the fires `P_Fire_DamagedVehicle` and `P_Fire_Fill` with the looping
  `FireCarTruckCue`; the explosions `P_Car_Explosion`, `Generator_96x96`, `P_GrenadeExplosion`, `Gas_Pump_96x192`.
- The templates are sized and coloured per prop by an `EmitterInstanceParameterSet` (`Size_X`, `Size_Y`, `Size_Z`,
  `Chunk_Color`, `Dust_Color`, `Spawn`, ...) that the action names, and 31,086 actions add a weapon impact
  definition. The effect stands at the bottom middle of the component's bounds plus the action's
  `PositionAdjustment`.
- **So** a preset is a template, its sound and a parameter set made for the model's box; a map that lacks one gets it
  by the transplant stage (`breakAssets`, F-616).

### F-614 · A car burns, then explodes, by its events alone: a damage over time a turn later
**Verified** offline (the reading); in the game for the map's own cars since EXP-24; on a model, EXP-194's.
- **The car** (`PRE_SedanBFull_Arc1`, all 66 alike): `Toughness_SMALLCAR` 500. Damaged (at three quarters of its health
  or less; entering the state caps its health at half): the fire `P_Fire_DamagedVehicle`, the sound
  `FireCarTruckCue`, and `DamageOverTime` of 1000 explosion damage in an event of `Turns` 1, so at the next turn's
  change it is destroyed. Destroyed: the swap to its burnt mesh (collision kept), `P_Car_Explosion`,
  `CarExplosionCue`, and two `RadialDamage` of radius 165 and damage 6, 120 units each side of its middle.
- **17 cars on 7 maps save no archetype** and carry the same events of their own, with no damaged mesh: the recipe
  needs neither.
- **By size**: a small generator (10 health, one blast of 96 and 3, no fire first), a scooter (96, 3, fire first), a
  gas pump and a forklift (140 to 145, 6, fire first), cars (two of 150 to 175, 6), an excavator (180, 10), a tank
  (three of 195, 15) and an APC (four of 150 to 260, 10). Every blast is `XComDamageType_Explosion` with the default
  momentum; every damage over time 1000.
- What a blast deals to props and walls is native: a car's blast took about 241 from another car (F-18), and a hit on
  a fracturing piece by anything but a projectile counts 1000 (F-68). A save's load replays a blown car's blast (F-18,
  F-259) for the map's own cars too; the editor's run-time copies hold it back with a class of their own
  (`XComMapEdDestructible.HoldBackBlasts`), which an actor built into the map cannot use without the editor's mod
  installed: EXP-194 reads whether a broken model's blast replays.

### F-615 · What a broken prop leaves for cover: a wreck lower than its whole, with the whole's cover rules
**Verified** offline (the meshes' boxes; the tiles are the game's to work out at the break).
- Of the 18,822 wrecks, by the height of each mesh's box above the whole's foot: 8,127 go from low cover to none,
  4,441 from high to none, 3,891 stay high, 1,103 stay low, 1,061 go from high to low. 9,784 are under a third of
  their whole's height. Collision goes with the swap on 13,674 and stays, the wreck's own, on 5,148 (18,226 wreck
  meshes save a body setup).
- What decides cover stays on the actor and holds for the wreck: `CoverForceFlag` (low 1,085, high 201),
  `bIgnoreForCover` (16,923), `bPathColliding` (5,294), `bIgnoreForPathing` (9,240).
- **So** a model's wreck gives the cover its own collision gives, under the model's flags, and the wreck's forecast
  (`model_tiles.forecast` on the wreck's solids) is what the tiles should come to after the break; the Build stores the
  whole's tiles and the game works them out again when the mesh changes (`SetStaticMesh`, F-101).

### F-616 · The Build writes a model that breaks as the game's props are written
**Built offline** (18 December 2026, stage B0; [model_breaks.py](../tools/bake/model_breaks.py), contract section 26.7;
not played: EXP-194 judges it).
- **What is written.** The model's copy retyped to `XComDestructibleActor` with no archetype and its component's
  archetype the class default's; a toughness of its own under the actor (`Health`, `bInvincible` for one that never
  breaks); `bDestroysSurroundingArea` false; `DestroyedEvents` a `Hide`, or a `SwapStaticMesh` (its own
  `StaticMeshCue`, `OVERRIDE_Keep`) to a wreck, then effects (`PlayEffectCue` with its own `EffectCue` and, for the
  game's debris templates, an `EmitterInstanceParameterSet` sized to the model), sounds and blasts (`RadialDamage`);
  `DamagedEvents` a car's fire, its sound and a `DamageOverTime` of 1000 in an event of `Turns` 1. Each object saves
  what the game's own no-archetype props save (the flags, a net index, the same properties in the same order), and the
  destroyed record of a wreck with no lightmap is the 17 bytes the UFO cover's is.
- **What the retype keeps.** What the copy's old archetypes saved (the donor's archetype: on URB_Bar's hint piece its
  component's `bCastDynamicShadow` off and its `LightingChannels`) is written on the actor and the component, and
  `bPathColliding` and `bCanClimbOnto` where the class defaults would change them: the breaking model's whole draws,
  collides, takes cover and stores its tiles as the plain one does. Read back on the trial's 22 cases, the tiles the
  Build stored round each equal its forecast.
- **The wreck** is made as any model's at the placement's signed scale (a mirrored one mirrored), one mesh, its
  sections' slots after the model's, so the component's materials are the model's and the wreck's; its collision its
  own (a body setup and simple collision). On the trial's wreck it adds 0.41 MB to a map on disk and 0.84 MB in memory
  (a mesh of 226 KB and its body setup a scale, its colour texture and mask; its normal texture shared by content).
- **Without `breaks`** nothing of the module runs: a build with a stand-in module that refuses every use makes the
  same map, and a plain build made the same bytes before and after the change.
- **Plain Enemy Within**: every class written is the base game's (`XComGame`, `Engine`); the presets' effects and
  sounds are maps' own objects of Firaxis's cook, found by path or brought by the transplant. What a plain install
  needs checked: that the donor maps the presets name exist there (AlienBase01, Act2_Pier), and the explosion damage
  type's config.

### F-617 · A model of several cuts breaks as one through the Build's break groups
**Built offline** (18 December 2026, stage B0's trial; not played: EXP-194).
- The trial's several-cuts model (the specimen at five times its light density, made as two meshes on two actors):
  each cut a breaking prop of the same health, both in one break group, so each lists the other in `AffectedChildren`
  (`native_copy.link_children`). The first cut swaps to the wreck (made whole, standing where the model stands); the
  second hides. When either reaches 0 the game's `SyncChildStates` takes the other with it (F-101, F-612).
- **The limit**: each cut takes damage alone. A blast that reaches both is charged to each, and the cut it reaches
  hardest breaks first; the model's hit points are each cut's, not their sum. If the game refuses (one cut left
  standing), the alternative is one actor for the whole with its cuts as further mesh components, which no game prop
  does (F-612), or a model's cuts kept under one corner limit by a lower light density.

### F-618 · An effect or sound a map lacks is brought for a breaking model by the transplant
**Built offline** (18 December 2026, stage B0; not played: EXP-194).
- The native edit's `breakAssets` (`[{path, donor: {package}}]`) brings each particle system or sound cue as an asset
  from its donor (`transplant.stage_edit`, as the background sound's cue), unless the map holds it by path. On the
  trial's URB_Bar: `SoundFX.ElectricalSparkCue` from AlienBase01, 9 objects of 120 KB; `StoneRubbleMediumCue` from
  Act2_Pier, 11 objects of 411 KB. A break that plays one the map lacks is refused by name.
- The game's props replay their events' actions on a save's load (F-18, F-259), the blasts among them; a model is of
  the same class, so its blast is expected to replay on load as a car's does: EXP-194 reads it.

## Fire

### F-13: How map cars catch fire and explode
**Verified** (a police-car test played by hand, 23:40–23:43). A reference fact.
- Every explosion sets fires (intensity 2; 3 for alien weapons). Laser and plasma set intensity 1. AP grenades set
  none.
- After dealing its hits, `XComProjectile.DealSplashDamage` starts `DamageRadius / 96 + 1` fire volumes at random
  entries of `XComWorldData.PotentialFireColumns`. It does so only while the blast has left a tile rebuild running.
  - Destroyed glass columns add entries (native code), and so does a destroyed destructible (script).
  - While tiles rebuild, the volume waits 1 s before it is added.
- A fire on a car's tile deals `XComDamageType_AreaBurn` 8041 at the next turn change, which destroys the car.

### F-14: Our cars don't catch fire
**Verified** with a workaround (EXP-05 run 14): a grenade set car 7 alight, the next turn change burned it down, and
its explosion set three more of our cars alight. Was **Open** (EXP-05 runs 5–11: the map's cream car burned every time, ours never).
- Ruled out:
  - damage (F-07);
  - fire spots: our destroyed glass columns add them like the map's (runs 9–11).
- Fires are made on our cars, and then don't burn. Run 11: the grenade made 3 fire volumes. Two were on our car 9's
  glass, at (1697, −1297) and (1759, −1297), and one on the map car's, at (1775, −922). Only the map car burned.
- So the difference is in what a fire does once placed: fires only take on tiles the game counts as flammable
  (`IsLocationFlammable`).
- Run 12 (fire test build, 00:28): flammable tiles per height level.

  | | ground level (Z 0–64) | next level (Z 64–128) |
  |---|---|---|
  | map's cream car, as baked | 10/10 | 8/10 |
  | the same car after a runtime rebuild over it | 10/10 | 8/10 |
  | our cars before our rebuild (bare road) | 0–3 of 8–12 | 0–2 of 8–12 |
  | our cars after our rebuild | 8/8–12/12 | unchanged (0–2) |

  - A runtime rebuild doesn't strip flammability: the map car comes out the same.
  - Our rebuild does mark the ground level under our cars flammable, so the game treats our cars as flammable.
  - The level above stays unmarked for ours, while the map car has it.
  - Fires sit at window height (Z ≈ 157–160) and only take on a flammable tile there. So 3 of 3 fires took on the map
    car, and none of ours.
- Not the cause: the map car's placed properties are the archetype's (dumped from `URB_Bar.upk`), apart from
  location, rotation (yaw about −86°), tint, its own glass and baked lighting.
- Candidates:
  1. the rebuild keeps the baked flag where it exists and only adds ground-level flags itself, so the upper level can
     only come from the editor's bake;
  2. something about our glass or car makes the builder skip the upper level;
  3. orientation: ours face along Y, the map car along X.
- Run 13 (variant build, 00:37): every variant came out like our normal cars, so candidates 2 and 3 are ruled out.

  | car | ground level | level above |
  |---|---|---|
  | plain copy of the archetype (the game's own class) | 12/12 | 0/12 |
  | ours without glass | 8/8 | 0/8 |
  | ours turned like the map car | 14/15 | 0/15 |

- In the same run, a grenade put all 3 of its fires on the turned car's window-height columns; none burned before the
  game closed.
- **Cause (candidate 1):** a runtime tile rebuild marks only the ground-level tile under a flammable object. The
  window-height marks come only from the editor's bake; a rebuild keeps them where they exist but never adds them.
  This holds for anything we place at runtime, so it matters for remixed maps (EXP-07) too.
- **Workaround (built 00:41, deploys when the game closes; not yet tested):** our glass columns' bounds reach down
  below ground, so their centre, the fire spot, falls in the ground-level tile, which is marked. The top of the bounds
  is unchanged.
- Run 14 (00:43–00:46, `look-004557.png`):
  - The workaround puts our fire spots at ground level: 5 at Z 29.1, all counted flammable.
  - The grenade's 3 fires all went to the cream car's 3 spots (3 picks out of 8 spots; about an 8 % chance), so no
    fire landed on ours, and no tire fires showed. Untested so far.
  - Side note: our columns now log as damaged but not destroyed ("1/0", "2/0"), where before they were both. Check
    that broken windows still update line of sight.
- Run 14, second grenade (log 223.88, `look-004705.png`): all 3 fires landed on
  car 7's columns at ground level, (1385, −1297, 29) and twice (1384, −1383, 29), and **car 7 burns**. The flames
  show on its side and windows, not just at the wheels. The workaround works for catching fire.
- Turn change (log 385.11, `look-005019.png`): AreaBurn 8041 destroyed car 7. Its explosion (241 from car 7) took
  cars 6 and 8 and the turned car to 250/500, into the damaged (burning) state: our car blew up and set off a chain
  reaction.
- Still open: a fix for objects without glass. Nothing else of ours makes fire spots, short of the object being
  destroyed.
- Also learned: the patch's `XComRebuildWorldDataVolume` makes the game rebuild a cube about 1036 units around the
  row at level start (`XGBattle.DoWorldDataRebuild`), which covers the cream car too. So the map car's tiles had
  been rebuilt at runtime in every earlier run as well.

## Saves

### F-15: Spawned objects need the same names on every load
**Verified** (EXP-05 run 15: the reload matched every saved car and glass by name). What it brings back is F-17.
- Cause: checkpoints find actors by name. A spawned actor's name comes from its class's counter, and classes in
  XComGame keep counting for the whole session (`XComFracLevelActor_25` on the first load, `_46` on the next).
  Classes in the patch's own package start from `_0` on every load.
- Fix: everything we spawn is a class from the patch package (`XComMapEdDestructible`, `XComMapEdGlass`).

### F-16: A reload must not leave duplicates
**Withdrawn** (EXP-05 run 15). The assumption was that a save brings back a second, damaged copy beside our fresh
one. It doesn't: the save recreates the object in place, under the same name (F-17). `RemoveIfRestored` is removed.

### F-17: A reload brings spawned objects back without their mesh
**Verified** (EXP-05 run 16, 09:55, `look-095539.png`): the wreck came back visible and giving cover, and the
burning car came back burning. Found in EXP-05 run 15 (`look-005426.png`).
- Symptom: after a save and reload, the burned-down cars were gone; only their fires were left, and units could path
  through where they had stood.
- Cause:
  - A save keeps only damaged destructibles and glass (`ShouldSaveForCheckpoint`: not `_Pristine`, or a damaged
    column).
  - On load it first matches records to the actors the map itself contains. A spawned one isn't among them, so it
    logs "Not Found … Recreating actor" and spawns the saved class under the saved name, replacing our fresh one in
    place.
  - The recreated actor has only class defaults plus the record: health, state, which damage and destruction actions
    had fired, and, for glass, the broken fragments and the columns. It has no mesh, materials or events. So it was
    invisible and had no collision, though its state (Dead, `_Damaged` with the saved health) and its fires were
    right.
  - Pristine cars aren't saved, so they come through untouched. That is why the first reload test passed (F-15).
- Fix:
  - `XComMapEdDestructible` and `XComMapEdGlass` override `PostBeginPlay`. A recreated object finds the spawner whose
    `Main` or `Partner` already points to it; that is never true during a normal spawn, because the spawner sets it
    after `Spawn` returns.
  - It then calls `RestoreLoaded`, which re-copies the archetype (mesh, materials, events, toughness, cover) and the
    paint, and rebuilds the tiles 0.5 s later. The game's own load code then applies the record on top: health, state,
    the wreck mesh swap, the fire and the broken glass.
  - Not `ApplyCheckpointRecord`: the game's takes no parameter, UDK's fracturing actor declares one with a record
    parameter, and the glass can't override both.
- Also: the Dead state normally stops ticking, so a car loaded straight into Dead would never compute its light
  environment, and its wreck would render black (F-02). `XComMapEdDestructible` keeps ticking in Dead.

- EXP-07 copies (**verified**, run 25, `look-154636.png`: after a reload, the walls were still damaged and
  burning as expected): copier copies come back the same way, rebuilt in place under their saved names. Each copy class asks its
  copier from `PostBeginPlay` (`XComMapEdCopier.RestoreLoaded`), which copies the source onto it again before the record
  is applied. The log showed three walls and five destructibles restored. It relies on copies getting the same names on
  every load (they are spawned in the same order).

### F-18: On load, a wreck's explosion goes off again
**Verified** (EXP-05 run 17, 10:02, `look-100225.png`): after the reload, our wreck and the burning car 8 (250/500)
came back with no explosion during the load. The map's own wreck didn't re-explode either, so the replay was ours
alone. Found in EXP-05 run 16.
- Symptom: the white car 7 was burning at the save (`_Damaged`, 186/500); after the reload it was destroyed but
  looked intact, no longer burning.
- Cause: applying a saved record replays the destruction actions that had fired (`Action.Load`, native), the
  explosion (`XComDestructibleActor_Action_RadialDamage`) included. At load, car 8's wreck dealt its 241 again
  (log 125.30) and took car 7 from 186 to −30.
  - The map's own wrecks don't do this (run 17); only our recreated ones did.
  - Copies made in the map (EXP-24 run 2, 8 November, Police Station): on load the game replays the two blast actions
    of every car destroyed before the save, the map's own (1059, 1070, 1071) and the copy (1096) alike, with no unit
    hurt and nothing new broken (all were wrecks already). So the map's own wrecks do replay, at least there; the
    copy acts as they do and needs no hold-back.
- Fix: `RestoreLoaded` calls `XComMapEdDestructible.HoldBackBlasts`, which takes the explosion actions out while the
  record is applied. `ReleaseBlasts` puts them back a second later, marked as fired if the save says they had. A car
  saved burning still explodes later.

### F-156: A built map whose tiles still named actors the Build took out of the level crashed the game on saving
**Verified** (22 November 2026, [EXP-91](experiments/EXP-91-smaller-built-maps.md): found while checking F-151's fix,
the cause proved by a patched map and the fix played the same day: save, load and save again).
- **Seen.** The reported user's project (a CLrgScout_City variant: 166 copies, 119 of them pieces of other maps, 328
  pieces deleted, one of them a building, light and effect edits), built with and without F-151's fix, in hidden runs
  on the lab copy (LWR 2.06, `--saving`, no aliens): F10 right after turn 1 with nothing moved, and the game ends
  0.2 s later (an access violation) after `--- CHECKPOINT STARTING ASYNC WORK (Serialization) ---`, at
  `XComEW.exe+0xa0ff2b`. The game's own CLrgScout_City saves and loads in the same setup. Not the hypervisor (T-07).
- **Where.** `XComEW.exe+0xa0ff2b` (0xE0FF10) is `UObject::IsA`, walking `this->Class` (+0x34) up its super classes
  (+0x48); `this` held 0x10004 or 0x10006 where its class should be: freed memory. Its caller (0xEDCB00) is the save
  archive's writer of an object reference: if the object is an Actor, it looks it up by name.
- **Cause.** The map's tile data (XComWorldDataContainer, written natively) names actors by export index: each floor
  tile its floor piece and floor volume, each neighbour link its path object, each interact point its actor. A Build
  that deletes a piece takes it out of the level's actor list and leaves its export; the tiles still named it. The
  game frees an actor that is not in the level's list once the map has loaded (the tiles' native references don't
  keep it), and where the battle's start-up rebuild does not work a tile out again (no rebuild volume reaches it),
  the tile still points there when the save writes the tile data. Here: 1,233 floor-volume references to the deleted
  building's two floor volumes and 3,102 floor-piece references to deleted pieces, 61 and 143 of them outside every
  rebuild volume; 66 interact points of deleted interactive pieces.
- **Proved.** A quick build of the project crashed the same way; the same build with every such reference set to none
  (no other change) saved and loaded.
- **Fix.** The Build clears them after it writes the map (`native_copy.forget_taken_out`, `world_grid.forget`): a
  floor piece or floor volume taken out of the level becomes none (as the bake has a tile with no floor piece or
  outside every floor volume), a link through a path object taken out is dropped, as an interact point of an actor
  taken out (a tile left with no point saves none). Across the install's 96 maps no tile names anything outside its
  level, so this changes no map but a Build's. The full build of the project with it: save, load, save again.
- **Left.** A tile outside every rebuild volume whose floor piece was deleted keeps its floor (now with no piece
  named): the Build's rebuild volumes decide which tiles the battle works out again, as before. The rewritten tile
  data goes at the package's end and the old bytes stay (3.3 MB in this map), as for the diagonal tiles.

## Removing map pieces (EXP-07)

### F-265: A deleted piece's hidden Long War cover block stays, giving cover and blocking sight where nothing is drawn
**Verified** (6 December 2026, EXP-132 on the LWR v3 lab copy: with a dumpster and a van deleted, their tiles walk,
give no cover and let sight through, and the kept dumpster keeps its block's high cover). Fixed the same day on branch
bug-b23-kb39 ([cover_helpers.py](../tools/viewer/cover_helpers.py), the compiler's `hide_cover_helpers`; KB-39 out of
KNOWN-BUGS.md). Found 28 November 2026: a report on a project built on URB_Bar, its
pieces deleted by hand and cars and props of other maps placed; read offline from the project, URB_Bar's export 52 and
the compiler; not played.
- **The report.** Cover shields on empty tiles beside the project's cars, and a soldier's sight stopped by nothing
  drawn, at the places of the map's dumpsters and moving vans.
- **What stands there.** URB_Bar's records stream `patch_bar` and `patch_hide_randomized_objects` (no pieces). Besides
  its two hidden ladders, `patch_bar` holds 15 hidden `XComLevelActor`s on `CoverPatch` box meshes, each in place of
  one of the map's pieces:
  - two `CoverPatch.High2x2` (2 by 2 tiles, high cover), `XComLevelActor_1` and `_3`, on the map's two dumpsters
    (`XComDestructibleActor_61` and `_62`, `Dumpster_A`), at (-2688, -1344) and (-2304, -1344);
  - thirteen `CoverPatch.highcover` (a tile each, high cover) filling the map's three moving vans: five round
    (-2166, -1200), four round (-2544, 912) and four round (1872, 1392).
  The project deletes the dumpsters and every part of the vans; nothing of it deletes or can delete the blocks.
- **Why they stay.** A delete takes the piece out of the map's level and puts a rebuild volume over its tiles
  (`native_copy.hide_tiles`). The battle's rebuild of those tiles finds the patch's block, streamed with the map, and
  gives them its cover. The compiler takes a patch level's hidden piece out of the variant's copy of the level only
  for a deleted or moved ladder (`ladders.helpers`, `compiler.hide_helpers`, `stream_copy.py`): on this project the
  spec's `streamHides` is `patch_bar: XComLadder_11, XComLadder_15`, and no block. The page draws a patch level's
  pieces for reference and never edits them (`piece_records.js isStream`), and these are hidden.
- **Wider.** Of the 40 maps exported on the checking computer, 24 have hidden `CoverPatch` pieces in Long War patch
  levels, from 1 to 24 each: URB_TruckStop_EWI 24, URB_LiquorStore 23, URB_CommercialRestaurant 19,
  CLrgScout_DeepWoods, DLC2_2_Deluge, URB_Bar and URB_PierA 15 each, AlienBase01 and URB_CommercialStreet 11 each, and
  15 more maps of the city, the UFO sites, EXALT HQ and the DLC. Long War 3 beta 20's `patch_bar` is the same file
  (same SHA-256), and its URB_Bar records stream it.
- **Workaround, the same day.** Clear map's part **Long War's patch levels** (project schema 13): the variant's records
  stream none of Long War's patch levels, as a cleared map's do (KB-23, F-163), and nothing of the map's own is taken.
  The compiler notes it (`patches-dropped`). Its price is the rest of each level: its ladders, lights, rebuild volumes
  and the scripts that change the map's pieces as it loads. On the reported project with the part ticked, the
  compiler gives `dropPatches` and no `streamHides`, and a quick Build's records stream no patch level (checked
  offline; not played).
- **The fix (6 December).** The Build takes a patch level's hidden cover block out of the variant's copy of the level
  when every map piece it stands in is deleted or moved, as a ladder's helper is (`streamHides`), with a compile note
  (`cover-helper`); a block only some of whose pieces go stays, with a note. Read first on the 40 exported maps
  (the plan's K0):
  - the blocks are the hidden actors on `CoverPatch` meshes that are no floors: `highcover` (165), `High3` (30),
    `Wall` (16, some laid flat as floors), `HalfCover` (4), `High2x2`, `Cover2x4` (2 each), `CoverSmallCar` (1); the
    `Floor`, `Floor4`, `Floor20x2`, `Floor21x2`, `Floor5` and `floor2` ones (47) are hidden floors (Liquor Store's 23
    and Commercial Street's 11 are all floors). The export has each mesh's bounds (no export change);
  - a block stands in a map piece when the piece collides and gives cover by its flags (not the environment, the
    backdrop or a volume), covers a quarter or more of the block's footprint, and rises through it (half a storey
    shared, its top above the block's middle). The fences beside the Bar's dumpsters, which a 2 by 2 block reaches
    over whole, give no cover by their flags, nor do its trash piles and road paint, so each dumpster's block stands in
    the dumpster alone and each van's in its cab and base. Semis and moving vans elsewhere match their cabs, Deep
    Woods' `High3` blocks its rock plateau, Deluge's its towers' main pieces; a few blocks match nothing (some of
    AlienBase01's, three of Deep Woods' below its ground, one wall on a Slaughterhouse ladder) and stay;
  - every block on the exports that have them (41 and on) lies inside one of its level's own rebuild volumes as the
    battle reads them (F-150): the battle reworks its tiles at its start, with the block or without it, and the base
    map's baked tiles never held it. So the Build adds no rebuild volume for a block.
  The dumpster blocks are named by patch_bar's script (`SeqAct_AddDestructibleActorEvent`, which destroys each block
  with its dumpster: EXP-03); emptying a block's slot leaves that script acting on an actor never spawned: in EXP-132
  it logs two script warnings (Accessed None) as the level loads, and nothing else comes of it.

### F-19: The map's destructibles are neither bStatic nor bNoDelete
**Verified** (EXP-07 run 2: 413 actors hidden, the bar gone from view). In run 1 the hider skipped all 306 destructible props inside the
bar, because it took only actors with one of those two flags as placed by the level.
- Fix: `XComMapEdHider.IsHideable` decides by class alone (meshes, fractured actors, doors, physics actors, emitters,
  decals) and still skips anything a patch spawned.

### F-20: Actor bounds come back empty for the level's walls and props
**Verified** (EXP-07 run 2). In run 1, `Actor.GetComponentsBoundingBox` gave an empty box for
the bar's walls, roof and props: 190 of them read as lying wholly below 40 units and were kept as "ground". It works
for spawned cars, so the engine call probably counts only some components, such as colliding or attached ones.
- Fix: `XComMapEdHider.ActorBox` builds the box from each primitive component's own `Bounds`. An actor with no
  bounds at all is placed by its location, never counted as ground, and logged.

### F-21: With the bar's volumes switched off, its roof stays hidden and can't be reached
**Open** (EXP-07 run 1, `look-102035.png`). The hider took the bar's building, floor and cursor volumes out of play
(no collision) but, after F-19 and F-20, hid almost none of the building. Then:
- the bar showed its ground floor working normally, but no roof;
- an alien pod stood on the roof, where the roof's tiles were still floor tiles;
- the camera couldn't rise to the roof level there, and no soldier could be sent up.

- Likely cause: the cutaway shows floors through the building and floor volumes, and the 3D cursor climbs through
  the cursor volumes. With them gone, the building may stay in its "first floor only" state and the cursor can't
  climb. This doesn't matter once the whole building is hidden; it matters if a remix keeps a building's volumes.
- Found 4 Nov (step 3b): URB_Bar's `XComCursorVolume_1..3` span the whole map, one per storey (z 0..210, 210..402,
  402..594), and their centres lie in the bar's box, so the hider took the cursor's upper storeys out map-wide. The
  hider now keeps cursor volumes (unless `bHideCursorVolumes`), and a remix brings its own building and floor
  volumes (patchtool's `building` field). To check in game: step 3b.

### F-22: Hidden pieces with no collision still fill their tiles and give cover
**Verified** (EXP-07 run 3, 10:34, `look-103456.png`): after the rebuild, the bar's ground level is 510 of 510 floor
tiles, with 0 occupied, 0 high cover and 4 low (at the box edge). Before, it had 263 occupied, 122 high and 92 low.
No cover or invisible walls were left. Which of the three run 3 changes did it is not
known: they went in together. Found in run 2. In run 2 the hider hid 413 actors: the bar's walls, roof, props,
doors and effects. The bar was gone from view, but units still pathed around the old walls, and those walls still
gave cover (`look-102604.png`, `look-102701.png`).
- The rebuild did run, and it took out every floor above the ground (roof 300 → 0 floor tiles, tables and the
  bar top too) and the upper levels' cover. It left the ground-level cover (122 high, 92 low) and the occupied count
  at every level exactly as before. So floors come from traces, which our collision changes affected, while
  occupancy and cover come from something else.
- Lead: the rebuild's occupancy step goes through the cover interface (`ConsiderForOccupancy`, `ShouldIgnoreForCover`).
  Level and fractured actors default to `bAlwaysConsiderForCover=true`, and fractured walls count tiles by fragment
  column, which is how a wall that is blown open stops blocking.
- Run 3 tries, all at once:
  - `bAlwaysConsiderForCover` off and `bIgnoreForCover` on;
  - every fragment hidden;
  - every fragment column marked damaged and destroyed.

  It also logs the collision flags left on the first actor of each class, and traces a probe line through the old
  front wall (plain trace, box trace and `XComWorldData.WorldTrace`) before and after.

### F-23: Other streamed levels sit at the world origin, inside the bar's box
**Verified** (EXP-07 run 3: 407 hidden instead of 413, and the leftover blue dots gone). In run 2 the hider also hid emitters of other streamed levels: one set at
(0, 0, 0) and one placed symmetrically around the origin, most likely from `CIN_DropshipIntros`. The origin lies
inside the bar's box.
- Fix: only actors whose level (`Outer`) is the base map's persistent level or the patch's own are taken.

### F-24: The ground keeps the removed building's baked shadows
**Accepted for now** (EXP-07 run 2, `look-102604.png`). The kept floor slabs and pavement still show dark patches
where the walls, bar and tables stood, because their lightmaps were baked with the building in place.
- Ways out:
  - replace the ground pieces with dynamically lit copies (as for the cars, F-02);
  - cover them with new floor pieces;
  - or accept the shadows inside a new building that covers the old footprint.

### F-25: Hidden walls still block line of sight
**Verified** (EXP-07 run 4, 10:44, `look-104403.png`, `look-104416.png`). The probe's `WorldTrace` now passes the old
front wall (after hiding and after the rebuild), and a soldier is offered a squadsight shot across the cleared area.
Sight across it looked normal. Found Confirmed in game in run 3 (10:38, `look-103810.png`): line of sight looked off,
a drone in view was not seen.
- Likely cause: level and fractured actors carry `VisibilityBlockingData.bBlockUnitVisibility`, true by default. The
  game's line of sight follows it rather than collision. In the log (run 3): The probe line through the old front wall (x −1056, y −120 to 400, z 64) hit
`XComDecoFracLevelActor_11` (`Core_384FacadeB`) at y 184 before hiding, with all three traces. After hiding and the
rebuild:
- `Trace` hits nothing, both as a line and as a box;
- `XComWorldData.WorldTrace` (check type 4) still hits the same piece at the same point.

So that trace ignores the collision flags, the hidden flag and the hidden fragments.
- Fix tried: the hider sets `bBlockUnitVisibility` off on every hidden level and fractured actor. The stub
  declares the member without `const`, so script can set it. The probe's `WorldTrace` should now pass.

### F-26: A hidden door still offers "open door"
**Verified** (EXP-07 run 4: no door action any more). In run 3 a soldier standing where a bar door had been was offered the door
action, with no door there (`look-103810.png`).
- Cause: the hider removed the door's interaction points before rebuilding, and the rebuild's interaction step
  most likely added them back from the hidden door.
- Fix: as the game's own `XComInteractiveLevelActor.OnDisableInteractiveActor` does, the door goes to its
  `_Inactive` state before the rebuild. Its points are also removed again once the rebuild is done.

### F-27: The cutaway shows a switched-off building's effects again
**Fixed** (4 Nov), to confirm in the next run. In run 4, with the bar's building and floor volumes out of play, five
of its hidden emitters were shown again: `Emitter_4`, `_13`, `_14`, `_37` and `_45`, high on the back wall (z 333).
It happened at 61 s and again at 74 s, and the hider's check hid them again each time. They are the effects the
bar's floor volumes list (`m_aInclusionActors`), so the building's cutaway code still runs over those lists. Nothing
was seen in the game.
- Fix: the hider's check now runs every 3 s for the whole mission, not just the first minute. It deactivates a
  re-shown emitter again too.

### F-28: Copied walls render flat black
**Verified fixed** (EXP-07 one-wall run 4, 11:31, `look-113151.png`: all walls lit now).
- Fix: `XComMapEdWall` makes its own `DynamicLightEnvironmentComponent` (`MyLightEnvironment`, in `Components`) and
  gives it to the fractured component, as `XComMapEdLevelPiece` does. The `LightEnvironment0` inherited from
  `FracturedStaticMeshActor` logged as enabled and dynamic, yet left the copy black.
- Cause: in the `XComFracLevelActor` stub, `Components(0)=…LightEnvironment0` is an unresolved reference (the
  compiler warns "Invalid property value in defaults"). So in our classes the inherited light environment was never
  in `Components` and never attached.
- Not needed: switching off environment shadowing, the static index buffer, or the lit overlay. All four fractured
  variants rendered lit.

Narrowed by run 3 (11:11, `look-111143.png`): the same mesh and materials copied as a plain static
mesh with a light environment (`XComMapEdLevelPiece`) render lit, and the
fractured copy beside it is black. So it is the fractured component's drawing path, not the materials.
- The game's own `FracturedStaticMeshActor` (decompiled from a copy of `Engine.upk`) never gives its fractured
  component a light environment: placed walls draw only with their baked lightmaps, so the lit-by-environment path
  may never have been used for fractured meshes.
- Run 4 tests, side by side: the wall's own fresh light environment (with a test point light next to it); no
  environment shadowing; the static index buffer (`XComMapEdWallStaticIB`); and, as the fallback, a lit plain-mesh
  overlay drawn while the wall is whole, with the fractured mesh shown from the first damage.
- Run 3's test light failed to spawn: `PointLightMovable` is `bNoDelete`, like every `Light`. `XComMapEdLight` (a
  plain `Actor` with a point light component) replaces it.

Earlier: the Dynamic channel didn't help (one-wall run 2, 11:06, `look-110627.png`: the walls
were still black). At load and 5 s later, the copy's lighting setup was as intended:
- the dynamic light environment is set, enabled and dynamic;
- precomputed shadows are off;
- the Dynamic channel is on. The Static channel reads False, though the defaults set it;
- ticking is on, and the state is the class's own.

So the setup isn't the cause. Next guess: the wall materials lack the light-environment shader variants, because
the cook kept only what the map used, and the walls only ever used lightmaps. Run 3 compares the same wall drawn
as a plain mesh (`XComMapEdLevelPiece`), which is how the working car copies are drawn, and adds a movable test
light. First seen in In EXP-07's one-wall test (run 1, 11:00 and 11:01,
`look-110024.png`, `look-110137.png`), the copied storefront (`XComMapEdWall`) was flat black, darker than the lit
floor, fire and windows around it. Next to the lit fire it is plainly unlit.
- Likely cause: `XComFracLevelActor` takes only the Static lighting channel. The destructibles that light correctly
  as copies (the cars, the copied windows) take Static and Dynamic. The copy already has its dynamic light
  environment, precomputed shadows off and ticking on, as for F-02.
- Fix tried: `XComMapEdWall` takes the Dynamic channel too. The copier logs the first wall's lighting setup at load
  and 5 s later: environment, enabled, dynamic, precomputed shadows, channels, tick and state.

### F-29: Copied walls don't block line of sight
**Verified fixed** by seeding the map's baked tile data (runs 11 and 12, `look-125423.png`); cause found in EXP-07 one-wall run 5 (11:41, `look-114112.png`, `look-114300.png`). The copier's tile log
shows, for each wall, the rows where the game counts the tiles either side as seeing each other
(`IsAdjacentTileVisible`). Those are exactly the rows with no occupied tile at the wall on level 1 (unit height),
though `WorldTrace` hits the wall there. Both see-through spots found in the game are on those rows.
- Level-1 occupancy by a wall appears almost only where a hidden base-map piece stood at that height: wall 1 0 of
  24 tiles, the others 13 to 17 of 15 to 18. At ground level every wall is occupied along its length.
- The fragment columns are the same on every copy, so the copies' own data isn't the cause.
- So a runtime rebuild (`RebuildTileDataExtents`) re-checks a tile above the ground only where the baked data had
  something. The plain-mesh copy only looked solid in run 3 because it stands over an old wall of the bar.
- Run 6: `XComWorldData.BuildWorldData` over the level volume, once after hiding, crashed the game 3.6 s in ("Fatal
  error!", 11:51). It can't be used in the game.
- Run 7: the game's wall and level-piece classes set the Firaxis-only `Actor.bStaticCollision`; its destructibles
  don't. Walls 1 and 4 turn it off (`XComMapEdWallNoStatic`), walls 3 and 4 turn off `bWorldGeometry`, and wall 5
  repeats run 5. Result: every wall matched run 5 row for row, so the flags aren't it.
- Run 8: every tile is stored (the visibility index is the plain grid index), and marking wall 1's tiles as water
  (`SetIsWaterTile`) before the rebuild changed nothing.
- Run 9: `UpdateBuildHeightTiles`, set before the rebuild, was read (the game cleared it) and changed nothing.
- Run 10: a destructible van side panel and an oven copied onto empty tiles beside wall 1 don't register above the
  ground either. So it's any geometry added at run time, whatever its class or flags.
- **Cause, from the native code** (`research/native-code-notes.md`): `RebuildTileDataExtents` queues a tile only if
  its baked static flags have a bit in `0xFFF`. Empty tiles are never re-checked, and no native that script can call
  sets those bits.
- **Fix (verified in the tile log, run 11, 12:33):** `tools/upk/seed_tiles.py` seeds bit `0x1` in the map's baked static
  flags on the tiles new pieces cross. Seeded wall 1 now blocks on every solid row, like the plain copy over an old
  wall, and the seeded van panel and oven are occupied above the ground. The unseeded walls 3–5 kept their holes.
  The seeded `URB_Bar.upk` is in the lab copy; the original is kept to restore.
- Built into patchtool (4 Nov, run 12): a spec with `map.name` gets its copies', spawns' and actors' tiles
  planned from the map inventory and seeded at deploy, and an `XComMapEdTileSeeds` actor rebuilds exactly those
  boxes at load (`tools/patch/README.md`, "Tile seeds").
- Seen in game (run 12, 12:54, `look-125423.png`): all five seeded walls block, and no aliens were seen through
  them: line of sight blocking looks normal.

Seen first in run 4 (11:33, `look-113343.png`, 11:33, `look-113343.png`): a soldier at tile (21,23), against wall 5's west face,
sees through the wall and leans as if at a gap. Only this tile lets sight through the wall; the cursor's tile,
(21,22), does not. Wall 5 is the overlay variant: its
fractured mesh is hidden. The other walls weren't checked: no aliens were near enough. The leaning suggests the
cover data at that tile has a peek flag, as at a wall's end. Run 5 logs each copied wall's fragment columns and the
tile data along it: cover flags, occupancy, `IsAdjacentTileVisible` across it, and `WorldTrace` at two heights.

Earlier: verified for the plain-mesh copy (EXP-07 one-wall run 3, 11:13, `look-111343.png`: the new wall
blocks sight, aliens to the top left seen and not the ones on the right). The fractured copy blocks all three
probe traces too: line, box and `WorldTrace` hit `XComMapEdWall_5` at x about −1836. Every copy is world geometry,
collides and blocks, and the walls block vision. So run 2's sighting most likely went past the wall's end or through
the storefront copy's windows. Still to see by eye on a fractured copy.

First seen (EXP-07 one-wall run 2, 11:06, `look-110627.png`). A soldier saw two aliens through the copied solid back
wall (`Core_384BackA`). The copies block movement and give cover (run 1), and the copier ran before the hider, so
they took the sources' intact vision flag (`bBlockUnitVisibility` true). Line of sight follows that flag (F-25).
Run 3 logs every copy's world-geometry, collision and vision flags, and traces probe lines through both back-wall
copies (plain trace, box trace and `XComWorldData.WorldTrace`).


### F-30: A moved ladder can't be climbed; a hidden one still can
**Fixed** (EXP-07 run 21, `look-145109.png`: the new ladder looks climbable, the old one no longer; climbing down
still to check). Found in step 3b run 13
(`look-131115.png`, `look-131217.png`).
- Cause: a ladder is two baked neighbour links in the map's world data (bottom tile ↔ top tile, traversal types
  climb ladder and landing, two positions, the ladder actor as path object). Moving the actor doesn't move them, and
  the runtime rebuild makes none for it. The hidden bar's other ladder kept its links, so it could still be climbed.
- Tried (run 15): `tools/upk/world_links.py` moves a path object's links in the map's baked data, and patchtool
  does that at deploy for every piece a copier moves (doors and ladders). The ladder still couldn't be climbed. The
  rebuild probably replaces the links of the tiles it processes (native notes), yet the hidden ladder's survive.
- Run 16 (A* probes, `XComWorldData.GetAStarPath`): the moved links are there at load (a 1-tile climb) and gone
  5 s later, after the tile rebuild. The hidden ladder's links survive. So the rebuild replaces the links of the
  tiles it processes and re-makes a ladder's links only where the ladder stood when the map loaded.
- Fix (run 17): `tools/upk/bake_actor.py` writes the ladder's new Location and Rotation into the lab's copy of the
  map, and patchtool (a `bake` object) moves its baked links with it. The block uses `XComLadder_4`, which was saved
  with a Rotation; `XComLadder_3`, saved without one, can't be turned this way, and goes under the map.
- Run 17: the baked ladder, standing in its new place from load, still lost its links at the rebuild. The north
  side's climb was re-made where the bar's ladder no longer stood, by `XComLadder_15`, a hidden ladder in the
  shipped `patch_bar` (our patch's base), which has one beside each of the bar's ladders (`_15` and `_11`).
- The native code (read after run 19, `research/native-code-notes.md`, "How ladder links are made"): the rebuild
  gives every ladder in the world a climb when its foot and top tiles have a floor, and checks nothing else about
  the ladder. So the run 17 guess that only the patch's ladders count was wrong; what failed at the new place was
  the top tile's floor.
- Tried (run 18): patchtool's `ladder` type places a hidden `XComLadder` in the patch at the new place, as
  `patch_bar` does. No climb either. So neither the patch level nor the tag decides it. The A* probes can't tell a
  ladder climb from an alien wall climb (JumpUp, WallClimb), so they only show whether the top can be reached.
- Run 19: after the rebuild the new ladder's top tile (34, 21, 6) has no floor, while the north side's top tile
  keeps its floor. The wall and parapet over both are the same; the patch's ladder reaches 20 units into its top
  tile with its collision on, while `XComLadder_15` has its collision taken off by the hider. Likely cause: a
  colliding ladder blocks its own top tile, and with no floor there the rebuild makes no climb.
- Run 20: collision wasn't it. The whole south edge row of the roof loses its floor, and the roof's floor after the
  rebuild comes from the copied ceiling beams (z 396.9), not the copied slab (z 402). Cause: copies didn't take
  `bPathColliding`, which `XComFracLevelActor` defaults to false and the editor set on the bar's slab; the rebuild
  only takes actors with it as floor.
- Fix (run 21): copies take `bPathColliding` and `bCanStepUpOn` from their sources. The whole roof then has floor
  at the slab's height, and the patch's hidden ladder (`ladder` object, `XComLadder_905`) gets its climb. The hider
  moves the hidden ladders under the map, so the old bar can't be climbed.
- What the block needs for a ladder, in the end: a pathing ladder (an `XComLadder`, hidden or not) whose foot and top
  tiles have floor after the rebuild. The visible ladder is only for looks; the bake isn't needed for the climb.
  A visible ladder that is a mesh copy rather than an `XComLadder` takes the foot tile, so there is no climb (F-39);
  a visible patch ladder object does both.
- Still to do: take `patch_bar`'s two hidden ladders out of (or move them in) our patch, so the old bar's sides can't
  be climbed; drop the links of other hidden pieces (doors, low walls). Copies can't take links along, since a link
  names the original actor.

### F-31: The new building's floors don't know the copies, so the roof doesn't cut away
**Fixed** (EXP-07 run 22, `look-151655.png`: the roof cuts away and the inside shows). The copies had no floor
component. Filling the caches (run 15) was needed but not enough. Walls aren't cut down yet (`bCutoutMask`). Found in run 13: `RebuildCachedActors` on the patch's building found none of
the copies, and the moved ladder stayed in the hidden bar's caches, so it cut out with the camera.
- Tried (run 15): the copier gives each copy its source's entry from the bar's baked floor caches (same floor, same
  cutdown floor) and takes moved pieces out of the bar's caches. The caches held them, and the roof still didn't cut
  away.
- Being inside comes from touching floor volumes (`XComPawnIndoorOutdoorInfo`). The baked floor tiles under the
  block also still name the bar's floor volumes.
- Run 16: pawns and the cursor register inside `XComBuildingVolume_9000`, on its floor volumes `_9001`, `_9003` and
  `_9004`. So the indoor state works. Runs 17 and 21: still no cutaway with a soldier inside.
- Cause (code read after run 21, `research/native-code-notes.md`, "How the building cutaway works"): `ShowFloor`
  hides and cuts each cached piece only through that piece's own attached `XComFloorComponent`. The wall and
  destructible copies had none: the UDK stubs named `FloorComponent0` without declaring it.
- Fix in test (run 22): the stubs declare it, and both copy classes now carry one. Cutting walls down and the
  camera cut-out also need `bCutoutMask` on the copy's mesh component (not yet set). Still to look at: the level's list of buildings (`XGLevel.InitFloorVolumes`
  collects `m_arrBuildings` at load) and the native visibility code.

### F-33: A soldier kicks a moved door twice
**Fix in test** (run 21). Run 19 looked fixed (one kick, as it should be); run 20 kicked twice again. Found in run 18 (`look-142759.png`): a soldier sent through the door did
his door kick animation twice.
- Cause (likely): two sets of kick links. Deploy moved the door's baked KickDoor links along (since run 15), and the
  rebuild makes kick links from the door's new interaction points too. In run 13, with the rebuild's links alone,
  the door worked normally.
- Fix (run 19): deploy no longer moves doors' baked links.
- Second cause (run 20): the bar's hidden double door (`XComInteractiveLevelActor_0`, `_1`) stands inside the new
  block's south wall, and the rebuild gives a door kick links wherever it stands, even with its interaction points
  removed. Fix in test (run 21): the hider moves hidden doors and ladders under the map.

### F-34: The cursor can't pick a tile inside the new building; it snaps to the roof
**Fixed** (EXP-07 run 23, `look-153008.png`: tiles inside the building can be seen and selected; the log showed our building
was in neither list). Found in run 22 (`look-151655.png`): the roof cuts away, but the cursor can't select a tile
inside it and snaps to the roof.
- How the mouse picks: `XComTacticalHUD.GetMousePickActor` traces with `TraceActors`, which hits hidden, cut-away
  meshes. It skips pieces with `bIgnoreFor3DCursorCollision`, and a walkable hit outside every building in the HUD's
  list wins at once. The HUD and the cursor fill their building lists once at start.
- Likely causes: level-piece copies didn't copy `bIgnoreFor3DCursorCollision` (the bar's roof-level pieces have it), and
  our building, streamed in with the patch, may be missing from the lists, so a hit on our roof counts as outside.
- Fix in test (run 23): copies take the flag; the copier adds our building to both lists.

### F-35: The new building's walls aren't trimmed down in the cutaway
**Fixed** (EXP-07 runs 24 and 25: the walls cut out normally, and windows and door frames trim too; `set`
is accepted, `get` reads back True). After F-31 the roof and upper floors hide, but the walls facing the camera stay full
height.
- Cause: trimming down and the camera cut-out need `bCutoutMask` on the piece's main mesh. The editor sets it on placed
  pieces; copies don't have it, and script can't set it (the UDK engine classes don't know it).
- Fix in test: the wall copies' main mesh is a class of their own, and the copier switches the property on for that
  class with the game's `set` console command, logging what `get` reads back. Window and door-frame copies aren't
  covered yet.

### F-36: A hider takes copied doors out of play
**Verified** (EXP-07 run 28, `look-162956.png`: the doors are in). Found in run 27: most doors were still missing (one was in, at the
top), and the entrance door was gone too.
- Cause: the copier made all six door copies (`XComMapEdDoor`, logged "copied door"), then the street hider hid five
  of them and moved them under the map. `IsHideable` skips our copy classes by name and missed the new one. A door copy
  is an `XComInteractiveLevelActor` to the class test that follows. The one left stood outside the hider's box.
- Fix: hiders skip `XComMapEdDoor`, and any actor whose class is in the `XComMapEd` package (`Class.Outer.Name`), so a
  later class can't fall into the same gap.

### F-37: Copied doors can't be opened
**Fixed** (EXP-07 run 29, to confirm). Found in run 28: the doors were in, but couldn't be opened. The run 28 A* probes go round through the bar's own doors, never through the wing's.
- Cause: `XComInteractiveLevelActor.PostBeginPlay` calls the native `CacheMustDestroy` (`0xA5E740`). It sets
  `bMustDestroy`, then clears it if any `InteractionPoints` entry has a unit animation (byte +2 of the 28-byte
  `SocketInteraction`). On a copy that runs during `Spawn`, before the copy has any interaction points, so every
  copy is must-destroy and can't be opened.
- Also read: `IsDoor()` is `IconSocket == 0` (vtable 0x434, `0xAAAFF0`), which the copy takes from its source; spawned
  doors start in the auto state `_Pristine`, the only state whose `CanInteract` allows anything.
- Fix: `XComMapEdDoor.CopyFrom` works `bMustDestroy` out again after copying the interaction points. The stub drops
  `const` from it.

### F-38: Copied doors and windows don't work: the copies are in no state
**Verified** (EXP-07 run 30 for doors, `look-170659.png`: the ladder and doors work; run 31 for windows, with F-40). Found in run 29: the wing's doors and windows still couldn't be gone through, with the bar's
own doors and windows working.
- Cause: the game's doors and destructibles start in their auto state `_Pristine`
  (`XComDestructibleActor`; `XComInteractiveLevelActor` overrides it). A door can be opened only there:
  `CanInteract` is false outside it. A window can be broken through only there: `BreakWindow` checks
  `IsInState('_Pristine')` and a fragile toughness. Our script classes are compiled against the UDK stubs, which
  declare no states. The copies never enter the state, and run 29 logged the door copies' state as their class name
  (`XComMapEdDoor`).
- Fix: `XComMapEdDoor.CopyFrom` and `XComMapEdDestructible.CopyFrom` call `GotoState('_Pristine')` when the copy is in no
  state (`GetStateName() == Class.Name`), before turning ticking back on (the destructible's `BeginState` turns it
  off). The spawner's cars use the same `CopyFrom`, so they now start in `_Pristine`, as the game's do. That may
  bear on F-14.

### F-47: A copied second floor gets no floor tiles
**Open for script copies, set aside** (EXP-08 runs 3 and 3b, 4 November 2026: the second floor still couldn't be
reached). **Not met by copies made in the map**, which the
editor's Build makes: EXP-27 run 1 (9 November) raised a copy of Bar's sidewalk strip `XComLevelActor_21` to the bar's
floor 2 (surface 208), where the map has no floor, in the car park; the cursor landed on it and a soldier teleported
there stood on it and had a move range and a path along it. Such copies keep the saved properties script copies lack
(as EXP-24's van copies' cargo floors showed inside their buildings). Run 3 put a wood floor (two copies of
`URB_Bar_384CFloor`, tops at z 211 and 212) inside the block's 400-high shell as a second storey.
- The second floor couldn't be reached: the cursor won't land on that floor, so no one can even be teleported to it.
- The log: every probe on the new storey (tiles (22, 22, 3), (21, 24, 3), (26, 19, 3)) is "on floor False", at load
  and 5 s later, although the tiles were seeded and rebuilt. So the inside ladder's top tile (21, 24, 3) and the one
  below it have no floor, and the game made no climb. The roof at z 402 still has its floor.
- Not missing collision: the wood floor's mesh has thin collision boxes over its whole footprint, as the roof slab
  has (`RB_BodySetup` `BoxElems`, 2 units thick).
- First guess, ruled out by run 3b: the headroom. The ceiling's I-beams (`XComLevelActor_4`, `BarCeilingIbeams`, z 362..397) collide as
  one convex hull covering the whole ceiling (about 980 × 1070, local z −38..−3), not as beams. Over a floor at 211
  that leaves 151 units, and the game marks no floor where a soldier can't stand. ComKit's storeys have about 190: its
  second-floor piece `Core_384FloorB` is at 208..210, the roof slab's underside at 398. (This hull is also why EXP-07
  run 20's roof had its floor at the beams' 396.9.)
- Run 3b left the I-beams out and put the floor's tops at 209.5 and 210.5, ComKit's height, with 188 units up to
  the roof slab. The second floor still couldn't be reached, and the log is the same: every probe at level 3 is
  "on floor False", the ladder's top tile (21, 24, 3) and the one below have no floor, and the roof keeps its floor at
  402. So the headroom isn't it.
- What differs from the roof, which does get its floor on seeded tiles: the second floor is a plain-mesh copy
  (`XComMapEdLevelPiece`, of an `XComLevelActor`), the roof a fractured copy (`XComMapEdWall`). No plain-mesh copy
  has yet been seen giving a floor on a tile that the bake left without one (EXP-07 run 20's beams were on the bar's
  baked roof tiles). The copier's log also calls the top tile and the one below "occupied".
- To try next:
  - a fractured floor piece under the wood, as the floor-maker: URB_Bar's roof slab (`XComFracLevelActor_3`) or its
    porch strip (`Core_384FloorB`, the kit's second-floor piece), copied down as an `XComMapEdWall` and scaled to the
    two rectangles (hidden under the wood, so the stretch doesn't show);
  - the tile flags on (22, 22, 3) before and after the rebuild, to see what the rebuild writes there;
  - the same floor on a tile the bake marked as floor (inside the bar's old footprint, if a level there had one).

### F-46: A gap in the ground meshes doesn't stop movement
**Open** (EXP-08 run 2, 4 November 2026). Run 2's 4 × 4 hole (tiles x 3..6, y 27..30, no ground meshes at all):
- The cursor couldn't be put directly on it, but with the cursor on the other side the path showed over it. The
  game draws the hole as an even blue, which is what lies under the map.
- The copier's probes, at load, read the baked data: the paths went round the hole, or along its edge row. 5 s after
  load, after the rebuilds, the hole's middle tile (5, 29, 0) is "on floor True, floor z 0", and both A* paths cross
  it straight.
- Cause, likely: the tile rebuild gives every bottom-level tile a floor at the level volume's bottom (z 0), whatever
  stands there. Every level-0 tile is in the work set (see the native notes, F-29). The 3D cursor needs real
  geometry, so it can't land in the hole.
- Not the scaled ground pieces' collision: had it kept the full plane's size, the cursor would have landed on it.
- Related (run 1's log): URB_Bar's `PathBlockingVolume_0` at (39, 17) still steered the A* path at load, but 5 s
  later the path went straight through (39, 17). A path-blocking volume's effect is baked, and the rebuild drops it.
- Next: mark the hole's tiles as blocked with what the tile data does keep after a rebuild. Candidates:
  - `XComWorldData.SetTileBlockedByUnitFlagAtLocation`, the dynamic store the game uses for units;
  - `SetIsWaterTile` (bit 27);
  - an invisible blocker, which would give cover at the hole's edge.

### F-45: A map under a new name gets no dropship intro
**Verified again** (7 November 2026, EXP-20 run 9: the landing intro worked). EXP-20 run 8 showed no landing. The editor's Build compiles
its patch `--stream-only`, without `map.shipAs`, so patchtool adds no `XComMapEdIntro`, and an M1 Build has no patch
at all. No Build variant had the intro. The patch's fix was verified in EXP-08 run 1c, 4 November 2026.
- Fix for the Build (`tools/bake/intro_copy.py`): the variant streams its own copy of the intro,
  `CIN_DropshipIntros_<variant>.upk`, in place of the original. In the copy, the base map's Switch String entry
  (`StringName`) names the variant. The exe finds the intro streams by the substring `CIN_DropshipIntros` (three places
  in the exe copy), so the copy's name keeps it at its start. In the log, `XComMapEdIntro_933`
renamed `URB_Bar`'s case (3) of `SeqCond_SwitchString_8` at load, on its first try (30.47 s). The intro started at
48.01 s. Found in run 1 (no
landing); run 1b fixed one cause, and still no Skyranger was seen.
- How the intro works (`XGBattle.PlayCinTacticalIntro`, the `LevelCinematicIntro` state):
  - the game seats the squad in the `CinematicDropship` and fires `SeqEvent_OnTacticalIntro` with
    `WorldInfo.GetMapName()`;
  - that event's Kismet is in the streamed `CIN_DropshipIntros`, not in URB_Bar (read with
    `tools/upk/kismet_links.py` from the reference UDK's `CIN_DropshipIntros.udk`);
  - four Switch String nodes pick the landing by the exact map name. For `URB_Bar`, `SeqAct_SetLocation_84` puts the
    dropship (`SkeletalMeshActor_6`) at (560, −2683, 0) and fires `CIN_PlayDS_03`;
  - a name none of them knows falls through every `Default` case to `CIN_DS_Stop`, and there is no landing.
    URB_BarRemix (F-42) had none either; nobody noticed then.
  - URB_Bar's own Kismet only hides the grounded Skyranger for the intro (`CIN_HideForIntro`) and shows it after
    (`CIN_IntroFinished`).
- **Cause 1 (run 1): the landing prefab.** LWR's landing-zone mutator (`XComLZMutator.RespawnLZObjects`) spawns the
  landing zone's pieces with the map's own pieces as templates. Run 1's hider had switched off two of those:
  - `XComBuildingVolume_6`, the dropship's soldier-spawn volume, had lost its collision;
  - `XComLevelActor_6`, the `Drop_Zone` marker, was hidden.

  In run 1 the intro camera never moved. In run 1b, with them kept, it moved as in URB_Bar's runs: from
  (2365, 502, 842), the `SMEDIS` locations in the log.
- **Cause 2: the map name.**
- Fix:
  - `gen_exp08.py` keeps every actor whose archetype belongs to a landing prefab (`DGN_DropShipSoldierSpawn.*`,
    `VEH_Lv1Skyranger_MOD.Prefabs.*`): 14 in URB_Bar. The editor must treat them as gameplay pieces, not scenery.
  - The editor does (9 November 2026): the compiler refuses moving or deleting one (`landing-zone`; copies build),
    and the inspector marks them **Landing zone**. Since 13 November 2026 a move or delete builds, with the warning
    (warn, don't block; map buildings plan, step E2b). One to six of each cached map's
    exported pieces (two in URB_Bar; the volumes are not exported pieces). Offline tests only; no in-game run needed,
    since nothing about the landing changes.
  - With `map.shipAs`, patchtool adds an `XComMapEdIntro`. At load it renames the base map's case
    (`IntroMapName`, here `URB_Bar`) in the running game's switches to the map's own name, so the base map's landing
    plays. It needs a stub of the game's `SeqCond_SwitchString` (in `unrealscript/XComGame-stubs.diff`).
  - It retries for up to 30 s, in case `CIN_DropshipIntros`' sequence joins after the patch loads. The log says when
    it renamed a case, or warns that it found none.

### F-44: Hidden physics bodies are still drawn (withdrawn)
**Withdrawn** (4 November 2026). Run 1 showed green corpses on the blank ground. They came with the AI pods that
spawn there (abduction pods come with corpses). URB_Bar's own 13 corpses (`KAsset`, `CivFlatB`)
were most likely hidden all along. Run 1b's change to the hider (stop the physics, detach the meshes) was taken out
again in run 1c.

### F-43: Pieces at the play area's edge stay when a box hides the play area
**Fixed** (EXP-08 run 1, deployed 4 November 2026, 19:11; to confirm in game).
- Cause: a hider takes an actor when the centre of its bounds is in its box. A box over the whole play area (52 × 39
  tiles) keeps everything whose centre lies outside, however far it reaches in. In URB_Bar, 40 such actors reach
  more than 8 units into the play area: the asphalt row north of it and column east of it (up to 384 units in), the
  sidewalk ring along the east and south edges, the bushes on the east sidewalk and a street sign. New ground laid
  there would overlap them.
- A piece's pivot is not its centre: `XComDestructibleActor_162`, a fence, has its pivot outside the play area and its
  centre inside, so the hider takes it anyway.
- Fix: `tools/patch/gen_exp08.py` lists the actors whose bounds centre is outside the box but which reach more than 8
  units in, and hides them by name (`alsoHide`). It keeps the grounded Skyranger, the squad's ship, 111 units in at
  the north edge. The new ground covers every original asphalt plane that reached in: 6 × 5 planes, not 6 × 4.

### F-42: A seeded base map can't be shared with the original map's record
**Verified** (4 November 2026, 18:07: `URB_BarRemix` loads with the wing, everything looking right, and LWR's landing
zones work under the new name).
- Cause: patchtool seeds bit `0x1` on empty tiles of the base map so that the runtime rebuild re-checks them (F-29).
  A seeded tile that nothing rebuilds keeps the bit, and the game takes it as blocking. Our patches rebuild every
  seeded box at load (`XComMapEdTileSeeds`); the original record (`patch_bar`) doesn't. So the shipped bar would have
  phantom blockers on the seeded tiles if both records used one seeded URB_Bar.upk.
- Fix: a remix ships its seeded base map under a name of its own (`URB_BarRemix.upk`), with its own map record. The
  original file stays untouched. Map-name keyed config, such as LWR's landing zones (`DefaultLZMutator.ini`) and LW's
  map rules (`DefaultMiniMods.ini`), needs copies of the original's lines under the new name.

### F-41: A car placed off the tile grid blocks the tiles at its ends
**Fixed** (EXP-07 run 32, to confirm). Found in run 31: the roof car had no path right up against it at its
front and back, and the north SUV couldn't be reached properly from the front. The map's own compact gives cover at its
tail.
- Cause: URB_Bar's cars stand so that their bodies fill whole tiles: `XComDestructibleActor_20`'s bounds reach only 7-9
  units past its 3 x 2 tiles. Our cars stood where the screenshot put them, so their noses and tails reached 36-52
  units into the next tiles. The game took those tiles as blocked, and the nearest free tile was a tile away, out of
  cover.
- Fix: place cars on the grid, as the map does:
  - a compact's body is 294 x 160 units, its pivot 44 units behind the body's centre, so 3 x 2 tiles;
  - an SUV's is 384 x 182, so 4 x 2 tiles.

  Tile edges are at x = -2784 + 96·i and y = -1920 + 96·j. The body's centre goes on a tile edge across its even
  width and in the middle of its tiles along its odd length.
- Run 33: the spawner snaps a car to the grid itself from its bounds (`bSnapToTiles`), so a spec needn't work this
  out; the three cars go back to where the screenshot circled them, snapped.

### F-40: Copied windows can't be run through: not interactive
**Verified** (EXP-07 run 31: windows can be smashed and run through). Found in run 30: windows still couldn't be pathed through, with the door
copies working after F-38.
- Cause: URB_Bar's windows are `XComDestructibleActor`s from `ComKitWindows.Archetypes.ARC_ComKitWindow_*`
  archetypes, which set `bInteractive` (and a glass toughness). A copy is spawned from the class defaults and copies
  its source's properties; `bInteractive` is `const` in the game's class, so `CopyFrom` never copied it, and the copy
  was a non-interactive pane. The bar's own windows and the wing's sources set the same actor properties, and their
  mesh components set nothing else.
- Fix: the stub drops `const` from `bInteractive` and `bIgnoreForPathing`, and `XComMapEdDestructible.CopyFrom` copies
  both. It also logs each glass copy with its state.

### F-39: A ladder whose look is a mesh copy can't be climbed: its foot tile isn't walkable
**Verified** (EXP-07 run 30, `look-170659.png`: the ladder and doors work; the A* probe climbs at the
ladder's own tile). Found in run 29: the ladder was still unusable, and a screenshot of the
foot showed the V of a tile that can't be walked.
- Cause: the wing's visible ladder was a copy of the bar's ladder as a plain mesh (`XComMapEdLevelPiece`, an
  `XComLevelActor`, collision off), with a hidden patch ladder beside it for the climb, as step 3b had. But step
  3b's visible ladder was the bar's real `XComLadder`, moved there. The level piece made the foot tile (31, 7)
  unwalkable. The game makes a ladder's climb only when its foot tile is floor (native `0x777580`). The run 29
  A* probe climbs one tile west, at (30, 7), and walks round the foot.
- Fix: one visible patch ladder object (a real `XComLadder` with URB_Bar's mesh), placed as URB_Bar's ladders stand.
  patchtool puts the patch's visible ladders in each hider's `KeepNames` and only the hidden ones in
  `HideInPlace`. The copier's `LadderFootRebuild` rebuilds each nearby ladder's foot tile last and logs what the
  climb needs there. `bCopyLadders` is still there, but not to be used for a climbable ladder.

### F-32: A small copied wall piece is lit differently from the long wall beside it
**Open** (EXP-07 run 15): the corner wall bit's lighting didn't match the rest of the wall. Each copy has its own dynamic light environment, sampled around its own bounds, so a short corner return and
the 12-tile end wall next to it can get different light.

### F-48: Editor placement rules need qualification per piece recipe

**Open** for edited gameplay behavior. [EXP-09](experiments/EXP-09-editor-placement-audit.md) is a source/code audit,
not a new game verification. Bar has 822/966 visible actor pivots away from tile corners and 169 non-cardinal yaws;
Temple has 1,121/1,667 and 93 respectively. Both contain nonzero pitch/roll. Thus a universal pivot/cardinal-rotation
requirement is not supported by the authored map data. F-41 instead demonstrates the importance of a car's body
footprint, and F-39 of ladder endpoint floors. Current copier, seeding, link-moving and bake restrictions must be
extended and tested as tool limitations, with in-game feasibility deciding the final support matrix. The
first-editor plan defines the proposed runtime tests and snapping rules.

[EXP-11](experiments/EXP-11-static-placement.md) run 1 is the first such runtime test for static pieces:
- Ten street-light copies turned 15, 45 and 90 degrees in yaw, pitch and roll, and fog pods 24 and 48 units off the
  tile centres, stand exactly as the project has them (0.0000 units and 0 rotation units off, at load and 5 s later).
- The pods on the floor give cover.
- Run 2: the moved fog pod's old tile and the deleted lamp post's tile are open, and the railing's gap is there with
  its east neighbour standing.

### F-49: A piece lifted a level above the floor gives no cover

**Observed** (EXP-11 run 1); no fix needed, the editor warns.
- Symptom: of three fog pod copies, the one placed 64 units up (one tile level) gave no cover on the floor below or
  beside it. The two on the floor did.
- Cause (likely, not traced): the rebuilt tiles give cover where the piece's collision meets the tile level that
  units stand on. A piece a whole level up is clear of the floor level's tiles.
- In the editor: the viewer's tile grid turns a piece's tiles blue, with lines down to the floor, when its lowest
  point is more than 8 units above the saved floor under it. The readout says it "may give no cover". Added after
  the run.
- Not tested: smaller lifts (between 8 and 64 units), and whether a unit can stand on or under a lifted piece.

### F-50: Effects placed around a piece stay behind when it is moved or deleted

**Open for the light and the decals; the smoke fixed offline** (17 November 2026, export 30: an effect placed by a
prefab instance at whose own place one piece stands is carried by that piece, `scene_metadata.effect_metadata`,
`carriedHow: prefab`. URB_Bar's pod moved a tile east and two north and turned a quarter, built and read back: its
five smoke emitters stand around it as before. Not played.) Found in EXP-11 run 2.
- Symptom: the fog pod moved one tile east, but its green smoke kept rising from the old tile; the old tile could be
  pathed through.
- Cause: the map placed the smoke as separate actors around the pod, not as part of it:
  - five emitters (`Emitter_39`, `_43`, `_48`, `_49`, `_50`, archetypes `FX_AlienEnvironment_B.PRE_Pod_Smoke`
    `Arc0` to `Arc4`), with `PrefabInstance_12` at the pod's place;
  - the point light `PointLight_8`;
  - three decals (`DecalActor_6`, `_8`, `_10`).
  The viewer's export holds only mesh actors and lights, so neither the viewer's linked pieces nor the compiler know
  these belong with the pod. The project moved only the pod's mesh actor.
- Fix (to do):
  - Export emitters and decals: position, archetype or template, and prefab instance.
  - Link them to the piece they stand around, by prefab instance or by distance (the pod's smoke prefab instance
    sits on the pod's pivot), and show them in the viewer.
  - Compile them with the piece:
    - A delete hides them. The hider can already: `HideActor` deactivates an emitter and hides a decal.
    - A move hides them at the old place and makes new ones at the new place. A spawned emitter with the same
      template is enough; a decal needs a spawned `DecalActor`.
    - Baked lights can't move; a moved piece's light stays or goes, with a warning.
- Until then: delete or move such pieces knowing their effects stay.

### F-51: Temple Ship's doorway walls aren't drawn in the lab

**Set aside** (6 November, after [EXP-14](experiments/EXP-14-temple-variant.md) runs 1 to 3c: it may be normal
under LWR). Not the
edit: the walls are missing from the unedited `TempleShip` too (run 1b). Not the test slot either: run 2, the real
Temple mission loaded from a tactical save, shows the same. (After run 1b it was set aside as down to how the lab
loads the map; run 2 reopened it.)
- Symptom: the big walls with the doors are invisible, though nothing changed them. At tile (33, 18, 7), cover shields stand where the wall should be, so the walls still collide.
- The pieces: the three `DoorwayBMain` destructibles on the line y −7584: `XComDestructibleActor_146` (x 1200, with
  the door `XComInteractiveLevelActor_1`), `_135` (x −1104) and `_188` (x 48, on the walk at z 192). All are in
  building 10698, floor 1, and none is hidden in the map.
- Ruled out:
  - The patch. The hider hid only `_206` and `_208` ("hid 2 of 2 exact targets"), the copies stand 6 or more tiles
    away, and the copier's cutout switch acts only on our own mesh classes.
  - Temple's Kismet. Its hide steps toggle the gate doors (`XComLevelActor_7` to `_10`), the Skyranger prefabs and,
    at the outro, the psi device `XComLevelActor_249`.
- Run 1b loaded the unedited `TempleShip` through the same test slot, with no patch. The walls were missing there
  too.
- Run 2: a tactical save inside the real Temple mission (LWR v2.01.14), with the seeded map and the patch. The
  door walls were invisible as before.
- Also ruled out: LWR's `patch_hide_randomized_objects`, streamed in every run. Its Kismet hides only bombs, energy
  nodes and Meld containers, by archetype, class and layer.
- Run 3: an HQ save, the unedited map, a normal start. Right after the intro the door walls showed, then they
  disappeared, with a staggered camera on every mouse move until a save and reload; the walls stayed
  hidden. So the map draws them, and something hides them at run time once the battle starts.
- Likeliest (not verified): the game's building and prop hiding (`XGLevel.UpdatePropHidingAndBuildingHiding`, native,
  every tick), which hides a building's floors by the cursor's floor. The doorways are floor 1 of building 10698.
- Also ruled out as lab differences: the lab's console `Engine.upk` (LWR's own variant; it differs only in
  `Console.ConsoleCommand`) and the lab's own generated settings (graphics options only).
- Next: in run 3's Ironman save, the console's `ToggleBuildingAndPropHiding` and `ShowCursorFloor`.

### F-52: Copies look bluer than the map's baked pieces

**Fixed** ([EXP-14](experiments/EXP-14-temple-variant.md) run 7, 6 November): copies that take their light once
while the sky light is off, then keep it, match the map's own barriers, and the soldiers keep
the sky light. Since run 8 this is the default for every copy of a baked piece and every spawned piece
(`XComMapEdSkyFree`), on maps whose sky light lights units only but reaches light environments. Run 8 (a
project) is to confirm it in the game.

**Run 10: damage undoes it.** A grenade on a console copy turned it lavender again, because the game resets a
damaged piece's light environment (state change, mesh swap) and it takes its light with the sky light on. Since run
11, `XComMapEdSkyFree` watches the pieces' state, mesh, materials and fragments, and relights a changed one with the
sky light off for 0.3 s. To confirm in the game.

**Run 11: the relight didn't hold.** It ran at the hit (the pair went `_Pristine` to `_Damaged`) and the pair still
came out lavender. `_Damaged` turns the piece's tick on, and nothing else on this console. Either a ticking piece's
light environment keeps taking the sky light, or something resets it later. Not told apart.

**Since run 12, the sky light moves instead.** Such a sky light is switched off for good once a piece registers,
and an `XComMapEdUnitSky` with its brightness and colour lights the units on Gameplay_1 only (the units' channel,
as most maps' sky lights). Damage then has nothing to bring back. Also lost: the lower hemisphere (0.01 on Temple)
and the fill on whatever else the map lights live (doors, debris). **Passed in run 12:** a grenade on a console
left its tone as it was, and the soldiers looked normal.

First observed in runs 1 and 4.
- Symptom: the laser barrier copy looks a bit bluer than the rest of the map. In run 4, the barrier
  and core copies have an odd blue hue next to the map's own barriers and cores.
- Cause (likely): a copy is spawned at run time, so it has no lightmap. It is lit by its own dynamic light
  environment on the dynamic channel (the log shows it enabled and dynamic). The map's pieces carry the lighting
  baked in the editor, bounced light included. Compare F-32, where two copies are lit unlike each other.
- Options:
  - The toolchain cannot yet attach newly baked lightmaps. Selected-receiver baking with surrounding scene
    data is a research option; a whole-map rebake is not always required (F-55).
  - A per-map setting for the copies' light environments (`AmbientGlow`, `AmbientShadowColor` and the like), tuned by
    eye, could bring the tone closer. Untested.
- Read from Temple's lights (run 4):
  - the direct lights that reach the copies include cyan doorway spotlights (139, 216, 229; brightness 0.5). Each
    barrier copy and core copy7 stand inside one's cone, at about 700 units;
  - the sky light was initially read as off; only BSP/Static/Dynamic are explicitly off (CompositeDynamic is
    inherited on; see run 5 and F-55 below);
  - the dominant light is warm;
  - the 1,190 lights Lightmass made from glowing surfaces reach none of the copies;
  - the light environment defaults have no tint.
  So the tint is likely those spotlights, without the warm bounce that the baked pieces carry.
- Our copies draw their light environment the engine's default way: one synthesized directional light, and a
  two-colour sky light for the rest. The game's doors (`XComInteractiveLevelActor`), which are lit the same live way
  among baked walls, use `bSynthesizeSHLight` and no synthesized directional light. Untested for our copies.
- Run 5 (deployed 6 November, 16:26): `CopyLights` on the copier sets each destructible copy's light environment.
  The settings are the draw mode, on/off environment shadowing and a glow, and tuned copies follow values the
  console's `set` changes. Six laser barrier copies compare them, beside the project's copies and the map's own
  barrier.
- Run 5 so far: both north copies are violet beside the map's own dark barrier, where no cyan light reaches. The likelier
  source is Temple's lavender sky light (110, 99, 156): its BSP, Static and Dynamic channels are off but
  `CompositeDynamic` stays on (the default), the setting that lights only light-environment objects (units, our copies).
  To be checked by turning it off from the console. A 0.1 grey `TuneGlow` applied live (logged) but showed no change.
- Run 5 result: `set SkyLightComponent Brightness 0` brought the copy to the original's brightness (value 0.21 to
  0.15; the original 0.15), though it stays bluer (hue 270 against 290). The soldiers were too dark without it.
  `TuneGlow (R=1,G=0,B=0,A=1)` turned nothing red: `AmbientGlow` has no visible effect. Copies whose settings were
  changed in play stopped following the sky light; the reattach is gone.
- Run 6 (deployed 16:43): copies leave out `CompositeDynamic`-only lights through their light environment's own
  channels, A (BSP, Static, Dynamic) and B (BSP, Static), side by side by the map's own barrier.
- Run 6 result: A is lavender as before, and B is black. A light environment takes lights only through the Dynamic
  channel, and the CompositeDynamic-only sky light comes with them, so channels can't leave it out.
- Run 7 (deployed 16:50): `bNoSkyLight` copies take their light once while the copier has the sky lights off for
  2 s at load (and after a save is loaded), then keep it (`bDynamic` off). The soldiers keep the sky light.
- Run 7 result: passes. Hue 283 and 286 against the original's 286 (was 266). A survey of sky lights in nine more maps:
  all light only units, and most use `Gameplay_1`, which our copies don't take. Temple's keeps the default
  `CompositeDynamic`, which every light environment takes (EXP-14).

### F-53: The psi device copies give no cover at their ends

**Open** ([EXP-14](experiments/EXP-14-temple-variant.md) run 1); likely the piece's shape, not checked in game.
- Symptom: at copy3's two end tiles, (22, 23) and (22, 26), no cover (none behind, none from the front
  either). The copies stand as posed, collide and block, and the tile rebuild ran over them.
- The original `XComLevelActor_249` (scale 2.5, yaw 180, roll 2560, which is 14°) stands 16 units into its floor.
  In its baked tiles, the tiles beside its long sides have cover (`0x0808`, `0x4004`), and so does the tile off one
  end (`0x1101`). The copies have roll 779 (4.3°), as the project has them, and stand 4 units into the floor.
- Mesh slices at 64 and 96 units above the floor, the heights the cover test uses: the device fills its tile's width
  (6 to 10 units from the side edges), but stands 35 to 75 units back from its end edges. Copy3's end that matches
  the original's covering end is 8 to 25 units further back than the original's, because it leans less.
- Not yet checked: whether the copies' long sides give cover, and the game's own cover flags around a copy. A later
  run can log them with `XComWorldData.GetCoverPoint`.

### F-54: Copies made after loading a save from before the patch don't block or give cover

**Cause found in the log** ([EXP-14](experiments/EXP-14-temple-variant.md) run 2); **a fresh start verified** (run 4,
6 November, 16:06). With the same project as a new campaign's first mission, the cores and the laser barriers block
and give cover all around. The log shows each core's own tile fully occupied from the walk up.
- Symptom: two power core copies on Temple's walk could be walked through and gave no cover. This was after
  loading a tactical save from inside the Temple mission, made in a game without the patch.
- The map's own power cores block and give cover. Their tiles are occupied (`0x8000`), and the tiles beside them
  have high cover (`0x4004`, `0x0101`). Both meshes, the core's and the laser barrier's (whose copies gave cover in
  run 1), have simple collision.
- The copies were placed exactly. Their flags say they collide, block and block vision, and the copier's, hider's
  and seeds' rebuilds finished.
- Cause: a tactical save holds its own copy of the map's tile data, and loading it puts that copy back. The tile
  data came from the game the save was made in, which had no copies and none of our seeds. The run 2 log shows it:
  - 11.36 s: the copier, hider and seeds queue their rebuilds (586 tiles);
  - 11.42 s: `Object XComWorldDataContainer Transient.XComOnlineEventMgr_0:Checkpoint_TacticalGame_0.XComWorldDataContainer_0`,
    the save's tile store, being read;
  - 11.57 to 11.67 s: `LOADING CHECKPOINT`;
  - 12.17 s: our rebuilds report finished;
  - 12.24 s: LWR's `XComBombMutator: DoWorldDataRebuild` rebuilds its own tiles.

  The checkpoint does not record the actors themselves: `Checkpoint_TacticalGame` lists `XComDestructibleActor` in
  `ActorClassesNotToDestroy`, so the copies stay, as the log's flags show. But their tiles are those of the save:
  open, with no cover.
- Not tested: a copy made at a fresh mission start (run 1's laser barriers gave cover), or a second rebuild a few
  seconds after a load (the copier's `LateRebuild`). A save made with the patch running kept the hidden bar out of
  play after a reload (EXP-07 run 3, F-22).
- Why saves made during a patched mission are fine: their tile store already has the pieces, as rebuilt
  (EXP-07 run 3 kept the hidden bar out of play after a reload).
- A save from before the patch can't be fully mended. A second rebuild after the load (the copier's `LateRebuild`)
  would redo the floor-level tiles, which have floor bits, but not the empty tiles above, whose seeds the save's
  tile store doesn't have (F-29).
- Practice: check variants from a fresh mission start (a Geoscape save), not from a tactical save made without the
  patch.

### F-55: Edited-map lighting needs native bake data or a qualified shared dynamic path

**Open** for a fix; read-only data verified on 6 November in
[EXP-15](experiments/EXP-15-lighting-data-audit.md). See the separate
[lighting research](map-lighting-research.md) for routes A/B and proposed experiments.

- Of 968 Bar and 1,707 Temple placed static/fractured component records, 930 and 1,651 have LOD-0 texture
  lightmaps. The checked native records use a normalized-color texture, a directional texture, atlas scale/bias
  and light GUIDs, plus separate shadow-map references. A generic RGB bake or a lighting-channel toggle is not
  a complete replacement.
- Both maps also contain volume-lighting samples: 1,743 and 8,941. All four current Temple copy pivots lie within
  stored sample spheres. This is a structural/geometric observation, not proof of runtime interpolation or of the
  copies receiving the samples. The suffix decoder's limits are recorded in EXP-15.
- Correction to F-52's earlier exclusion: Temple's sky light explicitly disables BSP/Static/Dynamic, but not
  CompositeDynamic; the latter is enabled in the game's base light default. Its influence must be isolated.
  The concurrently recorded EXP-14 run 5 reaches the same hypothesis; no fix is claimed by this audit.
- A selected-receiver bake can include surrounding geometry while updating only selected outputs; a full-map
  rebake is not theoretically necessary for every addition. Changed shadows/bounce on existing receivers must
  still be handled, and whole-room/map rebakes may be appropriate for major edits.
- Recommended gates: matched-pose/source-isolation tests; native lightmap attachment/encoding proof; in-place
  conversion of original components; then room-scale fidelity, performance, destruction and save/reload checks.
  Keep identities/gameplay intact and keep new texture data out of the shared original Lighting.tfc.

**Baker follow-up (6 November, EXP-16):** the Temple workaround now passes its recorded F-52 run-12 checks,
so baking is optional longer-term work. The separate
standalone baker design describes the scene adapter, CPU transport worker,
EW codec/native writer, staged proofs and packaged-user workflow.

- [EXP-16](experiments/EXP-16-baker-input-audit.md) measured 367,877 / 1,038,248 LOD-0 instance triangles and
  6,773,096 / 7,263,372 mapped rectangle texels for Bar / Temple; these are input-workload proxies, not bake times.
- All 116 / 119 unique lightmap-contribution GUIDs matched LightmapGuid, while the 2 / 1 shadow GUIDs matched
  LightGuid. Preserve the two associations separately.
- 131 / 213 2D LOD records have non-unit directional scale; maxima 5.83 / 16. The exact coefficient decoder,
  color space and native attachment remain unproven. Stage those compatibility tests before a large solver.
- Proposed first scope: stationary opaque static scenery with existing valid UVs, relighting an existing receiver
  before introducing newly serialized baked pieces. No baker/runtime/package injection was implemented here.

**Design review (6 November evening, EXP-16 run 2):** the codec tests now run on fixed-size edits of a derived map
and a variant texture cache, not behind the growing writer; UDK 2011-09 Lightmass is the encoder reference; a new
stage rebakes the receivers around runtime copies, the route to fixing F-24 without new exports.

- In both maps every `NormalizedAverageColor` slot scale is 1 and most texels have a largest channel of 1;
  `DirectionalMaxComponent` scales differ per channel (up to 16) and its channels correlate only 0.69–0.82. Reading:
  normalised colour times three directional intensities. A hypothesis, not a decoder.
- [`package_edit.py`](../tools/upk/package_edit.py) makes fixed-size edits in any compressed chunk and moves later
  chunks; whether the game accepts moved chunks is the next check (C0).
- [EXP-17](experiments/EXP-17-lighting-edits-in-game.md) in the game:
  - Run 1 passes C0 and C1: the rewritten map loads and the texture is read from `Lighting_7000.tfc` by its renamed
    cache FName. `NormalizedAverageColor` is the light's colour: the painted floor lit red with its pattern intact.
  - Run 2: the directional slot scale is linear, but the `DirectionalMaxComponent` value enters raised to a power of
    about 2–2.5, not linearly.
  - Run 3: the power is about 2.2 (sRGB-like; the 8/31 stripe matched, squaring would have matched 7/31). On the
    flat asphalt the three channels act as directional weights, not colours: red-only and green-only light it
    equally and nothing is tinted; blue read lower, but only beside the police car's baked shadow.
  - Run 4: on an open floor and on the asphalt (blue moved away from the car) the three channels weigh the same,
    and they add: grey 19/31 in all three matches one channel at full value; 24/31 and 15/31 scale as value^2.2
    summed over the channels. Run 3's low blue was the car's baked shadow.
- [EXP-18](experiments/EXP-18-udk-lightmass-calibration.md), UDK Lightmass calibration (unattended bakes on the
  hidden desktop): UDK writes EW's format; the three channels point along UE3's lightmap basis (azimuths 90°, 210°,
  330° in the tangent frame, 35° up); for one light each stores value^2.2 × scale ≈ (2.00 sin e + 0.24 cos² e) ×
  max(0, l·b). Brightness scales linearly; the colour texture holds the light's linear colour normalised to its
  largest channel, and the directional values carry that channel. Several lights add per colour: the colour texture
  is the summed coefficients' colour normalised, each directional value the largest colour channel of its
  coefficient. Point and spot lights (BakeCalib6 and 7, texel by texel) follow the same codec with the radial
  falloff (1 − (d/R)²)^F and the cone factor clamp((cos θ − cos outer)/(cos inner − cos outer), 0, 1)², and an
  elevation term that grows with the light's Lightmass source radius ρ: S(e, α) = 2 sin e (1 − 0.55 α²) +
  (0.114 + 1.84 α) cos² e, α = asin(ρ/d), 3–5% rms per texel for lights like the bar's. UDK's default ρ is 100;
  every point and spot light in `URB_Bar` sets 32.
- Our own bake in the game ([EXP-17](experiments/EXP-17-lighting-edits-in-game.md) runs 5 and 6):
  - Run 5 relit the bar's pool-table floor from its 52 lamps with our encoder, without shadows. It renders normally
    and matches the original where nothing blocks the light.
  - With soft shadows (Embree), the emissive surfaces' generated area lights and one bounce, 64% of the floor's lit
    texels are within 10% of the original (correlation 0.98). Dim floor beside objects comes out at about 0.8.
  - Run 6 shows that in the game as a checkerboard against the original. It passed: no checkerboard shows except
    faintly in the darkest floor, where the relit floor was at 0.4 of the original.
  - That came from spot lights' bounce. UDK bounce calibrations (EXP-18, BakeCalib8–11) match our bounce for
    directional and point lights, but Lightmass bounces spot light 3.5–8 times more and wider than their cones.
    Doubling spot cones for bounce sources brings the floor to 69% within 10%.
- The whole bar room relit (EXP-17 run 7, 178 components, offline so far): 23% of lit texels within 10% at first.
  - About a fifth of the room's texels lie inside geometry: floor under wall feet, fracture pieces' interior faces,
    wall pieces sunk into each other. Our trace made them black; Lightmass left them lit. They are left out of the
    relight now (`bounce.buried_texels`): 25%.
  - The environment light was about 4 times too bright on the roof and sidewalks. UDK BakeCalib12 (EXP-18): the
    colour decodes as sRGB, and Lightmass's environment is 0.266 of the radiance we assumed, on every receiver.
  - The one component with `StaticLightingHiddenByDefault`, a corner column inside the wall pieces, was baked lit
    as if they weren't there. It keeps its bake.
  - Walls, ceilings and ducts get most of their light indirectly, and ours is about 0.55–0.65 of the original there.
    EW's Lightmass settings are UDK's, apart from the emissive threshold for mesh area lights (0.5, UDK 0.01), so
    UDK bakes can calibrate this.
  - Per 192-unit cube the room would show a checkerboard (27% of texels in cubes within 10%), so run 7 was not
    deployed. Fitted scales on the bounce, or smoothing its sources, don't close the gap.
- So edits are relit as a change on the original bake (EXP-17 run 8): unchanged light stays EW's own, and our
  model's error only scales the change. Run 8 passed in the game: one ceiling spot switched off over the whole room
  takes away its pool of light (38% darker on screen there) and leaves the rest unchanged, without artifacts. The
  pool table's shadow, also taken away, lies almost entirely under the table, so it barely shows.
- A deletion made in the editor plays on the relit map (EXP-17 run 9, passed in the game: the table, the glass on
  it and the table's cover are gone, and the rug under it is evenly lit, brighter toward the windows as predicted,
  with no shadow of the table left): the compiler's exact hider in a
  plain streamed patch (`compiler.py --stream-only`), the variant relit without the pieces, and both in the test slot
  (`deploy_fixture.py --stream`). The pool table's shadow sits on a red rug under it, a dark rectangle with leg spots
  in the original bake; relit, the rug's middle goes from 0.028 to 0.076 (median) and the spots go.
  - A texel counts as buried only if it is buried both before and after an edit, so the floor inside a removed piece
    that stood on it is relit. Its light before must be computed, not set to zero: borderline texels elsewhere
    (54 on a wall 180 units away) flip with the edit, and zero there added a false change of 0.16.
  - A copy a patch places casts no shadow on the baked map: it is lit live, and its light environment has
    `bCastShadows` false (from `XComDestructibleActor`). The relight now adds copies as casters at their poses
    (`relight.py --edit-spec`, EXP-17 run 10, passed in the game: the moved table has a soft shadow around its base,
    the floor between it and the counter 25% darker on screen, and low cover from the seeds): the pool table moved
    into a lamp's pool leaves the floor
    under it near black (6.76 → 0.033), as the original bake had under it at its old place (0.028). A copy put back
    at its source's own pose changes at most 5 texels.
  - A relit variant takes the patch's tile seeds (`map.seedExternally`, `deploy_fixture.py --seed-plan`). Seeding it
    changes only its world data chunk, exactly as seeding the original map does.
  - A piece added from nothing works the same way, and the whole chain now runs from the editor (EXP-17 run 11,
    passed in the game): Build makes the variant package (`tools/editor/build.py`, 2 minutes 35 seconds for a copied
    claw machine) and `tools/lab/lab_install.py` installs it. The copy stands under a lamp at the counter's corner
    with a soft darkening of the floor around its base; the original stays at the wall. Most of an edit's receivers
    barely change: beyond 384 units no texel changed by more than 0.045, so relight now leaves those out with a quick
    reach test.
  - Lights missing from a receiver's light list did not explain anything here: those missing from the rug's list
    are spots that never reach it. Our model matches the rug's original light where the edit leaves it alone
    (original 1.05 times ours), so the light the deletion adds needs no calibration here.

### F-56: A copy where little direct light reaches comes out black

**Fixed** ([EXP-20](experiments/EXP-20-growing-writer.md) run 7, 7 November: the pairs are made in the map and baked
for their place, and they were seen lit). Was open again after
[EXP-14](experiments/EXP-14-temple-variant.md) run 15. It was set aside after runs 11 and
12 (6 November): it comes from this place in this map, and it was left rather than worked around.
In run 15, from the editor's relit build, one of the low-cover pairs is near black (shot 12:21:45). Now that we bake
our own lighting, the question is whether that can fix it.
- Our bake doesn't touch the copies yet. They are spawned by the patch at load and lit live by their light
  environments, so they get only the direct light that reaches them, never the bounce.
- **Two ways with our own bake:**
  - **A fill measured by the baker** (quick). The baker gathers the bounced light arriving at each copy, which the
    map's own pieces there get from their bake and a live-lit copy misses. The build passes it to the patch, and the
    copy's light environment takes it as a fill when the copy is made (`AmbientGlow`, or a hemisphere sky light on a
    channel only that copy takes). Not yet known: whether `AmbientGlow` works when set at load. Run 5's test set it
    during play, on a copy whose light had stopped updating.
  - **Copies baked themselves** (step L4 of the baker plan). The copy goes into the variant map as a real piece with
    lightmaps of its own, made by the growing package writer (also UDK-removal U2). That is the full fix, for this
    case and for a copy looking slightly different from its original anywhere.
- Symptom (run 11): of the project's south pair of alien consoles, laid on their sides and stacked back to back
  2.6 units apart, one is completely black and the other darker than the map's pieces. The north pair, stacked the
  same way, is lit.
- Not the cause: the stacking. Run 12 traced the lights from the bounds' closest point
  (`bTraceFromClosestBoundsPoint`) in case a light trace started inside the other console, and the console stayed
  black. That setting is taken back out (it lets a light behind a wall reach a piece standing against it).
- Cause: almost no direct light reaches the south place. Its nearest light (`PointLight_6`) is under the deck, and
  the others are near the end of their reach. The north place has four lights above it within 650 to 860 units. The
  map's own pieces there are lit by the light build's bounce, which a piece lit live doesn't get. The map gives units
  a fill for that, the sky light, and our pieces leave it out (F-52), so the side facing away from the little light
  that reaches is black.
- Options: move the piece where the map's lights reach it, or give our pieces a fill of their own (`AmbientGlow` on
  their light environments, set at load; not yet really tried: run 5's in-play test was on a copy that had stopped
  following light changes).
- 7 November: the copies baked themselves (baker step L4) now reach these pairs. The editor's Build makes groups that
  break together in the map too, linked there ([EXP-20](experiments/EXP-20-growing-writer.md) run 7, the temple
  project). It passed: the pairs are lit, and they break together.

### F-57: A copy made in the map isn't in the tile data
**Verified** (EXP-20 run 4b: the copy gives cover, and the mission loads).
- Symptom: in EXP-20 run 3 a soldier could walk into the lamp post copied as a new actor of the bar. The
  move cursor stood on its base.
- Cause:
  - The tiles are baked into the map (F-04), and a copy made by `tools/bake/native_copy.py` is in none of them.
  - At load the battle rebuilds only what its `XComRebuildWorldDataVolume`s cover, plus radar arrays and Meld
    containers (`XGBattle.DoWorldDataRebuild`). The bar has no such volume.
  - Above the ground, the rebuild re-checks only tiles with baked low bits (F-29).
- Fix (`native_copy.add_tiles`, on by default):
  - Seed bit 0x1 on the tiles the copy crosses above the ground, plus a ring of one tile and one level above. The
    bake marks those too: the original post's neighbours carry direction bits toward it at every level, and the tile
    over its top has a bit of its own.
  - Add an `XComRebuildWorldDataVolume` over them, cloned from one of the map's trigger volumes and retyped through
    new imports.
  - The battle rebuilds it at load and after a saved game loads.
- Open: `tools/upk/seed_map.py`'s plan for the editor's spawned copies seeds only the tiles a copy's box crosses,
  not that ring. Whether those copies' neighbours miss direction bits above the ground hasn't been checked.

### F-58: A piece taken out of the map's actor list is still listed elsewhere
**Verified** harmless (EXP-20 run 8, 7 November: the pool table and its glass gone, their tiles open, and no ghost in
the cutaway or after a save and reload).
- What: since 7 November the editor's Build hides a piece by setting its slot in the Level's actor list to 0
  (`native_copy.hide_pieces`), as a level designer's delete does. But its export stays in the package, and other
  objects still list it: the building's floor caches (`Floors[].m_aCachedActors`, their `ResidentActor`) and a
  visibility group (`XComVisGroupData`). A Kismet sequence could too.
- Why it should be harmless: those references load the actor, but the level attaches, ticks and iterates only the
  actors in its list, and the floor code acts only through attached components (native-code notes, `ShowFloor`).
- Risk: something that attaches or shows it again (a visibility toggle, a Kismet action). Then it would stand
  without its tiles, as a ghost.
- Fix if the game shows it: take it out of those lists too, as `AffectedChildren` already is.
- Seen again in [EXP-97](experiments/EXP-97-clear-by-parts.md) (24 November 2026), for a Kismet action: on URB_Bar with
  its effects alone cleared, a soldier in a rat trigger fired its touch event, whose script sets values on rat emitters
  the clear took out of the list; nothing showed, the game went on and its quicksave loaded. The taken emitters and
  lights read their components not attached. (The building floors' emitter lists no longer name the emitters a clear
  takes out since the same day.)

### F-59: Builds assumed what Bar and Temple Ship have
**Fixed** offline (7 November, all-maps support); a Build of another map is still to be played.
- What: the first Build on another map (URB_PoliceStation: a plain piece moved, one deleted, on a test server)
  failed twice in the copy-and-relight step:
  - a copy's tile-rebuild volume is cloned from the map's `TriggerVolume_0` (`native_copy.add_rebuild_volume`), and
    URB_PoliceStation has no trigger volume at all;
  - the relight refused to remove a piece that casts no shadow (`no shadow caster named ...`): the piece moved has
    `CastShadow` off, so neither it nor its copy is a caster.
- Also: 65 of LWR's 95 battle maps have several `DefaultMaps.ini` records (one per mission they serve), and 13 of
  those stream different landing intros on different records; the Build refused any map without exactly one record.
- Fix:
  - `native_copy.rebuild_template` takes `TriggerVolume_0` where the map has it, else the first plain, unrotated
    volume of the persistent level by class: a rebuild volume of the map's own, a trigger volume, then
    `XComNoSpawnVolume` (URB_PoliceStation's `XComNoSpawnVolume_11`), `GameCameraBlockingVolume` and
    `XComCursorVolume`. The clone is retyped as before; properties its new class lacks are the risk. Of LWR's 95
    battle maps, 69 have a trigger volume and 25 fall back (`XComNoSpawnVolume` 20, `XComCursorVolume` 3,
    `GameCameraBlockingVolume` 2); the multiplayer blank `CB2_MP_Blank` has none, so a copy there is refused.
  - `relight.Scene` takes a removed piece that casts no shadow as removing nothing; a name the map doesn't have is
    still refused.
  - the Build writes one record per mission, with an intro copy per distinct intro
    (`build.config_lines`, `Build.intro_copies`); the lab's test slot plays the map's abduction record
    (`deploy_fixture.slot_record`).
- To confirm in the game: a Build of a map without `TriggerVolume_0` whose copy blocks and gives cover (the rebuild
  volume works when cloned from another class).

### F-60: A ladder copy loses its way down when its top tile is rebuilt after its foot
**Verified** (EXP-22 run 1, 8 November: a moved and a quarter-turned ladder both give a route up, and again after
a save and reload; no route shows where the moved one stood; run 2 on CSmallScout_Farm the same, with a near
helper taken out of `patch_farm`'s copy). The down link itself isn't seen in the game: a soldier
going down drops off the roof's edge, ladder or not, so it is left to the A* probe.
- What: a ladder made in the map (`native_copy.py`) climbs only through the links the battle's tile rebuild makes for
  it. The rebuild makes both from the foot tile, and a top tile rebuilt later empties the down link again. A copy's
  own rebuild volume adds its foot before its top whenever the ladder faces +X or +Y (X runs outer, Z inner), and a
  patch's hidden ladder beside a moved one (F-30's `patch_bar` helpers) keeps the old place climbable.
- Cause: the rebuild's work set is one set in first-added order (research/native/ladder-links.md, G5).
- Fix:
  - a rebuild volume of sphere radius 24 over the linked top tile alone, first among the volumes the Build adds
    (`native_copy.tile_volume`); the Build simulates the rebuild order on the built map and refuses a ladder whose
    top would come after its foot (`ladder_order`);
  - the patch's helper ladder is taken out of the variant's copy of the patch (`stream_copy.py`), which the variant
    streams in its place;
  - the compiler refuses a ladder whose foot, or top, has no floor (`ladder-climb`).
- Not covered yet: LWR's mutator queues its own tiles before the map's volumes and isn't simulated; a ladder
  facing -X or -Y (the rebuild puts its top first anyway).

### F-61: A copy is in no wall's fragment columns, and a hidden piece stays in them
**Verified** (EXP-23 run 1, 8 November: checks played by hand, breaking the wall beside a door copy among them, all as
expected; `test_native_copy.test_a_door_copy_joins_its_walls_columns_and_its_floors_cutaway`).
- What: a fracturing wall lists, per fragment column, the pieces that go when that column breaks
  (`FragmentColumns(k).DestructibleCache`): a door's leaf and frame in 8 to 12 columns of their wall, fences and
  wrecks in a car glass's. A copy made in the map is in none, so breaking the wall around a copied door would leave
  the door standing; a hidden piece stays listed, so breaking its wall acts on a piece out of the level (a latent M1
  gap for hidden fences and signs).
- Cause: the bake makes the lists, and no rule of the columns' own reproduces them (over Bar's 289 listed pieces, a
  padded box of the piece lists exactly the same columns for at most 42).
- Fix (`native_copy.edit_columns`): every hidden piece leaves every column; a door's copy takes its original's
  listing carried by its move: each listing column, moved with the copy, lists it in every column of a wall still in
  the map that it covers by half, with the original's MinZ.

### F-62: Copies made in the map are in no building floor's cutaway
**Verified** (EXP-23, 8 November: run 1, the door copies hide and cut down with the bar's other doors; run 3, on
URB_ResearchOutpost's floor 2, a copy from another building's ground floor among them; the same test).
- What: as F-31 for the patch's copies, a copy made in the map is in no floor's `m_aCachedActors`, so it doesn't hide
  or cut down with its floor; the compiler warned of it (`building-floor`).
- Fix (`native_copy.edit_floor_caches`): every copy whose original is in a floor's cutaway gets its original's entry
  in the floor whose floor volumes overlap the copy's box most (EXP-23 run 2: Police Station's floor volumes end on
  its back wall's line, where a door's centre lies on their face), as far above it as the original's listing is above the
  original's floor (CutdownFloor moved by as many floors); a copy standing in no building floor gets none, unless
  its original stands in none either (a ladder on a shed's outer wall, CSmallScout_Farm): then it keeps the
  original's listing. The copy
  has its original's floor component and `bCutoutMask` (cloned with it), which F-31 found the cutaway works through.
  The compiler's warning now says so: it can't tell which floor, since the export holds no floor volume boxes.

### F-63: A piece the map's Kismet names, moved or deleted, leaves its script acting on the hidden original
**Fixed** (8 November, refused by the compiler; `test_compiler.test_a_piece_the_maps_kismet_names_is_copied_not_moved_or_deleted`,
`test_links.test_bars_kismet_names_its_grounded_skyranger_and_drop_zone`).
- What: a map's Kismet names some placed pieces: Bar's and Police Station's landing hides the grounded Skyranger and
  its drop zone (`XComLevelActor_138` and `_6` on Bar) with a `SeqAct_ToggleHidden`. Both are scenery, so the
  editor built moves and deletes of them: the script then toggles the hidden original, and a moved copy stays drawn.
- Fix: export 15 records what of the package's Kismet names each piece (`referencedBy`: the op and link using the
  variable that holds it, or the sequence object and property); the compiler refuses moving or deleting such a piece
  (`mission-linked`) and allows copying it; the inspector marks it (Mission script). Since 13 November 2026 a move or
  delete builds, with the warning (map buildings plan, step E2b). Since 23 November 2026 the Build empties the Kismet's
  references to a deleted piece (its variables, events' originators and object lists; an event left with no
  originator switched off: [kismet_cut.py](../tools/bake/kismet_cut.py)), so its script acts on nothing in its place,
  and the compiler says it in a note; a moved piece keeps its warning, and a deleted one the script waits on too, but
  on a cleared map. On the five maps read (Bar,
  Police Station, the outpost, the farm, the forest trench) the Kismet names no ladder, door or car.
  Since F-399 the Build also clears references to an original removed when a move creates a replacement.

### F-64: A copied car's glass keeps its original's fragment columns where the original stands
**Verified** (EXP-24 run 1, 8 November: a check by hand of a moved sedan and a turned copy of Bar's police car,
which looked right, with no `CachedFrag` or `REBUILD PATHING!` lines in the log;
`test_native_copy.test_a_car_copys_glass_columns_turn_and_move_with_it`,
`test_a_car_copys_glass_drops_column_entries_of_other_pieces`).
- What: a car's fractured glass lists, per fragment column, a box and the pieces that go when that column breaks
  (the body, a police car's parts, on some maps a fence or a neighbouring wreck: Police Station's car 1071 lists
  `XComDestructibleActor_1070`), and a broken column adds a fire spot (plan 7.2). Cloned with its car, the glass keeps
  those boxes at the original's place, and its entries for pieces outside the car still name the pieces round the
  original: breaking the copy's glass would break or set fire to things where the original stands.
- Fix (`native_copy.move_columns`, plan 7.2 and G8's glass half): each column's box carried with the copy's move (a
  quarter turn keeps it axis aligned), every MinZ raised by the storey shift, the fragment indices kept, the entries
  of the assembly's own members kept (the clone points them at the copies) and the others dropped, so a copy's glass
  doesn't break a fence at its new place (a known limit).

### F-65: A van's copy has no building of its own, and a moved or deleted van leaves its building behind
**Verified** (EXP-24 run 3, 8 November: soldiers walk into a turned delivery van copy's and a moved short van's cargo
areas, the copy's roof cuts away over a soldier inside, also after a reload; run 4 on Police
Station, a delivery van copied a quarter turn round, one moved and one deleted, passed the same day on a quick check;
`test_native_copy.test_a_van_copy_takes_its_building_and_floor_volumes_along`,
`test_a_deleted_vans_building_leaves_the_level_with_it`).
- What: a van (Bar's moving vans and delivery van, Police Station's delivery vans) is a car with an
  `XComBuildingVolume` and two `XComFloorVolume`s of its own (floor 0 its cargo area, floor 1 its roof), which list its
  parts, so its roof cuts away over a soldier inside. They have no mesh, so the export lists no object for them and the
  compiler's assembly is the parts alone: copying the parts gave a van with no cutaway, and moving or deleting one left
  its building and floor volumes where it stood, listing hidden parts.
- Fix (plan section 7.6): `native_copy.van_buildings` finds the van's building (more than half of its listed
  residents are the van's parts, as the compiler tells a van); it and its floor volumes are cloned with the parts,
  carried by their move (`moved_pose`: a quarter turn turns them); the copy keeps only the van's own residents (pieces
  under the original stay out) and its visibility groups are emptied (`edit_van_building`); a moved or deleted van's
  building and floor volumes leave the level's actor list (`hide_van_buildings`). The compiler gives a van's parts no
  `building-floor` note.
- The rebuild makes the copy's cargo floor into floor tiles, as the bake made the original's (F-47's question, for
  copies made in the map: they keep the saved properties script copies lacked). A soldier on a copy's roof wasn't
  looked at.

### F-66: Street Hurricane's moving vans climb by patch helpers, and their ladders aren't part of the van
**Open** (8 November, offline, EXP-25 run 6's planning). Not a bug in a copy yet: the compiler refuses the copy.
- What: URB_StreetHurricane_Terror's two moving vans (`PRE` moving van, 14 parts each, cabs `XComDestructibleActor_27`
  and `_230`) each have two `LadderVehicleA_256` ladders up their back (`XComLadder_1` to `_4`). The ladders are their
  own assemblies, not the van's (the compiler joins a van from its prefab's parts, and the ladders aren't in it). The
  map's floor data has no floor at their tops (the van's roof), so the climb comes from `patch_streethurricane`'s 4
  exact helpers (plan 3.6). A copy of a van with its ladders, even at the van's own place, fails the compiler's end
  check (`ladder-climb`: "its top tile ... has no floor in the map").
- So on that map a van copy has no ladders, and a moved van leaves its ladders standing (they would have to be moved
  with it by hand; their helpers then go with them as hides).
- Next, if wanted: join a van's ladders to its assembly where they stand against it, and let the compiler accept a
  ladder whose top is on the assembly's own roof, if the rebuild makes the copy's roof floor tiles (EXP-24 run 3
  showed it does for cargo floors; roofs weren't looked at). EXP-25 run 6 copies a sedan instead.

### F-67: A rebuild volume was cloned from a volume with no brush
**Fixed** (8 November, offline; `test_native_copy.RebuildTemplateBrush.test_a_volume_with_no_brush_is_passed_over`).
- What: EXP-25 run 4's first build on URB_Demolition_EWI failed at its first copy: `GameCameraBlockingVolume_0 has
  no brush`. The map has no trigger volume, so `rebuild_template` fell back by class (F-59) to its camera blocking
  volumes, which are plain volumes but have no brush model (`Brush` is none on the actor and its component), and the
  rebuild volume's size is its template's brush scaled.
- Fix: `rebuild_template` takes only a volume with a brush model; on Demolition that is `XComCursorVolume_0`.

### F-69: A wall's fragment columns also list its neighbours' columns, and a wall's copy keeps all its listings
**Verified** in the main (EXP-28 run 1, 9 November: a run by hand of a wall copied with its doors, a counter section
moved and a wall deleted, all seeming right; the log shows a blast on the wall copy taking its door copy and frame, and
a save and reload finding the broken copy by name). Not looked at: a wall's copy against other walls, a storey move.
([EXP-28](experiments/EXP-28-fracturing-physics.md);
`test_native_copy.test_a_wall_copy_takes_its_columns_and_the_doors_copied_with_it`,
`test_a_hidden_wall_leaves_its_neighbours_columns_and_a_door_copy_joins_a_walls_copy`). Found when fracturing pieces
of their own (walls, storey floors, roof slabs, a bar's counter) were switched on for the Build.
- What: each of a fracturing piece's `FragmentColumns` saves three lists: `FragCache` (its own fragments, by index),
  `DestructibleCache` (the pieces that go when the column breaks, F-61) and `FracActorCache` (`FracActor`,
  `ColumnIndex`: columns of other fracturing pieces beside it). Bar's 60 fracturing pieces have 1,037 columns and
  2,969 such neighbour listings; a car's glass has none, so the glass's recipe (F-64) never met them.
  - A clone of a wall keeps every listing: breaking a column of the copy would act on the pictures, shelves and
    doors on the original and on the original's neighbours' columns, where the original stands.
  - A hidden wall stays in its neighbours' `FracActorCache`, as a hidden piece stayed in `DestructibleCache` (F-61).
- No rule of the boxes reproduces the neighbour lists: every listed pair of columns touches or overlaps, but 663
  pairs of columns of different pieces less than half a unit apart aren't listed (44 of them overlap on all three
  axes), and 135 listings aren't mutual. So the lists are carried, not made anew.
  - **Rule found** (18 November 2026, the custom geometry plan's M3 audit,
    [frac-neighbours.md](native/frac-neighbours.md), [wall-joints.py](evidence/wall-joints.py)): column X of piece A
    lists column n of piece B when X's box touches or overlaps B_n's box cut to B's own vertex box grown by one unit
    (closed boxes). It gives the saved list exactly for 61,805 of 62,460 columns over 151 maps (601 listings missed,
    550 added of 131,507, between a few pieces per map that look moved after the lists were made); exact on URB_Bar
    (1,037 of 1,037). Only B's box is cut, so a top-storey column reaching above its piece is listed one way: the
    135. Columns lie on the piece's own grid (96 x 96 x 192 from its vertices' lowest corner less one unit).
  - What a listing does (the natives): a damaged column hands the same damage, up to the same height, to each
    listed column (`TakeCollateralDamage` -> `DamageColumn(..., false)`), one step, no further cascade.
- Fix (`native_copy.move_columns`, for every fracturing copy now, not only a car's glass; `edit_columns`):
  - a copy's `DestructibleCache` and `FracActorCache` keep the entries of its own assembly and of pieces copied in
    the same build by the same rigid move (`same_move`: a wall's door, the wall beside it), now naming those copies;
    the rest are dropped;
  - every hidden fracturing piece leaves every `FracActorCache`;
  - a door's copy joins the columns of a wall's copy too (the copies' columns are destinations), once: a column
    that lists it already is left alone. A hidden wall's listing still carries its door (a door moved with its wall,
    or to another).
- Kept to the grid: a fracturing piece builds only moved by whole tiles and storeys and turned by quarter turns
  (`compiler.single_grid_rule`, the page's recipe snap), since the columns are saved one to a tile and are carried
  rigidly. Other poses need the columns made anew.
- Known limits: a wall's copy placed against other walls lists none of them and is listed by none, so whatever the
  game does through `FracActorCache` (not worked out) doesn't pass between them; a piece hung on a wall's copy
  afterwards (not copied with it) isn't in its columns.
- Seen in the game (EXP-28 run 1): a wall copy's cover and sight blocking, breaking it, its doors going with it, a
  moved counter section, a deleted wall (its tiles free after the rebuild, read from the save), a save and reload
  with a broken copy. A storey floor's copy carries floor tiles where it has standing room (F-71).
- Also fixed (9 November, offline; `test_native_copy.test_a_storey_floor_copy_moved_up_takes_its_fragment_heights_along`):
  a fractured mesh component saves its fragments' lowest and highest world height (`FragmentBoundsMinZ`,
  `FragmentBoundsMaxZ`: Bar's inner wall, standing at z 16, saves -0.04 and 400; its roof slab at z 400 saves 398 and
  402). A copy moved up or down kept its original's; `native_copy.shift_fragment_heights` moves them with it. What
  the game reads them for wasn't worked out, and no copy moved by a storey has been played.

### F-70: Bar's corpses are physics props tagged `deleteme`; the game shows them
**Open** in part (EXP-28 run 1, 9 November: the map's corpses show in the game as green fogged bodies, two of them in
the run's screenshot, and the log checks both copies at each load; the copied, moved and deleted corpses seemed
right, without detail. Before the run, offline:)
- What: URB_Bar's 14 physics props (`KAsset`, the `CivFlat*` corpses of `CHH_FoggedMaleCivs.Rigidbodies`) all carry
  the tag `deleteme`. The game has a Kismet action that takes every actor with a tag (`SeqAct_RemoveActor`,
  XComGame: a `KAsset` is destroyed with `ForceDestroy`, anything else hidden), but URB_Bar's own Kismet has no such
  action, and no script read so far names the tag. F-44's note had Bar's own corpses "most likely hidden all along";
  what removes them, if anything does, wasn't found.
- So what a physics prop's copy does in the game is open on two counts: whether Bar's corpses show at all (a copy
  keeps the tag, so it shares their fate), and, where one shows, whether the clone rests at its pose and survives a
  save. The Build makes the clone (its skeletal mesh component, its physics asset and a light environment of its
  own; `test_native_copy.test_a_physics_prop_is_cloned_with_its_skeletal_mesh`); EXP-28 run 1 looks for the corpses
  at their marks and reads the log.
- Still open: what the tag is for, and a physics prop that isn't a corpse lying flat (does a clone rest at a pose
  given to it, and after a save).

### F-71: A floor's copy gets floor only on tiles with standing room over them
**Verified** (EXP-28 run 1, 9 November: no soldier could be put on a storey floor strip's copy; read from the
run's save with `tools/lab/save_tiles.py`).
- What: Bar's upstairs floor strip `XComFracLevelActor_17` (10 tiles by 1, top at 210) was copied 2 tiles north, over
  the front room, where the map has no floor at that height. After the game's tile rebuild, 4 of its 10 tiles have
  the floor bit (`0x2000`: tiles (19..22, 23, 3)) and 6 don't ((13..18, 23, 3)).
- Cause: over those six the level above, (13..18, 23, 4), is occupied in the map's own bake (`0x8000`): the
  ceiling's air duct (`BarCeilingAirDuctA`, drawn from z 342, 132 above the strip) hangs there. Over the other four
  only the ceiling's I-beams (from z 362, 152 above) and its lights are overhead. The rebuild gives no floor to a
  tile a soldier can't stand on.
- So: the rebuild does make floor from a fracturing floor's copy (as from a plain one, EXP-27), tile by tile. A
  floor copy under something hanging lower than about 150 units over it stays without floor there. Whether F-47
  (a script copy of a floor inside EXP-08's block, 151 and then 188 units under its ceiling) was this too can't be
  told from its notes: its run 3b had 188 units and still no floor.
- Warned in part (the compiler's HEADROOM, 150 units): a flat piece the project adds with another piece the project
  adds hanging less than that over some of its tiles (`floor-headroom`), and a made slab standing less than that over
  the map's own floor tiles (`slab-headroom`). Until 28 November this finding's own case, a copy under one of the
  map's own pieces (the duct here), was warned by nothing; and the export held the saved floor tiles but not the
  map's occupied tiles (the static flags), which it stepped over.
- Warned since 28 November (export 51): the export holds the map's fully occupied tiles (`tactical.fullTiles`, runs
  up a column, from the static flags: OCCUPIED without PARTLY), and the compiler blocks a flat piece's tile when that
  tile or the one above is full, less the tiles a deleted or moved piece of the map, or one whose flags change, stood
  on, and says nothing on a map whose pieces are cleared. A copy, a piece made floor by its flags or an invisible
  floor is warned `floor-headroom` with its tiles ("one of the map's own pieces fills those tiles or the ones over
  them"), a made floor or roof `slab-headroom`; the ladder chip counts the same floor (web/ladders.js). Checked on
  URB_Bar's export 51: this strip copied two tiles north is warned for (13..18, 23, 3) and not for (19..22, 23, 3),
  the run's own numbers. Not changed: the project's own overhangs still go by HEADROOM's round 150 rather than the
  level rule (a tile's middle 60 to 92 over its level's bottom), which a floor near its level's top meets lower.

## Starting a battle without a campaign (EXP-29)

### F-72: The game starts straight in a battle on a map, given `-EXEC=` and `open`
**Verified** (EXP-29 runs 1, 6 and 7, 9 November, in the lab copy through Steam).
- What: with `-EXEC=<file>` on its command line the game runs the file's console commands as it starts (it reads it
  from `XEW\Binaries`), and `open <Map>` in it loads the map as a battle: the Skyranger lands and turn 1 begins, with
  no campaign started and no map record changed. About half a minute from the launcher's click.
- Through Steam: `steam.exe -applaunch 200510 -EXEC=<file>` needs no launch option. Steam hands the argument to the
  game's stub, the launcher hands it to `XComEW.exe` (`-FROMLAUNCHER -EXEC=… -LANGUAGE=INT`). The launcher still asks
  which game.
- Which record: the first in `DefaultMaps.ini` whose Name is the map's. Its streams are streamed (the patch, the
  landing intro) and LWR's landing zones are looked up by the map's name, so a variant plays from a record of its own
  that is out of rotation (`bInRotation=False`), and a map of the game's needs nothing.
- The battle: `XComTacticalGame.m_bLoadingFromShell` is true when the URL doesn't say `LoadingFromStrategy`, and
  `XComTacticalGRI.InitBattle` then builds the battle from the profile's developer squad, with aliens of the game's
  choosing (`XGBattleDesc.Generate`). It is Firaxis's own path, and LWR's mutators, pods, meld and landing code run
  in it. The squad needs F-74.
- The map as the command line's first word (the engine adds `?LoadingFromShell=1?NoLoadingScreen=1`) wasn't tried:
  the launcher puts `-FROMLAUNCHER` first, so it would need a launch option.
- Used by: the editor's Play in game (`tools/viewer/gamelaunch.py`, `play.py`).
- Saving in it does not work (F-89).
- Not known: a whole battle and its end, whether the profile is ever written (it is the game's default
  one on this path), missions with a script of their own, plain Enemy Within.

### F-73: The console's `set` saves the class's config, layout and all
**Verified** (EXP-29 runs 2 to 6, 9 November).
- What: `set <Class> <Property> <Value>`, `get` and `getall` work in the shipped game. After a `set` the engine
  saves the class's config (its default object's `SaveConfig`), whatever property was set: `set XComContentManager
  bAllowJITLoad True` wrote the line into `XComContent.ini` and rewrote the content manager's whole section there in
  the engine's own layout; `set XComOnlineProfileSettings m_aSoldiers …`, a property that isn't config, wrote the
  class's `LoadoutSlots` out.
- So: a play's commands change the user's `XComContent.ini` for good unless it is put back. The editor keeps the file
  aside before a play and puts it back once the game has closed (`installs.backup_config`, `restore_config`; EXP-29
  run 7: the same hash as before).
- A `set` reaches the class's default object and every object of the class alive then, not one made later from
  values read earlier: the squad is built when the game starts, so setting `LoadoutSlots` in the file changes nothing
  (run 2).

### F-74: The squad of a battle started from the console has to be loaded and written by the commands
**Verified** (EXP-29 runs 1, 3, 4, 6 and 7, 9 November).
- What: started with `open` alone, the squad had no bodies and half of it no weapons (run 1).
  - Bodies: nothing on this path asks for the soldiers' content; the base does in a campaign, and Firaxis's shell did
    before its `open`. `XGBattle`'s own load for a restart (a URL with "restart" in it) comes before the battle's
    description exists (run 2).
  - Weapons: the developer squad (`XComOnlineProfileSettings.LoadoutSlots`) is two MEC troopers, a heavy and a
    support, and the MECs' gear comes out empty under Long War.
- Fix: two commands before `open`.
  - `set XComContentManager bAllowJITLoad True`: the content manager loads what is asked for and missing (`WARNING:
    JIT Loading Soldier_MaleKevlar.ARC_MaleKevlar`, and the weapons).
  - `set XComOnlineProfileSettings m_aSoldiers (…)`: the squad itself, in the text `getall` prints it in, six
    soldiers in a line of some 4,800 characters. Items are numbers in `XGGameData.EItemType`, which Long War
    renumbers (LWR: kevlar 59, carapace 60, frag grenade 81).
- Limit: the numbers are LWR's. Long War's are taken to be the same; for plain Enemy Within the editor sets no squad
  and the game's own plays (not tried).

### F-75: Long War's voice picker can run away, and the game then stops as it starts
**Accepted** (EXP-29 run 5, 9 November: the lab game stopped at start-up; avoided, not fixed).
- What: `Runaway loop detected (over 1000000 iterations)` in `XComContentManager.GetPossibleVoices`, called from
  `XGCharacterGenerator.CreateTSoldier` while the shell made the developer squad.
- Cause: the function keeps its loop counter in the first element of the list it fills, and removes voices from that
  list by value (`RemoveItem`); a voice whose number is the counter's takes the counter out. Which soldier meets it
  depends on its random country. The game's own four `LoadoutSlots` make the same four soldiers at every start and
  never meet it; six slots saved into `XComContent.ini` (F-73) did, at every start.
- So: no soldier is generated for a play (the squad is written out, F-74), and `LoadoutSlots` is never set. A game
  that stops this way starts again once `XComContent.ini` is deleted (the game makes it afresh).

### F-76: A variant of an alien base never leaves its intro: the entrance picks its scene by map name
**Verified** (10 November 2026: aba1_test's rebuild played by hand with Play in game, and it works). Found in a play: Play in game on a quick build of
AlienBase01 (project aba1_test, `AlienBase01_Aba1Tes_da5a`) loaded the battle, then the camera stayed in a cutscene
that never started.
- The log: the map, its streams, the aliens and the squad all loaded; the two working plays before it (a Temple Ship
  variant, the EXP-26 Bar) log `Applying property m_bTacticalIntroDone for object XGBattle_SPAssault_0` 7 s and 22 s
  in, this one never did in its 30 s.
- Cause: the alien bases' intro, `CIN_TP05A_EnteringAlienBase` (streamed by both alien base records), starts on
  `SeqEvent_OnTacticalIntro`: cinematic mode on, `SetFOW 0`, then `SeqCond_SwitchString_1` ("Which alien base map are
  we in?") on the event's `MapName`, with cases `AlienBase01`, `AlienBase02` and `Default`. Only the two map cases lead
  on (a `SeqAct_SetLocation` for the squad's rig, then the matinee, whose end sets the battle's intro done and turns
  cinematic mode off). A variant's name matches neither, so nothing follows and cinematic mode stays on: F-45's cause
  in another package. Read with `tools/upk/kismet_links.py`.
- Scope: of every `CIN_` package LWR's records stream, only three switch on a map name: the two landings (F-45) and
  this one. Temple Ship's arrival (`CIN_TP12A_ArriveTempleShip`) has no switch, which is why its variants played.
  The exe doesn't name `CIN_TP05A_EnteringAlienBase` (it names the landings and `CIN_TP12A_ArriveTempleShip`); the
  script names it only in its built-in copy of the maps list.
- Fix: the Build's intro copies take it too (`INTROS` in `tools/editor/build.py` and `tools/bake/intro_copy.py`):
  the variant streams `CIN_TP05A_EnteringAlienBase_<variant>`, whose switch names the variant in the base map's case.
  `intro_copy.py` needed no other change (the copy keeps every export; entry 0 of 3 renamed).
- The log's `AActor::SetBase : Bone (Cabin) not found on SkeletalMeshActor_0` (the squad seated on the entrance's
  rig, which has no Skyranger cabin) is not the cause, as far as is known; whether it shows in the game's own alien
  base missions wasn't checked.
- Play in game still writes a variant's record as an abduction (`installs.plan_record`), as for every kind of map;
  that is fine for map testing.

### F-77: The campaign's first map had no volume a rebuild volume could be cloned from
**Fixed** (10 November 2026, offline: `test_native_copy.RebuildTemplateIntro`, and the EXP-30 project built; not
played yet: [EXP-30](experiments/EXP-30-intro-map.md)). Found by the first Build on Act1_IntroLevel, once the map
browser listed it (testers asked for it, taking it for the campaign's first mission): a project deleting the police car
stopped in `native_copy.py` with "the map has no plain, unrotated volume with a brush to clone a rebuild volume from".
- Cause: a hidden or copied piece gets an `XComRebuildWorldDataVolume` cloned from a volume of the map
  (`rebuild_template`: `TriggerVolume_0`, else F-59's classes, each with a brush model, F-67). Act1_IntroLevel has no
  trigger, no-spawn or cursor volume, and its four camera blocking volumes have no brush.
- Fix: `LightmassImportanceVolume` is the last fallback class (`REBUILD_FALLBACKS`). Its export saves only what every
  brushed volume saves (`Brush`, `BrushComponent`, `CollisionComponent`, `Location`, `Tag`, `SavedSelections`,
  `bDirtyComponents`), none of its own; on the intro map that is `LightmassImportanceVolume_1`.
- EXP-30 run 2 (a play of that project by hand): the car and its glass are gone and the battle's world data rebuild
  ran. Whether a soldier stands where the car stood isn't shown: those tiles are the last rows of the map's 19-row
  grid, at the playable area's edge.

### F-78: The tutorial's map, opened with no record, crashed the game
**Fixed** (10 November 2026, offline: `test_play.test_the_tutorial_map_alone_plays_with_a_copy_of_its_commented_out_record`;
not played yet: [EXP-30](experiments/EXP-30-intro-map.md) run 3). Found in EXP-30 run 1: Play in game on
Act1_IntroLevel alone opened for a second, then the game crashed.
- What: the battle loaded (squad, four sectoid pods), then `Critical error` 8 s after `LoadMap`, at XComEW.exe
  0xafca98. Play in game installs nothing for a map alone, and LWR comments out both of this map's records, so the
  game found no record (`GetCurrentMapMetaData`) and streamed no intro.
- Cause, as far as the runs show: the missing record. The project of run 2, with a live copy of the abduction record,
  played (the intro streamed and ended at once), with the same tutorial Kismet in the map.
- Fix: `installs.install_map_record`: before a play of a map alone whose records the install comments out
  (`maplist.SWITCHED_OFF`), a live copy of its abduction record goes in after the commented-out one, out of rotation,
  with a comment line, kept in the install's ledger like a variant's record; the next play replaces it and Remove from
  game takes it out. While it is in, a game that opens Act1_IntroLevel by name (the tutorial) finds that record.

### F-79: A cover block crashed the game as the map loaded: its component's native data was the UDK's, not EW's
**Verified** (10 November 2026: the rebuild played by hand, [EXP-31](experiments/EXP-31-cover-blocks.md) run 1, and
the map loaded; offline: `test_cover_blocks.BuiltInTheMap.test_the_mesh_components_native_data_is_the_maps_own`).
Found in a play: a
project on CSmallScout_Farm with a cover block stopped the game before the map finished loading,
`Bad import index 65535/334` in `Launch.log`; the same project without the block had played.
- Cause: the recipe gave the block's `StaticMeshComponent` the native data LWR's hidden helpers save (an empty
  LODData). `patch_policestation.upk` is UDK-cooked (licensee 0); the game's maps (licensee 64) save two mesh-swap LOD
  records and their two meshes after the LODData, 46 bytes for a component with no LOD. The game read 42 bytes past
  the component, into the next export, and took a reference out of them.
- Fix: the recipe's component saves the 46 bytes. The StaticMesh export saves the same fields in both kinds of
  package, and XComLevelActor and XComFloorComponent save no native data in either.
- Lesson: an export modelled on a UDK-cooked package (licensee 0) must be checked against the destination map's own
  exports of its class, not only against the UDK package's.

### F-80: Cover blocks gave no cover and let units through: the rebuild skips a level actor whose mesh has no BodySetup
**Verified** on level ground (10 November 2026, [EXP-31](experiments/EXP-31-cover-blocks.md) run 3: the rebuild played
by hand, the blocks stop a soldier and give cover; offline:
`test_cover_blocks.BuiltInTheMap.test_each_box_has_a_body_setup_as_the_maps_own` and `GameBoxHull`). On a ramp the
block still gave no cover: F-81, the game's own rule.
Found in EXP-31 run 1, once the map loaded (F-79): high blocks over a small rock (half cover) and over a
rock on a ramp changed nothing, and a block in the open neither stopped a soldier nor gave cover. Run 2, with the
first fix, was the same.
- Cause (read from the native code: [native code notes](native-code-notes.md), "How the rebuild decides a tile is
  occupied"): the tile rebuild's occupancy test (`0xA58810`) skips an XComLevelActor whose StaticMesh has no
  `BodySetup` before it tests any collision (`0xA58D56`), and the component's checks (flags `0x860D3` and `0x860C0`,
  not complex) use the mesh's simple collision while its `UseSimple...Collision` flags are on, finding nothing when
  there is no BodySetup. The box mesh the Build wrote had none: the writer had taken the triangles to be the
  fallback. LWR's `CoverPatch` boxes, the game's `FX_Utilities` boxes and nearly every mesh of the game's maps carry an
  `RB_BodySetup` with a convex hull in `AggGeom` (none with pre-cooked data).
- First fix, not enough (run 2): the mesh saved `UseSimpleBoxCollision` and `UseSimpleLineCollision` off, as the
  map's hay bales do, so the checks would use the triangles. The occupancy test still wants the BodySetup.
- Fix: each box mesh gets an `RB_BodySetup` of its own (`cover_blocks.body_setup_properties`), in its `BodySetup`
  property and native field: the version every map's RB_BodySetups save, one convex element of the box's eight corners
  laid out as the game's `FX_Utilities.Box_96x96x96` has its hull (a 96-unit box's is that hull float for float), no
  pre-cooked data; the flags back at their defaults. The meshes' half-extents (48 or more) pass the test's size rule.
- Hidden actors count: the collision hash's walk keeps primitives by their bounding box and tests no hidden flag
  (read after run 3), and the hidden blocks worked in run 3.

### F-81: A soldier on a sloped floor tile gets no cover, from the game's pieces or a cover block
**Explained: the game's own rule** (10 November 2026; [EXP-31](experiments/EXP-31-cover-blocks.md) run 3). Found in a
play: a high cover block over a rock on CSmallScout_Farm's ramp (by the UFO) gave no cover, at its first height and
again sunk into the ground, while blocks on level ground did; the game's own rock there gives little cover too.
- Cause: the tile rebuild's floor-detail step (`0xA0A2B0`, where a floor tile's details are worked out) runs only on
  floor tiles without the sloped bit `0x4000`, which the floor trace sets where the floor is steeper than about 10°
  ([native code notes](native-code-notes.md), "How the rebuild decides a tile is occupied"). The ramp's tiles there
  are sloped (level 3, row y 4). The baked data agrees across maps: 3 to 5% of sloped floor tiles have cover direction
  bits (on the farm all at level 0 by the map's edge, themselves occupied) against 26 to 37% of flat ones, and none
  where units walk on the farm's ramps.
- Not the block's pivot: the octree walk that picks the actors near a tile keeps them by their bounding box (checked
  in the code after a guess that it used the actor's location, which a block's corner pivot would have missed).
- What a block can still do there: stop movement onto its own tiles (the occupancy test doesn't care about slope),
  and give cover to soldiers on flat tiles beside it. A way round worth trying later: an invisible flat floor plate
  over a sloped tile, so the floor trace finds a flat floor and the step runs (units would stand a little above the
  slope).
- The way round works: in [EXP-32](experiments/EXP-32-invisible-floor.md) run 1 soldiers on invisible floors over the
  ramp stood on a flat floor and got cover (with F-82 as a side effect).

### F-82: An invisible floor gave the tile below it half cover, like a step
**Verified** (10 November 2026, [EXP-32](experiments/EXP-32-invisible-floor.md) run 2: with the fix the tile below a
floor got no cover from it, and soldiers on the floors kept their cover). Found in
[EXP-32](experiments/EXP-32-invisible-floor.md) run 1: invisible floors over CSmallScout_Farm's ramp worked, but the
tile downhill of a floor got half cover from it.
- Cause (native code, medium confidence; [native code notes](native-code-notes.md), "Where a tile's floor and cover
  are looked for"): the tile rebuild gives a flat floor tile cover where a sideways trace from 52 over its floor, 124
  units long, hits an actor with the cover interface that isn't ignored for cover, and half cover when that actor's top
  is a valid destination. A floor plate is both.
- No height avoids it there. The floor trace is one line through the tile's centre, so a plate is the tile's floor
  only with its top over the ground at the centre. The ramp rises about 50 units a tile, so even the lowest plate
  that works stands about 50 over the floor of the tile below, in that trace's path (52 over). A smaller plate wouldn't
  help either: the trace reaches past the plate tile's centre, which the plate must cover.
- Fix: a floor's actors save `bIgnoreForCover` True, as the game's own hidden ladder helpers do. The cover trace skips
  such an actor; the floor trace and the occupancy test don't read the flag.
- Checked in the game in EXP-32 run 2 (above).

### F-83: An invisible floor snapped 1 unit over the drawn ground wasn't found: the game traces the collision
**Verified** (10 November 2026, [EXP-32](experiments/EXP-32-invisible-floor.md) run 3: floors the editor fitted 1 unit
over the collision were found, and soldiers on them got cover; offline: `test_collision`, `check_cover` in the
browser smoke test). Found in
[EXP-32](experiments/EXP-32-invisible-floor.md) run 2: three floors the editor had put 1 unit over
CSmallScout_Farm's ramp gave no cover; raised a few units by hand, they did.
- Cause: the floor trace meets a static mesh's simple collision (its BodySetup's convex hulls and boxes) when the mesh
  uses simple line collision, as cooked meshes do unless they save `UseSimpleLineCollision` False ([native code
  notes](native-code-notes.md), "Simple or per-triangle collision"). The ramp (`TornEarth.Meshes.SmallscoutRamps`) has
  ten hulls, and where the drawn ramp dips they stand over it: at the floors' tile centres the hulls' top is at 86.15,
  49.64 and 86.15 against the drawn 80.9, 48.0 and 83.6. A floor 1 unit over the drawn ramp was inside the hull, so the
  trace met the hull (a slope of normal z 0.935, under 0.9848: a sloped tile, no cover, F-81). The floors raised by hand
  stood 1.1, 4.5 and 2.2 over the hulls, and all three worked.
- Fix: the editor reads the ground of an invisible floor from the game's collision: the server serves each mesh's
  line-check collision from the map's package (`GET /maps/<id>/collision.json`, `tools/viewer/collision.py`), and the
  page measures against it, one solid at a time, the way the floor trace takes it (a top looking up more than 0.7; a
  line starting inside a solid gets the solid's top). Placing a floor, its readout and Fit to ground all use it.
- Box elements' matrices are four planes saved W first, like every Plane in these packages; read in the usual order,
  the farm's backdrop boxes stood on end (found by the smoke test, fixed before use).
- Checked in the game in EXP-32 run 3 (above).

### F-84: A copy of `XComEW.exe` under the launcher's name quits when Steam's stub starts it; a stand-in launcher works
**Verified** (11 November 2026, the lab copy; no EXP file, the runs are below).
- What: the usual advice for skipping the launcher (keep `XEW\Binaries\Win32\XCOMLauncher.exe` aside and put a copy
  of `XComEW.exe` there under its name) did not work here. Started by the game's Steam stub
  (`Binaries\Win32\XComGame.exe`, which runs `XCOMLauncher.exe <the arguments>`), the copy ended within 200 ms, exit
  code 1 and no `Launch.log`: twice through Steam (`steam://rungameid/200510`) and once with the stub started by
  hand.
- The same file started by hand (`SteamAppId` and `SteamGameId` set to 200510) reached the main menu, with and
  without `-FROMLAUNCHER`, from its own folder, the game's root and `Binaries\Win32`. So neither the name, the
  arguments nor the folder alone ends it; what the stub does differently wasn't found. Without the two variables a
  start by hand logs up to the memory line and ends (`appRequestExit(1)`).
- It is reported to work on other machines (a user's Play in game went straight into the game with it). There the
  game runs as `XCOMLauncher.exe`, a name the editor's `installs.game_running` didn't look for: it would not see
  the game running or closing (F-73's config put back too early, installs allowed while it runs; KB-7).
  **Handled since 28 November 2026:** `tools/viewer/procs.py` (`game_running`, `game_running_elsewhere`, the one
  home of the question) tells the game by its image: `XComEW.exe`, or a copy of the `XComEW.exe` beside it under
  another name (the same size and first 64 KB). A launcher, the real one (1.2 MB) or the stand-in (4.6 KB), is no
  copy of the game's 27.8 MB, so it never counts. The renamed copy is seen for an install under any exe name in its
  `XEW\Binaries\Win32`, and for another install as `XCOMLauncher.exe`. Checked on made-up folders and a mocked
  process table (`test_install_recovery.py`); not seen with a real renamed copy here, where it quits.
- Fix here: a stand-in launcher, `tools/lab/XComLauncherSkip.cs` (4.6 KB, built with `csc`), that starts the
  `XComEW.exe` beside it with `-FROMLAUNCHER` and its own arguments, as the real launcher does after the click, with
  no `-LANGUAGE=`. Through Steam in the lab copy: stub, stand-in, `XComEW.exe -FROMLAUNCHER -nostartupmovies
  -nohomedir -forcelogflush`, `LoadMap: XComShell`, `Initial startup: 3.14s`, closed normally (exit 0). The game runs
  as `XComEW.exe`, so nothing in the tools changes.
- In place in the lab copy and the LWR install, the real launcher kept beside it as `XCOMLauncher_backup.exe`. Undo:
  delete the stand-in and rename the backup back; Steam's file check also restores the launcher.
- **Play in game through the stand-in stopped at the main menu** (a play of farm+ by hand, 11 November 02:04, the
  lab copy). Steam's stub hands each argument on in quotes, the stand-in passed its command line on as it came, and
  the game reads a quoted `-EXEC` with the closing quote in the file's name. `Launch.log`: `Command line:
  -FROMLAUNCHER "-EXEC=XComMapWorkshop-play.txt" -nostartupmovies -nohomedir -forcelogflush`, then `ExecWarning:
  Can't find file '..\..\Binaries\XComMapWorkshop-play.txt"'`. So the play's commands never ran. Fixed: the stand-in
  hands the arguments on without their quotes (one with a space in it keeps them), as the real launcher must, since
  EXP-29's plays through it worked. Checked offline only, with a dummy `XComEW.exe` that writes its command line:
  `-FROMLAUNCHER -EXEC=XComMapWorkshop-play.txt -nostartupmovies -nohomedir "-LOG=my file.log"`. Rebuilt and put in
  both installs. Not played yet.
- The same play showed the game in a borderless window 2560 by 1317 on a 2560 by 1440 screen, the desktop showing
  under it: the lab copy's `XComEngine.ini` (saved 00:42 that night, during the launcher runs) had `ResY=1317`; six
  of its logs that night start at that height. What saved it wasn't found. Set back to 1440 by hand (a copy of the
  file from before beside it, `XComEngine.ini.before-resy-fix`).
- Not tried: the LWR
  install itself (same files, parked), a language other than the game's own setting. The LWR install now differs from
  the 3 November baseline manifest in these two files (`steam_launch_test.ps1`'s last report will say so).

### F-105: Which record a battle gets, and what a console `open` leaves out
**Open** (14 November 2026: read from the exe copy and the scripts for the
mission types plan, not seen in a run;
[native-code-notes.md](native-code-notes.md) "The map's record" has the addresses). A reference fact, not a defect.
- **One stored record.** `GetCurrentMapMetaData` returns the record the game has stored whenever that has a
  display name. A campaign stores it when it builds the travel line (`GetMapCommandLine`, which finds the record
  by display name); a loaded save stores it by its saved display name.
- **With nothing stored** (a console `open <Map>` from the start screen: F-72), it takes the first record in the
  file whose `Name` is the map, without looking at mission type or rotation, and stores that. No URL option picks
  a record. So a map with several records (41 of LWR's) plays its first on this path, and the others can't be
  reached without a change to the file.
- **Nothing clears the stored record** when another map opens: a second console `open` in the same game keeps the
  first battle's record.
- **Streams by display name.** The script then adds the streams with
  `AddStreamingMaps(GetCurrentMapMetaData().DisplayName)`, which looks the record up again by display name and takes
  the first match. Two records with one display name stream the first one's packages.
- **Content options.** The campaign's line is `open|servertravel <Name>?game=XComGame.XComTacticalGame`, then
  `?LoadingFromStrategy=1` or `?LoadingFromShell=1`, `?Meld=1` (when the description's
  `ShouldSpawnMeldCanisters` says so), `?CapturePoints=1` (data recovery), `?RadarArrays=1` (data recovery and
  covert extraction) and `?StreamingMap<n>=` for each stream. The map's loader adds the packages `XComContent.ini`
  lists for Meld, capture points and radar arrays only when the option is there. `?StreamingMap<n>=` preloads on
  a seamless travel and adds levels only on a save's load. Play in game's `open <Map>` carries none of these.
- Used by: the mission types plan (which record a play installs, the options on its `open` line).

### F-115: A squad written into the profile is taken as written; its body comes from its armour, and LWR keeps some charges in perk entries
**Verified** (16 November 2026: read from the decompiled scripts and LWR's tactical mutator; played in EXP-64 runs 1
to 4 on LWR, every check passed). The test squad's records (test squad plan, Q0); [test-squad-records.md](test-squad-records.md) has the detail.
- **Taken as written:** `XGPlayer.LoadSquad` sets each record's character and soldier as they are, its `aStats` the
  base stats; armour, weapon and item bonuses are added by the battle each turn, so a record holds none of them.
  `aAbilities` and `aProperties` are counts of the config row's entries, zeros included (`BuildCharacter`).
- **The body from the armour:** `MapSoldierToPawn` maps a fixed list of armours, chassis and MEC suits to pawns; any
  other armour spawns nothing, and the unit is missing without an error. A MEC is the soldier character with the MEC
  class in a MEC suit; a SHIV the tank character in a chassis, carrying its first large item only.
- **The loadout:** a soldier equips two large items; the pistol's place takes any item (the heavy's machine gun); the
  fourth small item and on go to a five-item backpack; an armour with the grapple property gives the grapple itself.
- **LWR's charges:** a battle scanner's charges come from `aUpgrades[8] >> 1` and a smoke grenade's one from
  `aUpgrades[44] >> 1`, not from the item; a MEC's frag grenades and medikits are set to none. Without the entries the
  item is carried with no charges and its ability is hidden.
- **Size:** units past the sixth land one tile behind a landing point (point `I % 6`), snapped to the nearest valid
  place; there is no cap in the scripts.
- **Class record:** `kSoldier.kClass.eType` is the HUD's class label and LWR's class; plays before the panel left it
  empty (a rookie's).
- **The old squad's gear is LWR's Gauss tier:** the item numbers EXP-29 run 6 took for the basic weapons (rifle 3,
  machine gun 5, sniper rifle 6, rocket launcher 7) are `eItem_AssaultRifle`, `eItem_LMG`, `eItem_SniperRifle` and
  `eItem_RocketLauncher`, which LWR's localisation names Gauss Assault Rifle, Gauss Autorifle, Gauss Long Rifle and
  Recoilless Launcher, and its `DefaultGameCore.ini` costs with elerium and alloys; LWR's starting rifle is
  `eItem_ExaltAssaultRifle` (cost row `iCash=-1`, not built). The default squad keeps the old six as they were; the
  panel shows their gear by the install's names.
- Fix: the test squad (squadrecords.py) writes each unit this way, checks its armour against the list, writes the
  charge entries for scanners and smoke grenades, the class record, and warns about what the game drops (a SHIV's
  other guns and items, a soldier's third large item, a MEC's grenades). Played in EXP-64 runs 1 to 4: every check
  passed.


## Buildings and the cutaway (prefabs and buildings plan)

Read offline for prefab-library-plan.md, stage B0, on 11 November 2026: from the install's
152 map packages with [audit_buildings.py](../tools/upk/audit_buildings.py), from the exe copy and from the
decompiled scripts. Reference facts for a building the Build makes from nothing; none has been seen in a run yet.

### F-86: How the game's maps save a building
**Open** (11 November 2026: the survey; EXP-44 is to show a building made to this pattern cuts away).
- **568 building volumes** in 108 packages; every base map has at least two, except `CB2_MP_Blank` and `Command1`.
  405 have floors: 11 with one, 317 with two, 60 with three, 16 with four, one with six. The 163 without are the
  dropship's volumes and volumes tagged `Group0` to `Group2` or `deleteme` (LWR's randomiser).
- **Two floors is a one-storey building**: the inside and the roof. Floors stack without a gap (391 of 471 pairs)
  and are most often 192 high (449 of 1,158 floor volumes; then 176, 240, 384, 256).
- **A floor has one floor volume as a rule** (708 of 895 floors) and up to nine. 28 floors have none.
- **Nothing is turned or scaled**: no building or floor volume has a rotation or a `DrawScale3D`.
- **Saved on a building**: its brush, `Floors`, and for some `ExternalMeshGroups` (212) and
  `VisGroupIdxToHideWhenOccluding` (182). **On a floor**: `FloorVolumes`, `m_aCachedActors` (808 of 895), and for
  some `m_aCachedEmitters` (133 floors, 684 emitters) and external mesh group names (213). A floor's centre and
  extent are never saved; the game works them out when the battle starts.
- **A floor volume's `FloorNumber`** is its floor's index plus one, in all 1,174.
- **Listed pieces by class**: `XComDestructibleActor` 18,595, `XComLevelActor` 11,551, the fracturing classes 2,538,
  doors and other interactive pieces 451, ladders 365, collectibles 280, physics props 196. **No `StaticMeshActor`
  is listed** (11,856 of them): the class has no floor component.
- **No piece saves a floor component of its own** (117 odd ones do): it comes from the class's defaults at load, so
  a piece that never stood in a building has one.
- **`XComStairVolume` is placed in no map.** `XComCursorVolume`: 2,365 in 95 maps, floors 1 to 6, 1,848 of them 192
  high, none turned; 22 maps have exactly four (one for each storey over the whole map), 90 are marked
  `m_bTreatAsStair`.
- **The tile grid is 768 high** in 62 of 96 maps, and up to 1,152.

### F-87: Which floors list a piece, and which pieces cut down: the game editor's rule
**Open** (11 November 2026: read from the exe copy, `RebuildCachedActors` `0x7DCA60` with `0x86C320`, `0x9D3550`
and `0x78AEB0`, and checked against the maps; EXP-44 and EXP-45 are to show listings made by it cut away).
- **Listed on a floor**: a piece that touches one of the floor's volumes and whose bottom is more than 20 units
  under that volume's top (the constant at `0x187D38C`). Only `XComLevelActor`, `XComFracLevelActor` and `KAsset`
  and their subclasses, of the volume's own level.
- **With `bCutoutMask`** on its main mesh component, a piece that counts for several floors is then taken off all
  but the lowest, and its `CutdownFloor` there is the index of the highest. Without the mask it stays listed on
  each, with no `CutdownFloor`.
- **What that does in play** ([building-cutaway.md](native/building-cutaway.md)): while floor `k` is shown, a piece
  listed at or under `k` with a `CutdownFloor` over `k` is cut down at the top of floor `k`. So a ground-floor wall
  that reaches the roof floor (`CutdownFloor` 1) is trimmed while the ground floor is shown and whole once the roof
  is shown too.
- **The maps agree in structure**: every one of the 4,327 entries with a `CutdownFloor` is a masked piece listed on
  one floor of its building, the `CutdownFloor` 1 to 3 over the floor's index (3,546, 673 and 108). Of 11,772
  masked pieces 97 are listed on two floors; of 22,703 without the mask 2,280 are on two to four.
- **And nearly in geometry**: with each piece's box taken from its mesh's vertices, the rule gives the saved listing
  for 29,222 of 33,828 (86%), and for 30,214 (89%) when a box within 2 units of a volume counts as touching. The
  game goes by the piece's collision, which is a little larger than its mesh; the rest are near misses of that kind,
  listings tuned by hand (a volume's inclusion and exclusion lists) and listings baked before a later edit.
- **`bCutoutMask` follows the mesh**: of 3,494 meshes among the listed pieces, 1,113 always have it, 2,089 never and
  292 both; taking each mesh's majority gets 32,312 of 33,976 pieces right (95%). It is saved on the placed
  component, so a piece taken from outside any building usually lacks it.
- For the Build: `audit_buildings.touched` and `listing` are this rule
  ([test_audit_buildings.py](../tools/upk/tests/test_audit_buildings.py)). F-104 adds the hand-made lists and the
  collide flag, and has the survey of 14 November.

### F-104: A UFO's roof stayed on its ground floor in a prefab: the maps' hand-made floor lists, and the collide flag
**Fixed** (14 November 2026: the Small Landed UFO prefab; read offline from the install's maps with
[audit_floor_rule.py](../tools/upk/audit_floor_rule.py); not seen in a run yet).
- What: the Small Landed UFO prefab (LSmallScout_River's UFO and its building) showed its roof with floor 1 shown, in
  the editor, and the Build would have listed it the same way: the hull `SSRoof` (`XComLevelActor_90`) and seven other
  roof pieces were on floors 1 and 2, so floor 1 never hid them.
- Cause, in two parts:
  - **The map tunes its UFO by hand.** LSmallScout_River's floor 1 volume has an exclusion list
    (`m_aExclusionActors`) naming exactly those eight pieces, and its floor 2 volume an inclusion list
    (`m_aInclusionActors`) naming the same eight. By F-87's rule alone the hull (drawn box z 236 to 524) counts for
    floor 1 too (top 374); the lists take it off. Such lists are common: 3,862 inclusions on 429 floor volumes and
    2,581 exclusions on 282, in 86 of the install's 153 packages.
  - **The editor and the Build carried a map's saved listing only for boxes exactly as the map had them** (moved by
    the piece's move, within half a unit). The prefab's building had been edited (36 lower, the roof floor 72 units
    taller), so its pieces went by the rule alone, without the lists.
- Fix: the source building is found by overlap now (the source's floors carried by the piece's move, each paired with
  the project floor it overlaps most, `sourceFloorMatch` in [floors.js](../tools/viewer/web/floors.js) and
  `source_floor_match` in [compiler.py](../tools/editor/compiler.py)), and each piece keeps what its map saved where
  the rule gives the same with the source's boxes as with the edited ones (the map buildings' `carriedListing` and
  `buildings.carried`). Built offline, the prefab's test stage lists the eight roof pieces on floor 2 only.
- **The rule also listed pieces that collide with nothing.** The game lists the actors in a floor volume's `Touching`
  list, and only an actor that collides touches one. Over the install (pieces of a listed class within 64 units of a
  building's floor volumes, the lists applied), the rule as it was gets 96.0% of the 33,976 listed pieces right and
  65.3% of the 7,672 unlisted ones; skipping the pieces that don't collide (`bCollideActors`, `CollideActors`) gives
  96.0% and 82.7%. The Build's `buildings.rule` skips them now; the editor does where an export says
  `collides: false` (exports and pieces made from 14 November on; older caches keep the old answer).
- Tried and dropped: the mesh's collision instead of its drawn box (simple hulls, their box, each hull, triangles):
  no better once the collide flag is in (95.1% and 82.3%); more slack across or none up and down: worse.
- Left: 1,316 unlisted pieces the rule still lists, 73% of them archetype placements whose collision settings live in
  another package the reader can't follow (34% among listed pieces), the rest likely listings saved before a later
  edit; and about 1,400 listed pieces it gets wrong, near misses of a few units and walls touching the next floor's
  bottom.

### F-88: What a building's and a cursor volume's flags do
**Open** (11 November 2026: read from the decompiled scripts; none tried in a run).
- **`IsUfo`** (29 buildings) is read only by the aliens' layout (`XGLayout`): the building's rectangle is marked as
  the UFO's, shrunk to 70% for three UFO types, and pods can be asked whether they are behind the UFO. It plays no
  part in the cutaway. A UFO hull cuts away as any building does.
- **`m_bIsInternalBuilding`** (2 buildings) marks a building inside another: a unit in both counts as in the inner
  one (`XComPawnIndoorOutdoorInfo.CheckForFloorVolumeEvents`).
- **`IsDropShip`** (2) marks the extraction volume; **`IsInside`** tells a spawn point it is indoors
  (`XComSpawnPoint.IsInside`); **`m_bAllowBuildingReveal`** off (15) stops `ShowFloor` altogether.
- **The cursor's floors** come from the cursor volumes alone (`XCom3DCursorForCursorVolumes`): its top floor is the
  highest `m_iFloorNumber` of any cursor volume in the map, and going up or down a floor looks only at the cursor
  volumes over the cursor's place. A map with no cursor volume gives the cursor one floor (`CB2_MP_Blank` has
  none). **`m_bTreatAsStair`** makes the cursor keep to the volume's floor as it leaves the volume by its top.
- **Stairs** are pieces and need no volume. The tile data has a ramp direction for each tile
  ([native-code-notes.md](native-code-notes.md)); how the rebuild sets it for a copied stair has not been read, and
  is left to EXP-45.

### F-89: Saving does not work in a battle started without a campaign (Play in game)
**Fixed offline, for plays with saving on** (EXP-43 runs 1 and 1b, 11 November 2026; the cause read on 15 November
and confirmed by [EXP-56](experiments/EXP-56-save-after-login.md) run 1 the same day: the same battle opened again
from the title screen, after its login, saved and loaded. The same day the editor got an **Enable saving** checkbox:
with it on, the game starts at its main menu and F5 there opens the battle. To play in
[EXP-57](experiments/EXP-57-enable-saving.md). A play with it off still can't be saved; most test plays don't need
to. The way not taken, a play that logs in by itself, is play-login-plan.md).
- **The fix** (play.py, gamelaunch.py, installs.py): a play with saving on starts the game with
  `XComMapWorkshop-start.txt` instead of the play's commands file. Its one line, `setbind F5 exec
  XComMapWorkshop-play.txt`, binds the key at once (`Engine.Input.SetBind`, read from the game's `Engine.upk`) and
  saves it to `XComInput.ini`; nothing is opened, so the game stays at its main menu and logs in there. F5 then runs
  the play's commands (its `set` lines and the battle's `open`). The play keeps `XComInput.ini` and `profile.bin`
  aside with `XComContent.ini` and puts them back once the game has closed: the logged-in game writes its profile,
  the play's test squad in it (the lab copy's `profile.bin` was rewritten at 11:58:14 in EXP-56 run 1). Long War's
  EXALT missions always have it on (F-109).
- What: in a battle started straight on a map (F-72's way, the editor's Play in game), Save shows the "saving"
  notice coming and going without end. The save file is written (the log shows both checkpoints copied and
  `General Checkpoint Async Work Finished`). Loading it from the load menu hangs the game, with nothing logged.
- On any map: the game's blank map `CB2_MP_Blank` (run 1) and URB_Bar's original layout (run 1b) alike.
- Not something a change broke: of the 38 logs the lab copy keeps of a start with `-EXEC` (8 to 11 November), only
  these two runs hold a save or a load. Every earlier save, EXP-37 to EXP-42's on 11 November among them, was in a
  campaign (a start without `-EXEC`, the map loaded with `LoadingFromStrategy=1`), and those save and load.
- ~~Likely cause: the battle has no campaign behind it (`m_bLoadingFromShell`).~~ Not that (15 November):
- **Cause (read, to confirm).** The game never logs in. On PC the start screen does it by itself: `UIShell.OnInit`
  sets a 0.1-second timer for `DelayedLogin`, which calls `XComOnlineEventMgr.BeginShellLogin(0)`; an ordinary start
  logs it about half a second after the start screen loads ("Using cached profile data instead of reading",
  "Obtained steam user stats"). A play's `open` line runs from `-EXEC` 0.1 seconds after the start screen loads,
  before its interface is up, so the login never happens. The login:
  - hands the Steam content interface the event manager's callbacks (`InitializeDelegates`: a save written, read,
    deleted, the save list read; kept in `OnlineSubsystemCommonImpl.ContentCache[0]`). Without them a save is written
    with nobody told when it ends: `OnWriteSaveGameDataComplete` never runs, so `CheckpointIsWritingToDisk` never
    clears and "SAVING..." stays; a load waits for `OnReadSaveGameDataComplete`, which never comes;
  - selects the storage device (`bHasStorageDevice`; `HasValidLoginAndStorage`, which the autosave manager's
    `SavingEnabled` asks);
  - reads the save list (the slot numbers). Without it a save goes to slot 1 whatever saves there are: EXP-53's
    EXALT runs wrote the lab copy's `save1` (when the game closed), beside saves 8 to 20.
  - A test battle left for the main menu does get the login (12 November's run on the prefab stage logs it).
  - EXP-56 starts the same battle after a login, by hand (`exec XComMapWorkshop-play.txt` from the main menu); if it
    saves and loads, a play has to open the battle after the login (its "If it passes" lists the ways).
- Before the fix: a run that needed a save and a reload was played from the lab's campaign test slot
  (`lab_install.py install`), not with Play in game.
- **The save a play leaves is broken** (EXP-56's try at 11:32, 15 November). A test battle was left for the main
  menu (the login ran) and loaded from there the Slaughterhouse save the 10:45 play had left (moved to save999 by
  the editor): the map started loading and the game crashed 5 seconds in. The dump (`unreal-v8917-2026.11.15-11.32.33.dmp`)
  is a divide by zero (0xC0000094) at 0x4AB9DE in the exe copy's addresses (the game ran at base 0x5A0000), in the
  compressed-data reader: after the package tag 0x9E2A83C1 it divides by the chunk size it read, and it read 0. The
  file is 670 copies of the 1 KB save header and then the checkpoint data; a whole save (save9, save20) has its data
  at byte 1024. So the stuck write rewrites the header about once a frame (670 in the 11 seconds that play sat at
  "SAVING...") and writes the data only as the game closes. Every save a play leaves is like that while this stands.
- A play's save never keeps a campaign's slot (15 November): before a play the editor copies the
  game's save1 to save9 aside (both save folders: the install's `XEW\XComGame\SaveData` and Documents'), and once the
  game has closed it takes any save in a low slot that changed and is a play's (game 0, its map opened with
  `LoadingFromShell=1`) out of the slot and puts back the copy it replaced ([playsaves.py](../tools/viewer/playsaves.py),
  `installs.keep_saves`/`restore_saves`, run by the play's watch, the next play and Remove from game). A broken one
  (no package tag at byte 1024) is set aside out of the game's folder, in the install's `XCOM Map Workshop\broken
  saves`, so the load list can't offer it; a whole one (none yet) goes to the play range, save999 down to save900. A
  play's save left from before is sorted the same way at the next play. (The first version, earlier on 15 November,
  moved every play save to save999 down, which put the broken one in the load list: the crash above.)
  - How the game names a new save: the highest number in its save list plus one (`GetNewSaveFileName` is behind the
    copy protection, 0xB6EAD0, so seen, not read). EXP-56 run 1's save after the login was save21, with save20 the
    highest and save1 and save6 free; a play without the login has an empty list and writes save1. So a play that has
    logged in never writes over a campaign's save, and a whole play save moved to save999 would make the campaign's
    next save save1000. So a whole play save now stays where the game wrote it; only one written over a save copied
    before the play (saved over it from the menu) moves to the slot after the highest, and that save goes back.
- 11 November 2026: saving in a single-map test run need not be supported for now.
- 15 November 2026: Long War's EXALT missions save and reload as they start, so on this path they wait for good
  (F-109); fixing this would make them playable. The lab copy's `SaveData\save1` from those runs was last written
  when the game closed, not when the battle saved: the write starts (the "SAVING..." notice is shown once Steam's
  content interface takes it) and only ends at exit.

### F-90: On `CB2_MP_Blank` the squad starts on one tile and LWR places no pods
**Open** (EXP-43 run 1, 11 November 2026: seen in the run and in its log).
- What: all six soldiers start on the same tile, and the aliens are the map's own single pod.
- Cause: the map has no spawn points the squad's loader takes. The log has `FindSpawnGroup: Looking for spawn
  points with tag: None` and `Accessed None 'kSpawn'` in `XGPlayer.LoadSquad`; LWR's pod mutator then finds no
  player start, no random locations, and skips (F-85), leaving the map's `XComAlienPod` to play. The map's 12
  `XComSpawnPoint`s are a multiplayer map's.
- Cause confirmed offline: the 12 points take `UnitType` `MPTeamOne` and `MPTeamTwo` from their archetypes (the
  multiplayer landing prefabs); a soldier point has the class's own.
- Fixed in the Build (`tools/bake/shell.py`): a map with no soldier points gets URB_Bar's six, set on the
  multiplayer team-one points. EXP-43 run 2 showed the squad spread out.
- LWR's pods and Meld still don't come (run 2: two sectoids, no Meld). Its mutator finds the soldier points now,
  but keeps only map sections at least 29 tiles from the squad's centre, and a 36 by 36 grid with the squad near
  the middle has none (`Not enough sections left: 0`). On the same map made 54 by 54 tiles (EXP-43 run 3) its pods
  and Meld came, in the new area too.

### F-96: How the game picks the squad's landing (plain Enemy Within)
**Open** (13 November 2026: read from the exe copy and the packages, not seen in a run; [clear-map-p0-2026-11-13.md](evidence/clear-map-p0-2026-11-13.md)
read 1, [clear-audit-2026-11-13.json](evidence/clear-audit-2026-11-13.json)). A reference fact, not a defect.
- **The candidates** (`FindSpawnGroup` `0x465D00`, `GetSpawnGroupIndex` `0xB26F00`): the soldier and tank points
  (`GetUnitType` 0 or 1) in the archetype-to-instance maps of the level's `PrefabInstance`s, leaving out templates
  named `Doorway`. Each point is keyed by its `Tag`.
  - Only when no prefab instance holds one does every soldier point of the level count. This is how LWR's spawned
    points are found.
- **The pick**:
  - the group is the distinct tags, sorted by their text, at index `play count % count`;
  - `?SpawnGroup=Group<N>` picks the tag `Group<N>` if a group has it;
  - the index (or N) is also the Meld points' `m_iSpawnGroup` and the intro's `GroupNumber`.
- **The install** (97 base maps): the three-landing maps (22) tag them `Group0` to `Group2`, the two-landing ones (8)
  `Group0` and `Group1`; every one-landing map has a single tag. The cooked maps keep the prefab instances and
  their maps.
- **Seen** (EXP-106, LWR v3, a map with no lines): `?SpawnGroup=Group1` put the squad on the Farm's Group1 points;
  on the Farm with Group1 taken out it fell back to Group0, and the intro's landed ship still flew to group 1's
  place. So the option's number is the intro's group whether or not a group has that tag.
- **So**: a landing can be removed by taking its prefab instance (and its actors) out of the level. The groups after
  it then shift down an index, and their Meld and intro with them, unless their tags are renamed back into
  order. A landing can be added only with a cloned prefab instance as well as the ten actors, under a new tag.

### F-97: The dropship intro flies to a fixed place for each map and group
**Open** (13 November 2026: read from `CIN_DropshipIntros` and the script, not seen in a run; [clear-map-p0-2026-11-13.md](evidence/clear-map-p0-2026-11-13.md)
read 2). A reference fact, not a defect.
- **The rig.** The intro's whole rig (dropship, cameras, soldier stand-ins) is based on `SkeletalMeshActor_6`. A Set
  Location with a saved `LocationValue` and `RotationValue` puts it there.
  - The action is chosen by the map's name (52 maps), and on 29 multi-landing maps then by `GroupNumber` (0, 1, 2).
  - URB_Bar: (560, -2683, 0), yaw 191.
- **Not the landing.** The places are hand-set at the map's grounded Skyrangers: 99 of 139 within a tile, the Farm's
  exactly, Bar's 287 units ahead. They are not the landing's `PointInSpace`, player start or soldier points.
- **At the end** the soldiers are put back at their spawn points.
- **So**: a moved landing lands the squad at the new place, but the flight plays at the old one unless the variant's
  intro copy gets new values (a same-size write). Under LWR the intro always uses group 0's place. (Corrected by
  F-356: the group is the map's play count's, 0 in a test play; in a campaign it varies, whichever line Long War
  lands at.)

### F-113: Cover blocks smaller than a tile do what the tile rebuild makes of them
**Verified** (15 November 2026, [EXP-59](experiments/EXP-59-small-cover-blocks.md) run 1: block B held as a
wall). Not a fault: what the editor's handles (any size in units,
cover-block-handles-plan.md) rely on.
- **What the game does.** Read in [native/cover-build.md](native/cover-build.md): a tile is occupied when its box (48
  each way, 28 to 92 over its level's bottom) meets a piece at least 4 units through, fully occupied (no floor)
  when the middle 40 x 40 from 60 to 92 does too; crossing to a neighbour is blocked by a sweep 64 over the floor
  toward its centre, with no thickness rule; cover is swept 44 to 60 over the floor along the lines through tile
  centres.
- **Played.** Six hidden high blocks on the Bar's pavement: whole tile, half a tile in a tile's middle, an 8-unit
  wall on a tile edge (it held as a wall: units on both sides, no crossing), a 24-unit block in a corner, a block 40
  high, and a 2-unit wall on an edge. It all works. Discord S8 (an invisible cover wall) needs no new
  piece: a thin block on a tile edge.
- **The editor.** The panel's words (app.js `coverTiles`, `coverGameWords`) and the Build's `cover-thin` and
  `cover-short` warnings follow the rules above.
- **Open: sight.** A soldier could see and shoot across the 8-unit wall. Most likely by leaning round its ends (it
  is one tile long); whether a hidden high block stops sight at eye level hasn't been checked. EXP-59's notes give a
  check that tells the two apart.

### F-112: A test play of an EXALT mission had Sectoids, not EXALT
**Verified fixed** (15 November 2026: found in [EXP-57](experiments/EXP-57-enable-saving.md) run 2, a play by hand
of a data recovery: no EXALT, every alien a Sectoid; the cause read from the game's scripts; the fix
played in run 4 at 14:32, confirmed). A fault of the editor.
- **Cause.** A battle started without a campaign gets its pods from `XGBattleDesc.GenerateAliens`: four pods (five on a
  terror site) of the profile's `m_eAlienType`, which every play set to `eChar_Sectoid` (`gamelaunch.ALIENS`). The
  campaign gives an EXALT mission EXALT pods; a play gave it Sectoids.
- **Fix.** The same function makes EXALT pods for an EXALT type (`XGGameData.IsExaltCharacterType`, types 24 to 31):
  the leader, one of the same and a sniper or heavy (`GetSupportAlien`'s alternative: a coin toss made once, so all
  the battle's pods get the same one). A play of data recovery, covert
  extraction or the EXALT raid now sets `eChar_ExaltOperative` (`missions.EXALT_KINDS`, `EXALT_ALIENS`;
  `play_setup`'s `aliens`, passed to `gamelaunch.play_text`). Long War doesn't rewrite pods in battle (its mutator
  reads a mission's pods on the strategy side only), so the game's own set-up stands. EXP-57 run 4 plays it.
- **Seen in run 4.** EXALT's units, weapons and looks loaded when first needed (the play has JIT loading on), and
  the reloaded battle had four pods of two operatives and a heavy, 12 EXALT soldiers. One Sectoid and one
  Chryssalid are listed outside the pods and weren't seen (every play's battle lists one Chryssalid: units the game
  keeps aside [inferred]). Long War's save and reload went through and the battle played.

### F-110: A test battle has no mission commander: no Outsider in a UFO, no Sectoid Commander in an alien base
**Accepted** (15 November 2026: EXP-53 runs 5 and 7, plays by hand of `CSmallScout_Quagmire`'s crashed UFO and
`AlienBase01`; the cause read from the game's and LWR's scripts). A limit of the test's aliens (the mission types plan,
decision 2), not a fault of the editor.
- **Seen.** The crashed small scout played well, but no command pod (the Outsider) stood in the UFO. The alien base
  played well, without its Sectoid Commander.
- **Cause.** `XComAlienPodManager` puts a commander in a pod only when the battle's description names one
  (`m_kAlienInfo.iMissionCommander`), and the campaign's alien squad is what names it. A battle started from the
  console has the test's pods (Sectoids, with Chryssalids for variety) and no commander. LWR's pod mutator still
  does its part: it found the UFO's building volume and picked a commander spawn point inside it ("found good random
  Commander spawn point"); on the alien base it kept the map's own.
- **So** a UFO building made in the editor can't be checked for its commander pod with Play in game (EXP-54's crashed
  UFO run looks at the spawn point in the log instead). The play window says no commander comes (`COMMANDER_NOTE`).
  Giving a test battle a commander (`set XGBattleDesc m_kAlienInfo ...`, as O-3's lines) is untried.

### F-109: EXALT missions started from the editor stop at "Mission Briefing: Please Wait" under Long War
**Fixed: data recovery played** ([EXP-57](experiments/EXP-57-enable-saving.md) run 2, 15 November 12:43: with saving
on, F5 at the main menu opened the battle and Long War's save and reload went through; covert extraction and the EXALT
raid take the same path, not played. Their plays have saving on since the evening of 15 November, F-89.
Seen 15 November 2026: EXP-53 runs 2, 3 and 7, plays by hand of `URB_PoliceStation`'s data recovery,
`URB_LiquorStore`'s covert extraction and `EWI_ExaltHQAssault`; read from their `Launch.log`s and LWR's
`LWRebalance.u`, decompiled from a copy).
- **Seen.** Each battle loads, the squad, the pods and the covert operative ("Debug McGee") spawn, the briefing's
  narration plays, and then the screen keeps "Mission Briefing: Please Wait" and "SAVING..." until the game is
  closed. The log stops after `--- SAVING CHECKPOINT ---` and `General Checkpoint Async Work Finished`. The other
  kinds played that day write no checkpoint at the start.
- **Cause.** Long War saves and reloads every EXALT battle as it starts. `RebalanceMutator.PostLevelLoaded` sets a
  timer for `ReloadExaltMission` on a battle not loaded from a save. Its `ReloadMissionState` shows LWR's string 173
  ("Mission Briefing: Please Wait", kept in `UICredits`' `m_arrCredits`), saves to the next autosave slot, waits
  until the checkpoint is serialised and written to disk, waits out the narration, and loads that save. After the
  load (`PostLoadSaveGame`) it runs its pre-mission setup and deletes the save. A battle started without a campaign
  never finishes writing a save (F-89), so the state waits for good.
- **Not a way round** (read again 15 November, as a way to skip the save on EXALT maps):
  - Starting the battle as if loaded from a save (`bJustLoadedFromSaveGame` on the mutator) would skip the reload
    (`OnMapLoaded` then runs the turn-1 setup instead), but a play can't set it. A play's `set` lines run at the start
    screen, where the mutator loader loads no mutators (`XComMutatorLoader.GameInfoInitGame` loads them only for a
    battle or HQ), so Long War's class isn't in memory yet. `set` only finds objects already loaded (a find by name,
    no load: the handler at 0x10692D0), and this build has no console command that loads a package. Even set, only
    `LoadFinished`, which a load starts 3 seconds after, clears it. Left on for the whole battle, Long War ignores the
    game's `MaxBaseHP:` hook, which its wound penalties use on every HP change; the sneakers' warning and one perk's
    healing block (upgrade 146) are off; and the covert operative's command charges, set only on the way to the
    reload, aren't set. (EXALT HQ's reinforcements, noted here before, need the campaign's Skyranger size, so a
    play has none either way.)
  - Making the save fail at once is in a play's reach: `set XComOnlineEventMgr bUpdateSaveListInProgress True` (bit 8
    of the event manager's flags at +0x5F0) makes the native `SaveGame` (vtable +0x17C, 0xE8B5A0) and `LoadGame`
    (+0x184, 0xAB52D0) give up at once ("Save Failed: Cannot save while a save list update is in progress." and the
    same for a load), so Long War's wait would end. But its state starts with `DisableUI` (cinematic mode: no HUD,
    no input), and only the reload gives the controls back. The battle starts running only after its intro, and
    nothing else in the game turns cinematic mode off without input (pod reveals, kill cams; the cheat manager's
    `SetCinematicMode off`), so the battle would stay frozen.
- **What would fix it:** F-89 (saves in a battle started without a campaign). Done offline on 15 November: a play of
  data recovery, covert extraction or the EXALT raid under Long War always has saving on (`missions.SAVING_KINDS`),
  so the game starts at its main menu and F5 opens the battle after the login; Long War's save and reload then go
  through (EXP-57 run 2: data recovery, now marked played and working; the other two not played yet). Its pods were
  Sectoids then (F-112). Plain Enemy Within doesn't reload; it hasn't been tried.

### F-108: A moved stream actor turned by its archetype was read as unturned
**Fixed offline** (15 November 2026: seen in the stream copy's report while making
[EXP-55](experiments/EXP-55-moved-capture-point.md)'s project; no game run needed it). A fault of the toolchain.
- **Seen.** Police Station's data recovery encoder (`XComCapturePointActor_0` in `URB_PoliceStation_CNH`) saves no
  `Rotation` of its own; its archetype `ARC_Encoder_CapturePoint` turns it a quarter (yaw -16384). Export 24 reads it
  through the archetype, so the editor and the project have the quarter turn. `stream_copy.py` read only the actor's
  own property: its report said the move turned it from 0 to -16384, it wrote the turn as the actor's own, and the
  box the base map's tiles are rebuilt under at the old place was the mesh's box unturned.
- **In the game** the written turn was the one it already had, so the copy played the same. The old tile box was off
  by the turn: a near-square encoder about a tile across, so little of it.
- **Fixed.** `stream_copy.pose` reads Location and Rotation through the archetype (`Package.effective`) for the
  report, the old tile box and a base's pose; a turn that doesn't change is left to the archetype.
  `test_stream_copy.TurnedByItsArchetype` moves the encoder.
- **Since F-317** the reader is `native_copy.placed_pose`, and the rest of the Build reads poses through it.

### F-107: A terror battle started from the console hangs at the loading screen: its civilians have no looks
**Fixed, played** (15 November 2026: a play by hand of `hurr+` on `URB_StreetHurricane_Terror` as its Terror record,
01:21, hung at the loading screen until closed; read from its `Launch.log`. Played with the civilians' line at 01:32:
it launched and worked in the game; every terror play has the line since). The same as F-93's run 3 (12 November, a
terror-site record on the prefab stage), now on a real terror map, so the map was not the cause.
- **Seen in the log.** Long War's mutators ran and the squad and the pods spawned (`FIXDEPLOYMENT` names mission type
  9, the record's display name with `Terror`). Then 18 `XComCivilian`s spawned, each `RandomizeAppearance` reading
  empty `MaleHeads`, `MaleBodies`, `MaleHairs` (or the female ones) "out of bounds (0/0)", and the content manager
  logged `CacheRequiredArchetype: Requested missing Body content: Id=0` (Head, Hair and Unit the same). After that
  only Long War's `PostLevelLoaded` lines repeat, every 0.4 s, until the game is closed.
- **Cause.** The civilians' looks are the profile's `m_kCivilianContent`, which the campaign fills before a terror
  battle (`XGBattleDesc.BuildCivilianContent`) and a console `open` doesn't (the mission types plan, O-4). With none,
  every civilian asks for content 0, which never loads, and the battle waits for it.
- **Fixed.** The editor's line for it (`missions.civilian_content`: five civilians from the install's
  `DefaultContent.ini`, as `set XComOnlineProfileSettingsDataBlob m_kCivilianContent ...`), tried with
  `serve --try-mission-lines` (EXP-53 run 6), played: the battle started and was played, and the log shows the
  civilians loading their bodies (`Body_WrmCivFem_A`, `Body_ColdCivMale_D`, ...) with no empty lists. Its state is
  `works`, so every terror play now has it, and the terror kind reads "Played and working".
- **Left over, harmless so far.** The content manager still logs `Requested missing Unit content: Id=0` nine times
  as the civilians spawn; the battle didn't wait for it.

### F-106: Street Hurricane Terror's dropship lands in the middle of the map
**Fixed offline in the Build, to confirm in the game** (15 November 2026: seen in a play of the project
`hurr+` on `URB_StreetHurricane_Terror`, played as its Council extraction; the cause read from the install's
`CIN_DropshipIntros`; the Build's fix the same day). A fault of the game's own data, not of the editor: it plays the
same on the map as the game has it, whatever the mission.
- **Seen.** The intro's Skyranger lands near the middle of the map and stays there through the battle. The squad
  stands at the map's own landing (the log's spawn points around (1936, -528)). The editor shows no Skyranger
  there, since the map has none there.
- **Cause.** The intro's switch on the map's name (`SeqCond_SwitchString_1`, entry 11, `URB_StreetHurricane_Terror`)
  leads to `SeqAct_SetLocation_34`, which saves a `RotationValue` (yaw -54249, the plain Hurricane's) but **no
  `LocationValue`**, and has no Location variable linked. So the rig's base, `SkeletalMeshActor_6` ("CineDummy"),
  is put at (0, 0, 0). On this map's grid (origin (-3456, -1152), 62 by 23 tiles) that is near the middle,
  (-480, -48). The scene leaves its dropship parked there, and only the soldiers are put back at their spawn points
  (F-97).
- **Only this map.** It is the one entry of the 81 in LWR's `CIN_DropshipIntros` with no place. The plain
  `URB_StreetHurricane` entry has one, (3181, -269, 6).
- **Where it should be.** The intro places sit on the map's grounded Skyranger: across the 168 places read for F-97,
  the median distance is 1.35 units and the median yaw difference 0. This map's grounded Skyranger
  (`XComLevelActor_91`) stands at (3813, -134, 1) with yaw 18468. That is not where the plain map's stands
  ((3178, -406, 0), yaw 11268), so the plain map's place would be wrong here.
- **Fixed in the Build.** A variant's intro copy (`intro_copy.py --map`, which the Build passes the base map) gives an
  entry of the base map that saves no place its landing's grounded Skyranger's place and yaw: here (3813.0, -134.4,
  0.6), yaw 18468. A landing the project moves moves it from there. A quick build of a copy of `hurr+` wrote it
  (the build's `intro` stage lists it as `filled`). A play of the map as the game has it installs nothing for its
  first record and keeps the fault.

### F-98: A moved grounded Skyranger and a turned evac volume in a Build
**Fixed offline, to confirm in the game** (13 November 2026: read; [clear-map-p0-2026-11-13.md](evidence/clear-map-p0-2026-11-13.md)
read 3; the relight's part fixed the same day).
- **The relight** takes its casters from the package it is run on, by each actor's saved place. The grounded
  Skyranger is a caster (texture lightmap, a shadow map).
  - A Skyranger moved in place before the relight shows no change: its old shadow stays and no new one falls.
  - The relight must get the move as a removed caster and a posed copy.
  - **Fixed:** `native_copy.py` hands the relight each piece with a mesh that `native_spawns.py` moved
    (`relight.py --moved-in-place ACTOR=old pose`).
    - The scene before the edit leaves it out where it now stands and has a posed copy of it at its old pose. The
      scene after is the map as written.
    - Its own lightmap and shadow maps keep their bake.
    - A build whose one change moves a landing is now baked; before, it kept the map's lighting.
    - Checked offline: URB_Bar baked with its landing moved six tiles east. 26 receivers were relit. The ground's
      shadow map (XComLevelActor_131) lost the Skyranger's shadow at the old place and has it at the new one.
      XComLevelActor_138 was skipped as moved in place. Not yet seen in the game.
- **Evac volumes save no turn.** All 143 landing evac volumes save `Rotation` (0, 0, 0), with the prefab's turn baked
  into the brush's vertices (Bar's 480 by 288; the Farm's west and east ones 288 by 480).
- **LWR turns them at run time.** It spawns them turned (`AdjRotation`: the line's quarter turns plus the volume's
  yaw minus the frame's) and re-inits the buildings; 335 of the base maps' 447 lines need a turn. A saved turn
  is a same-size write of the saved `Rotation`.
- **Other parts** lack a saved `Rotation` on about a third of landings (46 of 142 frames, 48 of 146 player starts);
  every one saves its `Location`.
- **Which Skyrangers a battle shows** (13 November 2026, read from XComLZMutator's decompiled script and the exports):
  - Under LWR, when the map has LZ lines, `HideDropShip` hides and destroys every actor of the grounded Skyranger
    prefab's archetypes (`PRE_SkyrangerGrounded_*` mesh, emitter and sound, `ARC_Skyranger_Ground_Periphery`), every
    landing's. A copy keeps its original's archetype, so it goes too. Only the baked shadow stays.
  - Act1_IntroLevel's Skyranger (`XComLevelActor_116`) and its idle emitter (`Emitter_4`) have no archetype: placed
    by hand, not from the prefab. LWR doesn't hide them.
  - The CsmallScout_Farm's three Skyrangers (one per landing group) are named by no script. Whether plain EW hides
    the ones of the groups it doesn't pick has not been read or seen.

### F-99: LWR's lines and the maps' own landings
**Verified** (13 November 2026: [audit_clear.py](../tools/upk/audit_clear.py) over the install's 97 base maps,
offline). A reference fact for the plan's one list of landing zones.
- **146 own landings** in 94 maps: 64 maps with one, 8 with two, 22 with three. 447 live lines for 83 of them; 41
  name a mission.
- **Matched by their six soldier points** placed by XComLZMutator's offsets:
  - 41 landings have a line within 4 units, frame too (URB_Bar's first line, 1.4);
  - 30 more have the points within 4 units with the frame elsewhere;
  - 27 have a line within half a tile, 25 within a tile and a half (CsmallScout_Farm's Group1 and Group2, 96 units:
    the line a tile off);
  - 8 have no line within that on a map with lines: the Terror copies of Bar, Commercial Alley and Commercial
    Street, Research Outpost EWI, the Rooftops pair and two Overseer maps;
  - 15 are on maps with no lines.
- **Where the line falls.** Of the lines, 71 are some landing's own (within 4 units).
- **13 maps tag their one landing `deleteme`.** It is still the only group, so it plays.

### F-264: A clear that keeps one landing zone leaves the map's other landings in the map, their pieces stuck
**Verified** (28 November 2026: a report on a cleared LAbductor_FarmOutskirts, reproduced on a test server with the
project and read from the page, the export and the compiler; fixed the same day, and played in
[EXP-106](experiments/EXP-106-landing-taken-out.md)). Was known bug KB-38.
- **The map.** LAbductor_FarmOutskirts has two landings of its own, `Group0` (frame `XComLevelActor_543`) and
  `Group1` (frame `XComLevelActor_544`). Each has its own grounded Skyranger: the hull (`XComLevelActor_1149`,
  `_1150`), its idle emitter (`Emitter_319`, `_320`), its dust (`Emitter_6`, `_8`) and its sound
  (`AmbientSoundSimpleToggleable_10`, `_9`).
- **What the clear did.** Clear map with the Landing zones part kept zone 1, `Group0`'s, and the project's list
  holds that zone alone. `Group1` has no zone now, and nothing of it was deleted: `clearPlan` skips the landing's
  pieces.
- **In the editor:**
  - `Group1`'s frame stays drawn as a piece. The Landing zones view picks zones only, and it is none. In the normal
    view a click on its rim selects it (with the hint that its zone is moved in the Landing zones view) and Delete
    deletes it. A click inside the rectangle hits nothing.
  - The hull deletes as a piece. The emitter, dust and sound are the landing's in the export
    (`can.delete` false: "it goes with its zone"), so Delete answers "It isn't deleted", and their zone is gone.
  - The page draws a landing's pieces as its zone only when a zone holds it (`ownSlots`); `movedLandingActors`
    hides a moved landing's pieces, and nothing hides a landing that has no zone.
- **In the Build.** The compiler keeps the landing for plain Enemy Within and warns `landing-ew-fewer`: "a plain
  install also lands at 1 of the map's own landing where the map has it". The deleted hull warns `landing-zone`
  (F-45).
- **In the game, as far as read.** Plain Enemy Within picks among the map's groups by play count (F-96), so some
  battles land at `Group1`, here over the cleared area with no floor. Long War with the project's one line lands at
  zone 1, and its `HideDropShip` destroys every grounded Skyranger's hull, emitters and sound (F-98), so the
  leftovers don't show under it.
- **The same came of deleting a zone** that held one of the map's landings, or unticking its Plain EW, on any map.
- **Fix.** A landing no zone holds is taken out of the map, as F-96 says a landing can be removed (the change ledger,
  28 November 2026):
  - which: `spawns.unheld` / `unheld_actors` (and their twins in web/spawns.js), the landings past the zones
    `own_slots` gives them, each with its grounded Skyranger unless a landing kept has the same one. They are the
    last groups, so the groups kept keep their numbers, their Meld and their intro;
  - the compiler names their prefab instances (`landingZones.takenOut`) and notes it (`landing-own-out`);
  - the Build (native_spawns.take_out) takes out each prefab instance, the actors of its ArchetypeToInstanceMap and
    the Skyranger's dust; the Kismet lets go of them (on the Farm, the intro's hide list `SeqVar_ObjectList_10` named
    both prefabs and the dust, `SeqVar_Object_3` the evac volume, `SeqVar_Object_4` the sound); the hull's tiles
    are rebuilt and the relight takes it out as a caster;
  - the page stops drawing their frame, Skyranger, emitters and sound.
- **Checked offline**: the Farm's second landing taken out, written and read back (17 actors off the level's list,
  5 Kismet references emptied, the first landing untouched); full Builds of test projects; the page on a test
  server.
- **Played** (EXP-106, LWR v3): the Farm with its second landing taken out loads and plays. Under Long War the squad
  lands at the zone's line. With no line the game lands at the landing left, and nothing of the landing taken out
  shows, its Skyranger's lights and smoke among it.

### F-100: A grown map's new area has no floor where only the map's scenery lies
**Fixed offline, to confirm in the game** (13 November 2026: the intro+ project played, Act1_IntroLevel grown from 62
by 19 by 12 tiles to 95 by 25 by 18; read offline from the map with `tools/upk/props.py`; the fix the same day).
- **Seen in the game:** units can't walk in the new area, though the map's ground and pavements are drawn there at
  the old area's height. The squad of a landing zone there stands a little above the drawn ground.
- **Cause:** the pieces a map is seen against beyond its play area are saved with their collision off. In the grown
  area of Act1_IntroLevel (x 576 to 3743) every ground plane (`grassPlanes.AsphaltPlaneFlat`, XComLevelActor_13,
  _183, _184, _185, _188, _248, _273, _337, _375) and pavement (`EuroSidewalk*`, XComLevelActor_230, _231, _259,
  _260, _261, _262, _268, _270) saves `bCollideActors` 0 and `bPathColliding` 0 on the actor and `CollideActors` 0 and
  `BlockRigidBody` 0 on its mesh component. The same mesh inside the play area (XComLevelActor_181) saves none of
  them, so it takes the defaults and is floor. The backdrop buildings (`MidgroundBuildingGroup*`,
  StaticMeshActor_1 and _46) have collision off too.
- The Build's rebuild volume over the whole grid (shell.py `resize`) re-checks those tiles, and the game's trace
  finds nothing to stand on: no floor tile, so the soldiers keep the zone's height.
- The editor drew the zone as standing on a floor: its floor check (and the compiler's `landing-floor`) takes any
  map piece under a soldier tile.
- **Fix:** the Build's shell stage turns those four flags on (`shell.py walk_scenery`,
  `native_copy.make_walkable`). It does so for each listed level actor that saves `bCollideActors` false and meets
  all of these: no taller than 32, its bottom within a level of the grid's, reaching past the map's own far X or Y
  side. The intro+ build has 21 such pieces, all listed in the final package with the flags on.
- A copy of such a piece placed in the grid gets the same (`native_copy.build`): a backdrop plane laid as floor would
  otherwise be no floor, and its copy got no tiles either, since `collides` was false.
- The compiler's `scenery_floor` and the page's zone notes take those pieces as floor for a landing zone. The
  backdrop's buildings (StaticMeshActor, 2,400 high) stay as they are.
- **Again on CsmallScout_Farm** (the farm++ project, 13 November, grown to 91 tiles along Y, ground laid).
  - The play area's ground is at -128, the grid's bottom. The new strip takes in a raised backdrop whose ground
    planes stand at 0 and are floor pieces already: no collision flags saved.
  - The rule took only pieces within a level of the grid's bottom, so none of these. It made the sky's ground plane
    (`Skybox.Meshes.GroundPlaneBlack`, at -224, 320,000 across) walkable instead.
  - The new tiles two levels up are open air with no low bit, which the rebuild passes over.
  - The ground laying put 21 planes at -128 under the raised backdrop: the only floor there, so units would walk
    under the ground they see.
  - **Fix:** low pieces anywhere within the grid's levels, those that are floor already too. Their tiles get the
    seed bit, the rebuild volume reaches their level, and no plane is laid in a block they cover. The rebuilt
    farm++ has no landing warning, 844 tiles queued and 9 planes laid.
- **Also seen:** intro+'s zone was saved with its ground 16 under the grid's bottom: fitted before the ground was
  snapped, and moved by whole levels from there, so `landing-outside` stayed. The zone gizmo now lands the ground on
  a level of the grid; a page check on a copy of intro+ moved it from z 48 to 64, and both notes went.
- **Checked:**
  - test_shell's GrownIntroScenery, test_native_copy's WalkableScenery and test_compiler's grown-area zone test,
    with both suites whole (69 and 123 tests);
  - the smoke's clear-map check on Bar, CSmallScout_Farm and Act1_IntroLevel.

### F-101: A cover block stayed as an invisible wall when the piece under it was destroyed
**Verified** (13 November 2026; EXP-52 run 1, played the same day, bar a save and a load).
- **Cause:** a cover block is a hidden `XComLevelActor`. The game's link between pieces that break together,
  `AffectedChildren`, names `XComDestructibleActor`s only, and a level actor has no damage states.
- **Fix:** a high or low cover block in a group with Break together on is built as a hidden prop
  (`cover_blocks.BREAKING`): an `XComDestructibleActor` with no archetype on the block's box mesh, with one destroyed
  event, the game's own `XComDestructibleActor_Action_Hide` (it takes the mesh away, which turns the collision off
  and has the tiles rebuilt: research/native-code-notes.md). Each breakable piece of the group lists it in
  `AffectedChildren`.
- It takes no damage of its own (a toughness with `bInvincible`), so a blast that leaves the piece standing leaves
  the cover too, and it damages nothing when it goes (`bDestroysSurroundingArea` off).
- One breakable piece is enough with a block, and it may be the map's own, left in place.
- Not covered: an invisible floor, and a block grouped with a wall or floor that breaks in parts (a fracturing
  piece is not a prop, so nothing can list the block). Since 18 November (custom walls M3 item 4, built offline, not
  played yet): a block or prop grouped with a wall made from numbers is listed in the wall's columns it stands by
  (`frac_walls.group_columns`), the game's list of what goes when a column breaks; the map's own walls and floors
  still can't list one.
- Every prop of the game's maps has an archetype and this one has none: it loads and plays (EXP-52 run 1).
- Not checked: a save and a load after a block went (Play in game's battles can't be saved).

### F-95: What editing the maps' own buildings depends on
**Verified** (13 November 2026: the survey of step E0 of the
map buildings plan, `audit_buildings.py --editing` over the install's
153 packages of the maps the editor lists; [EXP-50](experiments/EXP-50-map-buildings.md) played on Bar the same
day: a floor volume of the map stretched in place and a building of the map moved with its volumes both cut away in
the game as the editor shows).
- **407 building volumes have floors, all in base maps.** No streamed level has a building with floors (13 have
  floorless ones).
- **53 of them are vans' buildings** (29 maps; on URB_Bar four of its six), told as the compiler tells a van: most of
  the pieces its floors list are placed by one prefab with a car body.
- **16 buildings have a floor with no floor volume** (28 floors; F-86's count). They stay fixed.
- **338 buildings in 94 maps are left to edit**: base level, not a van's, a volume on every floor.
- **Not every volume is a box.** 19 building volumes and 241 of 1,178 floor volumes have a brush of more than six
  sides, a box with notches or an L (URB_Bar's main building: five of its eight floor volumes, the largest of 36
  sides); 108 buildings have at least one. Their world box is their bounds. Moved, such a volume keeps its shape;
  stretched by `DrawScale3D` its notches would stretch too, so the Build puts a plain box in its place.
- **Nothing else names them**: no Kismet names a building or floor volume with floors, and no export's properties
  reference one but its own building's `Floors` (every object reference of every export walked).
- No building with floors carries a tag other than its class's, and no floor has two volumes with the same box.
- 29 are UFOs (`IsUfo`).

### F-94: Generated area lights travel with glowing pieces between maps

**Verified** (12 November 2026, [EXP-49](experiments/EXP-49-prefab-area-lights.md)). A generated light can be
transplanted from its donor package and cloned for each prefab placement. Its `Owner` resolves to the destination's
`WorldInfo`, and its pose follows the verified emitter. Four live lights read back for three imported props. The
unlisted templates were excluded from both sides of the bake. XCOM loaded the baked fixture and showed a pool of
light on the asphalt below the visible floodlight.

### F-93: A prefab test with no aliens, no Meld and a sky crashed the game as the battle started
**Fixed** (12 November 2026: found in two runs played by hand, 18:51 and 19:00, the Farm UFO prefab; run 4, 19:18,
played and worked).
- What: the stage loaded and showed, the squad spawned, then `Critical error` 3.7 s later, an access violation
  reading address 0x40 at XComEW.exe 0xcbca98 (at its own base; 0xf9ca98 as loaded), called from 0xb14118: **the
  addresses of EXP-30 run 1** (F-78), where a map with no record crashed with aliens on the map. Run 2 showed,
  for a split second, an elongated mesh stretching out below, possibly from a soldier. The changes since the last
  good run (17:59): no lines (the planes hidden as before), two sky domes, the profile's alien type `eChar_None` (no
  pods, as the log shows) and the record's `MissionType=eMission_None` (no Meld, as the log shows).
- Cause, most likely: the record's kind. A map with no record reads as `eMission_None` too, and crashed at the same
  place. Not ruled out: an empty alien squad, the sky domes.
- Also found: the upper dome's copy seeded all 23,534 tiles of levels 1 to 17 (its box holds the grid), 32 s of the
  quick build's 44 and a rebuild of every tile at load, though the dome collides with nothing. Run 2 had that fixed
  and still crashed, so it is not the cause.
- Run 3 (19:04, a terror-site record, no Meld there either): no crash, but the battle never left the loading
  screen (closed after a minute). The log: the game spawned a Chryssalid and a Sectoid with no squad,
  civilians with no looks (`XComCivilian.RandomizeAppearance` out of bounds: no civilian content on this path), the
  overmind divided by zero, then LWR's mutator re-ran its "loaded" step every 0.4 s. A terror site needs content a
  test doesn't load: out.
- Fix so far: `native_copy.collides`: a copy that collides with nothing seeds no tiles. The test's record is an
  abduction again (`installs.TEST_MISSION`), so Meld comes back, and the profile's alien type stays `eChar_None`:
  run 4 tells the two suspects apart (no crash: the record's kind was the cause; a crash: the empty alien squad).
- Run 4 (19:18, an abduction record, no aliens, the sky, the hidden ground): played, about five minutes, a normal
  exit. The log: LWR's pod mutator found no pods, its Meld mutator spawned Meld. So the cause was the record's
  `eMission_None`; an empty alien squad, the sky domes and the hidden ground play. Meld in tests stays open.

### F-92: A UFO's building made from nothing could not be built on the blank map
**Fixed** (12 November 2026: seen offline in a stage build of the Farm UFO prefab, fixed the same day; not looked at
in the game).
- What: the Build's light stage stopped with "bad property name" in `buildings.clone_volume`, setting the new
  building volume's `DrawScale3D`. It did so at 12 levels as at 18: every T2 test of a prefab with a UFO.
- Cause: the clone's edit sets `IsUfo`, a name the blank map's package doesn't have; the grower adds it, but the
  walker that then sets `Location` and `DrawScale3D` knew the map's own names only and could not walk past it.
  A plain building (no `IsUfo`) was not affected.
- Fix: `clone_volume` sets those two with a walker of the grower's names (the map's, then the ones added). The
  Farm UFO stage builds; its building volume reads back with `IsUfo` and both floors.

### F-91: The bake took a recipe light's source radius as 100, where the light saves 32
**Fixed** (12 November 2026: seen offline, writing the point light recipe, and fixed the same day;
not looked at in the game).
- What: `native_lights.recipe_source_radius` looks for `lightSourceRadius` or a `lightmass` record at the top of
  the factory's recipe, finds neither (the recipe keeps `LightSourceRadius` 32 inside its component's
  `LightmassSettings`), and falls back to UDK's default, 100. The relight then bakes a recipe spot or point light
  with a source radius of 100 while the light written to the map says 32, as every placed light of the surveyed
  maps does. A copied light takes its template's own value, so only recipe lights differ.
- Effect, expected: softer shadow edges from a recipe light than from a copy of a placed one with the same
  values. EXP-26's recipe spot was baked this way and accepted.
- Cause: the writer was written before the factory, against a stand-in recipe with `lightSourceRadius` at its
  top (its test's), and the two never agreed on where the value lives. No test ran the real recipe that way.
- Fix: `recipe_source_radius` reads the value the recipe's component saves. Recipe spot and point lights now bake
  with 32, as copies of placed lights do; a baked recipe spot's shadow edges come out a little sharper than
  before. Checked with the real factory on the Bar (`test_native_lights.py`).

### F-123: A copied ambient sound and its original report one NetIndex in the log
**Accepted** (EXP-70 run 2, 17 November 2026).
- **Seen.** The game's log says `Error: (AddNetObject) Objects AmbientSoundSimple_5 and AmbientSoundSimple_0 have
  duplicate NetIndex 0` when the map loads and again after a save's load. `_5` is the project's copy of `_0`.
- **Cause.** A copy is cloned from its original's export, NetIndex and all. The index names an object to the network
  code, which a single-player battle doesn't use for a map's ambient sounds.
- **Effect.** None seen: both play as set (volume, reach and pitch each its own), before the save and after the load.
- **If it ever matters** (multiplayer maps): give a clone the next free NetIndex of its package.

### F-122: A particle parameter saved as a number where the system reads a vector is read
**Verified** (EXP-70 run 2, 17 November 2026).
- **The question.** 18% of the values the game's maps save on their effects are a number (`PSPT_Scalar`) under a name
  the particle system reads through a vector distribution. Is such a value live, or left over?
- **Seen.** A copy of URB_Bar's steam with Brightness 5 saved as a number is a bright white cloud; its twin with the
  map's 0.05 is a faint grey wisp. The same holds for a parameter the effect didn't save: a copy given Spawn 8 as a
  new entry is far denser.
- **So.** The editor's slider for such a value changes what plays, and the drawn likeness reads it as the number on
  each axis (`effects_sim.js sample`).
- **An earlier reading was wrong.** From the unedited map's pictures the steam at 0.05 looked too light for that
  value to count, and the likeness was first made to ignore it. The steam is lit by the scene as well: its colour
  parameter is what it glows with.

### F-121: A piece or effect from a third map could be staged with an earlier map's imports
**Fixed** (17 November 2026, offline, found while preparing EXP-69; not seen in the game).
- **Seen.** One build of EXP-69's project (effects and sounds of six maps into URB_Bar) staged URB_Boulevard's
  fountain sound with its node's class `Engine.SoundNodeWave` where the donor's is `Engine.SoundNodeAmbient`: the
  node read as a wave holding no sound data, so the copy had nothing to play. The same edit staged again came out
  right.
- **Cause.** The transplanter keeps, for each donor, which of the destination's imports stands for each of the donor's
  (`transplant.Destination.import_of`), and kept them by `id(donor)`. The staging opens one donor after another; once
  an earlier donor is freed a later one can get its id, and is then given the earlier map's imports for its own wherever
  the import numbers meet: classes, archetypes and outers named wrong. Whether it happens depends on how memory is
  reused, so one run differs from the next.
- **Reach.** Any build bringing pieces or effects from three or more maps, since the cross-map pieces (X4). Where the
  two maps' import tables agree at the numbers met (the low numbers, Core's and Engine's classes, often do) nothing
  shows; where they don't, a brought object can be of the wrong class. The cross-map experiments (EXP-37 to EXP-42)
  passed in the game; whether any of their builds met it is not known.
- **Fix.** The imports are kept by the donor's file (a donor with no file by the donor itself, held). A regression test
  gives two donors one id (`test_transplant.ImportsKeptByDonor`); EXP-69's edit staged five times as the Build stages
  it gives every brought object (141) its donor's class and archetype.

### F-120: Under Long War the Skyranger is gone after a reload, its shadow left on the ground
**Accepted** (17 November 2026, EXP-68 run 1: Long War's own behaviour, not the build's).
- **Seen.** In EXP-68's battle on a variant of URB_Bar, the Skyranger stood at its landing at the start; after a save
  and reload it was gone, its shadow still on the ground.
- **Cause.** Long War's landing-zone mutator (`XComLZMutator`) runs `HideDropShip` whenever a battle's level loads,
  whatever landing it picks: it hides and destroys every actor of the grounded Skyranger's prefab by archetype (the
  ship `PRE_SkyrangerGrounded_*`, its emitter, its idle sound after stopping it, and the dust
  `ARC_Skyranger_Ground_Periphery`). The ship seen at the start is the intro's dropship, in the streamed
  `CIN_DropshipIntros`, parked where its flight ends. A reload doesn't stream the intro again (the log shows no
  `AddStreamingMap` for it, though the travel names it), and the mutator's `PostLoadSaveGame` runs `HideDropShip`
  again. The shadow is baked into the ground's lightmap from the map's own grounded ship.
- **Evidence.** The lab game's logs: EXP-68 (`URB_Bar_X68`) and an unedited map (`URB_OfficePaper_EWI`, 15 November)
  show the same sequence on a reload. Mutator source: `XComLZMutator.uc` (`HideDropShip`, `PostLoadSaveGame`), kept in
  `private/research/evidence/upstream/`.
- **Plain EW** has no mutator: the map's Kismet hides the grounded ship for the intro (`CIN_HideForIntro`) and shows it
  after (`CIN_IntroFinished`), and nothing hides it on a load, so it most likely stays (not played).
- Not the editor's to fix: a ship of the variant's own would stand at the map's landing even when Long War picks
  another, and beside the intro's parked dropship at the start.

### F-119: A moved landing leaves the grounded Skyranger's dust where the landing was
**Fixed** (17 November 2026, found offline in FX3's clear and landing check; fixed offline in export 35 on
18 November; not seen in the game).
- **Seen.** A cleared Bar with its landing moved four tiles east and turned (`clear_bar_project.py`'s first zone), built
  quick and read back: the grounded Skyranger (`XComLevelActor_138`), its idle lights (`Emitter_78`) and its idle sound
  (`AmbientSoundSimpleToggleable_0`) moved by one transform, from (560, -2971) to (-188, -1521), but `Emitter_0`
  (`P_Skyranger_Ground_Periphery`, the dust the map's script hides for the intro and shows after it) stayed at
  (512, -2112). The editor's Effects view draws it there too, so the view and the Build agree.
- **Cause.** The landing's move (`native_spawns.py`) carries the actors the landing names by role (export 22's
  `landingRole`: the Skyranger, its emitter, its sound, the spawn points); the dust is a landing actor only by its
  archetype (`native_copy.LANDING_EXTRA`, `effects_metadata.LANDING_EXTRA`), which keeps it through a clear but gives
  it no role, so nothing moves it.
- **Fix to try.** Carry `LANDING_EXTRA` actors with the moved landing by the Skyranger's transform, give them a role in
  the export (say `dust`) so the page shifts their markers with the zone, and look in the game at a moved landing after
  the intro.
- **Fixed** in export 35 (18 November 2026): `scene_metadata.landing_metadata` lists the dust with the nearest
  grounded Skyranger (within 2,500 units) as role `dust`, so `native_spawns.plan` moves it with the ship, its lights
  and its sound, and the page shifts its marker with the zone. `test_native_spawns` BarMoved reads it back at its new
  place (15 actors moved). Not looked at in the game: under Long War the mutator destroys it on every load anyway
  (F-120), and the hidden game has not played plain Enemy Within.

### F-140: A lighting cache in a folder under CookedPCConsole is not found
**Worked around: every baked build's map holds its lighting inside it** (19 November 2026, [EXP-85](experiments/EXP-85-map-pack-cards.md)
and [EXP-86](experiments/EXP-86-lighting-inside-the-map.md), LWR 3.00.00 beta 15).
- **Seen.** A built map, its intro copy and its patch load from a folder under `CookedPCConsole` (a map pack's
  folder). With the map's `<Map>_Lighting.tfc` in that folder the made floor is not drawn and the baked light is
  missing: the pictures equal those taken with no cache at all. With the cache in `CookedPCConsole` itself both are
  drawn.
- **Tried.** The cache's name in the map's textures written with the folder in front (`<Folder>\<Map>_Lighting`):
  no better.
- **Why, as far as known.** The engine finds packages through its file cache, which walks sub-folders. A texture
  cache is opened by a path made from the cooked folder and the cache's name; nothing looks for it elsewhere. The
  game ships every `.tfc` in `CookedPCConsole` itself.
- **First.** A map pack was its folder and its cache files beside the folder, both copied into `CookedPCConsole`.
- **Now.** Export map pack writes each map with its build's cache moved inside it
  ([inline_lighting.py](../tools/bake/inline_lighting.py): every mip inline and uncompressed, NeverStream, no cache
  name), so a pack is one folder. EXP-86: drawn the same on beta 15 and on LWR 2.x; about 0.15 s more loading for a
  135 MB cache, and the build's lightmaps resident for the battle (up to the cache's size in texture memory). A map
  that can't take its cache in still goes with the cache beside the folder, with a warning.
- **Since then (the same day).** The Build itself puts the relight's lightmaps inside the map
  ([build.py](../tools/editor/build.py) `lighting_inside`), so no new package has a `.tfc`, for Play in game, the
  manager's install and packs alike; the pack's own step is left for builds made before. EXP-86 run B: a map built
  that way, installed by the manager, drawn with its baked light.

### F-141: A variant's display name dropped the words LWR reads a UFO's size from
**Fixed** (19 November 2026; not seen in a campaign yet).
- **Seen in the files.** A variant of a crashed small scout's map was recorded as `<variant> (<project>, Crashed UFO) |0`
  where the base record reads `CSmallScout_Farm (Crashed Small Scout - ...) |6`. LWR's script looks for words in the
  mission's map display name (`Small Scout`, ` Crashed Destroyer `, ` Abductor `, ` Supply Ship `, ` Crashed Overseer `,
  ` BATTLESHIP` and others) for the shot-down UFO's bounty, squad experience and the scuttle timer; a name with none
  counts as no ship. The project's name in it also changed the name whenever the project was renamed, and missions on
  the globe and saves find a map by that name.
- **Fix.** The Build writes `<variant> (<the base record's own words>) |n`, the base record's ending kept
  ([build.py](../tools/editor/build.py) `config_lines`, [missions.py](../tools/viewer/missions.py) `variant_display`).
  An added UFO mission says its ship after the template's words in the words LWR reads (`Crashed Abductor UFO`). Two
  records that would get one name: the later says its mission too.
- **Left.** Builds made before keep their names until built again. Play in game's own record is as before.

### F-142: A pack map that streams the game's own intro gets no landing and loses its grounded Skyranger
**Worked around: a pack carries one copy of each intro for all its maps** (19 November 2026,
[EXP-87](experiments/EXP-87-landing-intros-in-a-pack.md), LWR 3.00.00 beta 15).
- **Why a pack carries intros.** The game fires the landing intro with the loaded map file's name, and the intro's
  Switch String nodes pick each map's flight by that exact name (F-45, F-76). Each build therefore has
  `<Intro>_<Map>.upk`, the whole intro (about 6 MB; 10.7 MB for an alien base) with the base map's case renamed.
  Beta 15 changes none of that: its mod code leaves the intro's cases alone and reads a card line's `MapFamily` for
  nothing of the intro.
- **Seen without a copy.** `URB_Bar_X62` streaming the game's `CIN_DropshipIntros`: the intro ends 0.9 s after the
  map is up, with no landing, and the grounded Skyranger is not drawn for the whole battle, only its baked shadow.
  URB_Bar's Kismet hides it for the intro and shows it when the intro finishes, and an unknown name falls through to
  `CIN_DS_Stop`, which never says so. (An alien base never starts its battle at all: F-76.)
- **Seen with one copy for a pack.** A copy of the game's intro with each pack map's name added as one more case
  right after its base map's, its output link the base case's: `URB_Bar_X62` and `Pinkbar` (both of URB_Bar) each
  landed as with its own copy (18.2 s), and the farm crash site landed too.
- **Now.** Export map pack writes `<Intro>_<Folder>_<pack number>.upk` for each intro its maps stream
  ([intro_copy.py](../tools/bake/intro_copy.py) `pack_copy`, [manager.py](../tools/viewer/manager.py)
  `_shared_intros`), with each map's moved or filled flight (F-97, F-106) read from its build's own copy; a map whose
  flight differs from another's of its base keeps its own copy. A pack has one file per kind of intro its maps use
  (the Skyranger's, the fast rope's, the alien bases' entrance); the temple ship's intro picks nothing by map name
  and needs none.
- **Left.** Without any copy on LWR 3, LWR's code would have to fall back to the line's `MapFamily` when a map's name
  has no case.

### F-172: LWR 3.00.00 beta 18 reads a map pack from a folder in LWRMapPacks with its XComLWRMapPacks.ini
**Verified** (26 November 2026, laying beta 18 over the LWR v3 copies; read from beta 18's installer, its LWR Map
Packs Guide.txt, the script source beta 19's `XComMutator.u` carries, and a pack ini the game read; fixed 28 November,
the fixes batch plan's part B; played in [EXP-101](experiments/EXP-101-map-pack-folder-lwr3.md): Install.cmd's
folder route, the ini read, both maps found, two packs with READMEs side by side, a battle on the pack map and its
save loaded).
- **What beta 18 reads.** A pack is one folder, `XEW\XComGame\CookedPCConsole\LWRMapPacks\<pack>\`, holding the map
  files and `XComLWRMapPacks.ini`: first line `[XComMutator.LWRMapPacks]`, `;` comments, every data line with its `+`
  (`+Maps=`, `+Pictures=`, `+LZArray=`, `+MapInfo=`), one entry a line, no byte order mark (with one the game reads no
  line). The engine's DLC finder lists each folder, the DLC manager merges its ini into `Config\XComLWRMapPacks.ini`
  in memory, LWR copies the lines out and undoes the merge (so no other config file in a pack folder would last: a
  drop-in exclusion still goes into `DefaultRandomSpawns.ini`). Folders are read in name order; when two packs give
  one line, the later folder wins. Installing is copying the folder in, removing is deleting it.
- **The card is gone.** The class `LWRMapPackCard` is not in beta 18's or 19's `XComMutator.u` (7 times in betas 15
  to 17); `LWRPackEnumerator` and `FolderPacks` are new there. So an Install.cmd of 0.6.0 to 0.7.2, which looked for
  the card class, went the classic way on beta 18 (lines in `DefaultMaps.ini`, which works until LWR's installer
  replaces that file); "does nothing" held for a folder copied by hand and for a pack installed the cards way before
  the game was updated.
- **The merge.** A pack line replaces the game's line with its DisplayName and the same ShipType (new in beta 18),
  else the first with its DisplayName: a map with two lines of one name and two UFOs (each COverseer "Crashed
  Destroyer Ship" map) is replaced by both lines. The replaced game line and an out-voted pack line stay in the list
  out of rotation, so saves made on their maps still load (the log: `N replaced or out-voted line(s) kept out of
  rotation`). A map that replaces a game map and has no picture of its own shows the game map's.
- **Files.** The map files are found by the game's ordinary package search, in `CookedPCConsole` or any folder under
  it: a pack's old copy in `CookedPCConsole\<Folder>` left beside the new one means every map file twice. The log
  counts a `README.txt` in a pack folder as a content file and caches it by its base name; two packs each with one
  load together with nothing going wrong (EXP-101). A mid-mission save on a pack map crashes on loading when no line names
  the map's file.
- **The exe.** Pack folders are found only with the exe as LWR's installer patches it ("packfolders"); without it the
  log says `Removing : <folder>` and `no pack folders in`. The patch's bytes are not known, so nothing checks it: the
  README and Install.cmd say what the line means.
- **Fixed.** [pack_lines.py](../tools/upk/pack_lines.py) writes and reads the ini (`ini_text`, `read_ini`); the
  export ([manager.py](../tools/viewer/manager.py) `_pack`) writes `CookedPCConsole/LWRMapPacks/<Folder>/` with it and
  no card (pack.json schema 3); Install.cmd ([pack_scripts.py](../tools/viewer/pack_scripts.py)) goes the folder way
  where `XComMutator.u` holds `LWRPackEnumerator`, else the classic way, and takes out this pack's old copy (by its
  state file, or a folder with its own card); the lab's [pack_test.py](../tools/lab/pack_test.py) puts packs there
  and reads beta 18 and 19's log lines. The ini of the 39-map pack the game read in the first beta 18 run comes back
  from `ini_text` line for line.

### F-151: Every copy clones its source's whole lightmap atlases, and the map holds them uncompressed
**Verified** (22 November 2026, a user's report: a map pack whose map was 336 MB; read offline from the pack; fixed the
same day, the smaller built maps plan; played in [EXP-91](experiments/EXP-91-smaller-built-maps.md): the map loads,
its copies look as before near and far, and the battle holds 275 MiB less in textures).
- **Seen.** A large-city variant (CLrgScout_City, 166 copies of the map's pieces, 23 pieces brought from other maps,
  light edits) built by 0.6.0: the map file 336 MB, the game's own 13 MB. The Build's manifest: 511 textures, 1,985
  mips, 304 MB moved inside (`lightingInside`). Of the map's 678 lightmap and shadow-map textures (the game's map has
  137), 468 are new exports: 328 lightmaps (189 MB, 256 of them DXT1 1024 by 1024) and 140 shadow maps (102 MB, G8,
  100 of them 1024 by 512 and 22 of them 1024 by 1024). The map's own relit textures are 43 (16 MB). The pack zips to
  138 MB.
- **Why.** `native_copy.clone_assembly` (`own_lighting`) gives each copy a clone of every texture its source's lightmap and shadow maps
  use (`lightmap_textures.clone_texture`), and a texture is an atlas the source shares with many components: a copy
  of a crate carries a whole 1024 atlas pair and its shadow map, about 1.5 MB, for a rectangle of a few dozen texels.
  Copies of one source each get their own. `inline_lighting.inline` then stores every mip of every texture the
  build's cache names inline, uncompressed (the cache was written as literal LZO), NeverStream, so all of it is in
  the file and in texture memory for the battle (EXP-86 measured 132 MB resident on its largest map; this one is
  more than twice that, not played).
- **What the game's own maps do** (`research/evidence/lighting-texture-survey.py`, 18,906 textures in 138 maps):
  small pieces have small textures of their own, 2,794 lightmaps of 32 by 32, 922 of 16 by 16, down to 4 by 4; those
  up to 64 texels are held wholly inside the map (7,579); 28 are NeverStream with no cache name. A lightmap's mip
  chain runs to one texel on its longer side with each side stored no smaller than 4 (URB_TruckStop_EWI's 32 by 4:
  32x4, 16x4, 8x4, three of 4x4), MipTailBaseIdx its last mip; a shadow map's to 1 by 1.
- **Fix.** A copy gets textures the size of what it reads: `native_copy.lighting_boxes` takes the rectangles its
  records read with the writer's one-texel ring, on whole DXT1 blocks, a power of two each way
  (`lightmap_textures.crop_box`), `cropped_texture` copies the source's top mip over that box as it is and makes its
  lower mips from it, and the copy's lightmap records and ShadowMap2D coordinates are moved into it (`moved_record`,
  exact in 32-bit floats). Pieces from other maps are cropped the same way; a made wall's, floor's or ground's
  lightmap and shadow map are blank textures of its rectangle's size (`frac_walls.own_light`, `own_shadow_size`).
  Each is held as inline_lighting.py holds a texture (NeverStream, no cache name). The relight reads a copy's source
  in the copy's layout (`lightmap_texels.moved_rect`).
- **Checked offline.** The reported project built on main and with the fix: 340.8 MB against 55.8 MB, the lightmaps
  inside 23.6 MB in place of 306 MB (`lighting_size.py`); every one of its 166 copies' lightmap rectangles with their
  ring (332 textures, 1.9 million texels) and shadow maps (140, 0.9 million texels) the same texel for texel, and the
  map's 137 own lighting textures byte for byte. URB_Bar with five copies the same way (796,800 and 303,252 texels).
  build_outputs.py: every package file of its 11 inputs byte for byte as before. Two lightmap textures of 2.7 KB that
  nothing reads stay: the transplant brings them with a piece of another map; they are no clones.
- **In the game** (EXP-91, the reported project built both ways): it loads (the level up in 0.44 s against 0.48 s);
  every place where the copies stand thickest looks the same near and at the far zoom, beyond the fires' flicker;
  `ListTextures` 220 against 495 MiB, the map's own textures 34.8 against 308.9 MB; private memory 1,191 against
  1,491 MiB at turn 1. Saving that map crashes the game in both builds (F-156).
- **Left.** A copy's lower mips are made from its own texels, where they were the atlas's (its neighbours blended in
  at the far zoom; no difference seen). Compressed storage was left out (the plan's decision D3).
- **Known bug** KB-15, taken out with the fix.

### F-266: What the Build writes is stored with no compression, so a built map is several times the game's
**Verified** (28 November 2026: a full Build by 0.8.0 on URB_Bar, 330 copies, 129 pieces of other maps, 44 lights added
and 98 deleted, read offline with [built-map-size.py](evidence/built-map-size.py) and
`tools/bake/lighting_size.py`. Fixed 29 November by the compressed builds plan; played in
[EXP-107](experiments/EXP-107-compressed-built-map.md)).
- **Seen.** The built map is 77.4 MB; the game's URB_Bar is 16.8 MB, and the game's maps have a median of 12.4 MB
  (131 maps, the largest 32.7 MB).
- **Where the bytes are.** The built map decodes to 88.1 MB (URB_Bar to 28.5 MB). Its chunks are of two kinds:
  - the game's own, untouched: 28.5 MB stored as 17.5 MB;
  - the ones the tools wrote: 59.6 MB stored as 59.6 MB. `package_edit.py` writes every block an edit touches, and
    everything a stage adds at the package's end, as literal LZO (`lzo_literals`): the tools read LZO and have no
    compressor.
- **What the literal chunks hold.**
  - Lightmaps and shadow maps, 43.1 MB (19.5 MB of DXT1 lightmaps, 23.6 MB of G8 shadow maps). URB_Bar holds 0.7 MB
    of them inside and 9.9 MB, compressed, in the game's `Lighting.tfc`. Of the built map's:
    - 26.5 MB are the map's own textures: the relight changed 59 atlases (the manifest's `lightingInside`: 214 mips,
      28.7 MB), and `inline_lighting.py` holds each inside the map with every mip uncompressed (F-140). Sixteen
      lightmap atlases of 1,024 by 1,024 are 11.2 MB, four shadow maps of that size 5.6 MB;
    - 16.6 MB are 1,105 new textures of the copies, the made pieces and the pieces of other maps, each the size of
      what it reads (F-151); the largest are 17 shadow maps of 512 by 512 or more, 8.7 MB.
  - Other objects the Build added or wrote again, 7.6 MB (43 more meshes, 3.2 MB; the copies' actors and
    components; the hide volumes).
  - 7.2 MB no export and no table in use covers (9.9 MB in the whole file): each stage that adds names or exports
    writes the tables again at the package's end and leaves the old ones (`package_grow.py`), and an export written
    again longer leaves its old bytes (the map's tile data, 0.9 MB).
- **What compression would give** (zlib level 1 on each 128 KB block, scaled by 1.15, what the game's LZO takes
  against it on URB_Bar): the literal chunks about 22 MB (lightmaps 9.1, shadow maps 7.2, other objects 4.6, the
  unread bytes 2.1), the file about 40 MB. The game's map with its share of `Lighting.tfc` is 26.7 MB, so the rest of
  the difference is what the project added.
- **Which builds.** Any build is larger by what it changes; the ones that stand out relight many atlases (a light
  added, deleted or moved near many pieces, a changed sun) or hold many copies. Builds of small edits on URB_Bar
  are 18 to 21 MB.
- **Tried** (a greedy LZO1X compressor in plain Python, not in the repository; its streams decode with
  `tools/upk/lzo1x.py` to the same bytes): the map's 498 literal blocks of 128 KB, 61.1 MB (some lie in the game's
  own chunks, where an edit touched them), come to 23.9 MB in 3.4 s in one process, the file to 39.9 MB; the build
  took 262 s. The game's own blocks are better left: the same compressor on every block of URB_Bar gives 17.6 MB
  against the game's 16.8 MB. The game's executable also carries zlib 1.2.3, which would give 32.4 MB in 1.6 s with
  every block re-encoded; no map of the game is stored that way, and it was not tried in the game.
- **Fix to make.**
  1. An LZO1X compressor (`tools/upk/lzo1x.py` beside its decoder), used in a last pass of the Build over the blocks
     still literal, so no stage's edit method changes. The game reads the result as it reads its own maps.
  2. In that pass, zero the bytes nothing reads before compressing: no offset moves, and they then cost almost
     nothing.
- **Not the cause.** The texture memory a battle holds is F-151's matter (every mip of a texture inside the map is
  resident) and does not change with how the file is stored.
- **Fix.** An LZO1X compressor in plain Python, `lzo1x.compress` (greedy, a dictionary of four-byte sequences, the
  library's skip-ahead; only the forms the library writes, M2 to M4, and its end-of-block rule), and a pass,
  `package_edit.compress_written`: every literal block compressed, the smaller encoding kept, the game's blocks and
  the summary copied, the chunk table written again, the file read back block by block. The Build's last stage runs
  it on every package of the folder, full and quick builds alike (`compress`; `--no-compress` on the command line
  only; the manifest's `compressed`), with the bytes nothing reads zeroed first (F-274). Export map pack compresses
  the packages of a build that did not, recorded by the packed copies' hashes.
- **Checked offline.** The compressor's streams decode with ours and with the LZO library's (minilzo in UPKUtils'
  XComLZO and DecompressLZO) to the same bytes: 931 test blocks, ParkingLot's 498 literal blocks, and five whole
  compressed maps. ParkingLot's full Build of 245 s: its map 77.4 MB to 40.0 MB in a pass of 5.0 s, decoding as the
  same Build with `--no-compress`; a quick Build 32.7 to 23.9 MB in 1.2 s. Three large built maps by hand: 86.6,
  123.5 and 99.1 MB to 33.7, 57.9 and 47.4 MB in 6 to 9 s. build_outputs.py's 14 inputs compared decoded against the
  base: every package and manifest the same.
- **In the game** (EXP-107): the compressed ParkingLot loaded, drew its relit middle, a copy and a piece of another
  map as the uncompressed build does, and saved and loaded, its compressed intro copy streamed with it.
- **Left.** The game's own blocks stay as they are (ours of them would be about 5% larger). zlib (in the
  executable) was not tried.

## Made shapes (made shells plan)

The audits behind the made shells plan's stage S0, read offline over the install's base maps with the scripts and
dated JSON in `research/evidence/made-shells-*.py`; the whole account is [made-shells-audits.md](made-shells-audits.md).

### F-295: The small scout's side shell is closed at its top; its dome's rim is the line a roof carries on from
**Read** (4 December 2026; LSmallScout_River and the other small scout maps, `gen_mesh.read` and `tools/shapes/kit.py`;
not played.)
- **The shell.** `UFO_SmallScout.MeshesRev.SSWingStructRev` (XComDestructibleActor_15 and its mirror _16 on
  LSmallScout_River) has three open edges, the outer skin's (1,260 long), the inner wall's (910) and the rim's end
  (168); each is closed by the shell's own other faces within 4 to 8 units, or by the ground. Its top is no open edge
  to build from.
- **The dome.** `UFO_SmallScout.Meshes.SSRoof` (XComLevelActor_90) is an open sheet whose rim lies on the shells' outer
  skin a little below their crest, 0.2 to 8.8 units off it (2.3 in the middle), for 525 units. From there it rises at
  about 50 degrees for 30 units, then 36, 28, and 14 by 200 units in.
- **The seam.** The dome restarts its texture at the rim (v 0.96 over skin near v 0.85) and the seam is hidden by the
  rim's overlap, not by matching textures.
- **What follows.** A made roof carried on from a side shell carries on from that rim line with the dome's first
  stretch of profile, leaving the shell's crest and flap under it, as the game does (the plan's experiment E1).

### F-296: The game's hull pieces are met by their simple collision only
**Read** (4 December 2026; every mesh placed by the four ship kits and the 97 base maps' donor meshes; not played.)
- No hull mesh of the small scout, large scout, abductor and supply ship kits saves `UseSimpleLineCollision` or
  `UseSimpleBoxCollision` false, so a colliding hull piece is met by its convex hulls and boxes, for line traces and
  swept boxes alike (F-83's reading of the flags). The one exception is the alien base's `alienIndusWallMain` (all
  three false).
- Of 3,035 donor meshes over the base maps, 30 save line and box false, most of them flat things on the ground.
- **What follows.** A made shape saves both flags true whatever its donor's (made shells plan 6.3), so it is met as
  the game's hulls are; experiment E2 tries a shape whose hulls and triangles differ.

### F-297: No donor mesh is in every base map
**Read** (4 December 2026; 61,831 placings of 3,035 meshes over the 97 base maps that the made ground rule would take
as donors; not played.)
- Every base map has donors for a made shape, but no one mesh is in all of them: three cover all by some placing (the
  sky dome, LDKit2's 1x1x1 block and the construction kit's `CFloor_864`) and nine by plain placings.
- **What follows.** A made shape's donor is taken from the map it is built into, a plain placing first (the prefab
  test stage CB2_MP_Blank has 17 placings of `CFloor_864`, `XComLevelActor_1` first).

### F-298: The game's large pieces carry 1 to about 20 collision elements
**Read** (4 December 2026; the collision of every large piece in the ship kits and the high ground; not played.)
- Ship hull pieces 1 to 19 (middle 1 to 3); one-piece roofs and ceilings 16 to 44; the high ground's plateau pieces 1
  to 16 (middle 5, mostly boxes, not hulls); the blocking rocks 3 to 13; the branch ramps one hull each; other large
  pieces at most 50.
- **What follows.** The range a made shape's element count is set beside, and the counts experiment E7 tries (F-293
  is why the count may matter).

### F-299: The ships' hull materials are band sheets
**Read** (4 December 2026; the UVs of the four ship kits' pieces by material; not played.)
- On the roots ALIEN_Exterior, ALIEN_Base, ALIEN_Base_Tint and ALIEN_Base_NoLMSPC the hull materials are laid as strips
  across v, repeating along a run every 280 to 380 units on the small scout (`UFOIndustrialTileComboScout`'s four bands:
  v 0 to 0.254, 0.273 to 0.469, 0.500 to 0.691, 0.715 to 0.984). The kits' floors and glass tile instead.
- Curved hull pieces sweep v without a break, so the bands found are clusters of use, not cut lines.
- **What follows.** A made part carried on from a piece takes that piece's own v from its section; a band catalogue
  is for a part that stands alone.

### F-300: The game's tall and blocking rock pieces are scenery outside the tile grid
**Read** (4 December 2026; audit A7, 1,903 placings of the high ground's 31 meshes on 28 of the 97 base maps,
`research/evidence/made-shells-high-ground.py`; the account is [made-shells-ground-audits.md](made-shells-ground-audits.md);
not played.)
- All 52 tall pieces and 116 of the 117 blocking pieces lie wholly outside their map's tile grid, and so do a third of
  the plateau and mud placings. Nothing in their flags keeps them from being stood on: they are out of reach.
- **What follows.** A made ground shape meant as a backdrop takes the scenery role (collision none) or stands outside
  the grid; one inside it is walked.

### F-301: The game's one-level plateaus are climbed onto: the bake links their tops to their feet
**Read** (4 December 2026; audit A7, the baked links of the 28 maps; which unit takes which link not read; not played.)
- 4,273 ClimbOnto links (rise 44 to 85, median 64) lead onto plateau tops and 1,506 onto mud tops; 2,266 JumpUp and
  2,262 WallClimb links (rise 79 to 256, median 128) onto two-level ones; 702 plain. 513 of the 968 plateaus are
  reached by a typed link. The branch ramps take 1,550 plain links up onto their tiles (rise 24 to 80) and 285 off
  them onto plateau tops.
- **What follows.** As F-129 found for a made block a storey high, a made top one level high is climbed onto as the
  game's are; a top meant to be reached by its ramp alone has to be higher, or kept from the climb (experiment E11).

### F-302: The game's ground is drawn up to about 10 units off its collision at tile middles
**Read** (4 December 2026; audit A7, the plateau pieces' drawn tops against their hulls and the baked floor; not
played.)
- The baked floor is the collision's top (median 0.0, more than 4 units off on 3.6% of tiles), while the drawn top is
  more than 4 units off the collision at 37% of plateau tile middles (25% at scale 1; Piece02 on 42% of its standable
  ground). The plateaus collide by about 5 hulls each (3 to 11), all with both simple-collision switches on (F-296).
- **What follows.** The made shells plan's limit P10 (drawn ground within 4 of its collision) is stricter than the
  game's own pieces.

### F-303: A branch ramp's drawn surface lies 3 to 12 units off its single hull
**Read** (4 December 2026; audit A7; not played.)
- BranchRamp_A, B and C each collide by one convex hull; the drawn walking line is 3 units over it (A: 14.5 degrees,
  232 long, 60 high, 1.9 tiles clear), 12 over (B: 9.5 degrees, 571, 96, 1.7 tiles) and 6 under (C: 20.8 degrees,
  416, 158, 2.1 tiles). 78% of their tiles carry the sloped flag and none has cover.
- **What follows.** The grades, widths and flags a made ramp along a rise is set beside.

### F-304: The high ground's faces carry their own UVs at the top's density
**Read** (4 December 2026; audit A7; not played.)
- Tops are mapped from above on Piece02 to 05 (76 to 91% of their top area); Piece01, 07, 08 and 09 have no top
  mapped so. Faces are mapped neither from above nor as a box, at the same units a repeat as the top (Piece03: 260 on
  top, 261 on faces), stretched 1.1 to 1.2.
- **What follows.** A made rise maps its tops flat and its faces along the face, at one density.

### F-305: RockPlateaus_Ground draws rock on faces and grass on tops from one instance; no forest ground instance draws its Rock layer
**Read** (4 December 2026; audit A8, the material instances the high ground draws with and their shaders' programs,
the painted colours of 958 placings on 21 maps; `research/evidence/made-shells-paint.py`, catalogue
`tools/bake/looks/paint.json`; not played.) Extends F-167.
- The ENV_ForestGround family (RockPlateaus_Ground, its CherryBlossom, StoneyPlateaus_Ground, RockPlateaus_Mud,
  RocksRiver_VertPaint) takes Dirt as its base, mixes Grass in by saturate(2 R - Dirt.a) and Leaves by
  saturate(Leaves.a G), on one UV channel. Its Rock_DifNrm switch is off on all five, so their Rock texture is never
  sampled.
- RockPlateaus_Ground's Dirt layer holds a rock texture (RockA_DIFF): its painted colour gives rock 0.11 of the colour
  on level ground and 0.55 to 0.57 on faces, grass 0.77 on level ground. A layer's name says nothing of its texture
  (RocksRiver_VertPaint's Grass is a mud).
- SnowForestGround takes rock as its base, snow ground by red and snow by smoothstep(G Top.a); GroundForest_Dirt has
  the same structure. TreeBark_A, TreeSplinter_A, GroundForestDirt_A and RiverMud_A_DIF are single textures.
- **What follows.** Rock on a made rise's faces under grass comes from RockPlateaus_Ground by red near 1 on level
  ground and 0.3 or lower on faces; experiment E12 tries it beside RocksRiver_VertPaint.

### F-306: The cliff kit mixes its layers by a mask on the lightmap channel, not by paint
**Read** (4 December 2026; audit A8; not played.)
- ENV_TerrainCliffKit (rockBlockingPlateform1 to 3, RockPlateauMud_TallPiece_02, RockC) lays its grass by
  BlendZ_Mask read on UV 1, the lightmap channel of those meshes, and needs two UV channels.
- **What follows.** A made mesh's second channel is its lightmap's, so the kit's mask can't be reused on it.

### F-307: A made shape copied from a hidden donor was hidden in the battle
**Verified** (4 December 2026: EXP-111's first map, readback `getall XComLevelActor bHidden`; its second map
after the fix.)
- **Seen.** On the S0 join's prefab test none of the three made shapes was drawn, neither the roof, the probe nor
  the vault. Their actors read `bHidden = True`, and so did the blank stage's own floor plates; the shapes' collision
  still bent the move range round them.
- **Cause.** A made shape is written on a copy of a plain piece. The blank stage hides its floor plates, which is
  where the shapes took their donor (CB2_MP_Blank `XComLevelActor_1`), and the copy kept its donor's `bHidden`.
- **Fix** ([native_copy.py](../tools/bake/native_copy.py) `show_copy`): a made shape's or ground shape's copy is
  written shown, whatever its donor was. On the second map every made shape's actor read `bHidden = False` and drew.

### F-308: The battle meets a made shape's collision pieces, not its drawn triangles
**Verified** (4 December 2026: EXP-111, the probe on the first map, its panel drawn on the second.)
- **Seen.** Three places, each made to tell the two apart:
  - A panel with no collision, drawn on the second map. A soldier walked straight through it with no cover
    (`m_bInCover` False, value 0), and an alien behind it was shot at 100 per cent.
  - A box of collision with nothing drawn. A soldier beside it had cover 50 on its side (flags 0x101), the path
    went round it, and an alien behind it was not offered as a target.
  - A vault with its collision. It was walked into by its open end, and from inside the path went out by that end
    rather than through a side; there was cover 50 inside along both walls.
- **What follows.** A made shape's collision pieces are what moves, cover and sight meet; its drawn triangles count
  for nothing there. A shape's hull must follow what is drawn, as the play checks' P4 measures, and F-296's
  simple-collision rule holds for made shapes too.

### F-309: A path given by its points shaded in flat facets along it
**Fixed** (4 December 2026: EXP-111's second map, E1c; not played again.)
- **Seen.** The made roof follows the scout's rim, a path of 30-odd points along a curve. It was lit in hard facets
  across the path, one tone to each run, with the highlight filling whole facets. The shell's skin beside it shaded
  smoothly.
- **Cause.** Every path point not rounded was a mitre (a crease): each run kept its own normals and its own lightmap
  chart. A profile's points, by contrast, are smooth where the line turns by 30 degrees or less.
- **Fix** ([made_shell_sweep.py](../tools/bake/made_shell_sweep.py)): a path point left without a corner is smooth
  where the path turns by 30 degrees or less (`SMOOTH_ANGLE`, the profile's), and a mitre beyond that.
  `corner: 'smooth'` and `'mitre'` say it outright. Across a smooth point the normals are shared, the texture runs
  along the middle line and the chart goes on. A closed path that is smooth where it starts takes the repeat nearest
  its skin's that goes round a whole number of times, so the texture meets itself (the ring's join, T4).

### F-310: A made shape's lightmap was squeezed to its donor's atlas
**Fixed** (4 December 2026: the shape checks' L2 on EXP-111's second map; not played again.)
- **Seen.** The checks found every made shape lit at about half the game's pieces' density beside it: 0.09 to 0.10
  texels a unit against 0.21 to 0.23. The ring's three meshes were down to 0.000 to 0.015. Each ring mesh's lightmap
  was 1 by 64 texels, its charts under a texel wide, which L1 counts as charts bleeding into each other.
- **Cause.** The Build fits a made piece's lightmap rectangle into its donor's atlas, which keeps a made wall at its
  donor's density. A shape's donor is any plain piece, here the blank stage's floor plate with a small atlas.
- **Fix** ([frac_walls.py](../tools/bake/frac_walls.py)): a made shape keeps its own rectangle at its own density, up
  to the game's largest texture.

### F-311: A made vault too low inside gives no floor under it
**Verified** (4 December 2026: EXP-111's second map, E3c.) F-71's rule holds for made shapes.
- **Seen.** E3's vault (legs 24, crown 128, two tiles wide) could not be entered. The cursor at the bottom stop
  landed on its top, and no move into it was made from either open end. The S0 vault (crown 224) was walked into on
  the first map.
- **Cause.** Over its tiles' middles the arch stands about 116 over the ground, under the roughly 150 a soldier needs
  (F-71). The game gives those tiles no floor.
- **What follows.** A made shape meant to be walked under needs 150 clear over the middle of every tile in it. The
  specimen is made again taller (E3 again).

### F-312: The made roof's edge stood proud of the side shell as a lip
**Accepted** (4 December 2026: EXP-111's second map, E1b; the seam check G4 on the same build. EXP-112: the roof
made again as an open sheet shows the same ledge, and so does the game's own dome on its own map.)
- **Seen.** The made roof sweeps along the rim of the small scout's side shell. Along the whole join its lower edge
  stands out as a thin ledge, with its thickness showing; over the turn it overhangs. No sky shows through the join.
- **Measured.** G4 on the build gives the seam between the roof and the shell a step of 7.0 between near-parallel
  faces, one entering the other by 5.5, at 36 degrees.
- **Cause.** The game's own dome is an open sheet lying on the skin 0.2 to 8.8 off it, its seam hidden by the
  overlap (F-295). The made roof is a closed band 12 thick, so at the rim its edge face shows. Its rim also follows
  a hand-smoothed copy of the line (offline fit: 0.2 to 6.6 under the skin).
- **Fix to make.** Carry the section on from the shell's own edge (stage S4's `carry_on`), as an open sheet or
  thinning to nothing at the rim; then E1 again.
- **EXP-112.** The roof made again as an open sheet, smooth along its path, still stands off the skin along the
  join, with a dark strip under it, about as far as before. The same views of the game's own small scout on its own
  map (LSmallScout_River, its dome over the same side shell) show the dome lapping over the skin the same way: a lip,
  an edge proud of the skin with a dark strip under it, plates whose rims reach past the shell's outline over the
  turn. The game's rim is a little thicker and rounded. The join is the game's own kind; nothing to fix.

### F-313: A made vault's collision under its drawing takes the floor from the tiles inside it
**Verified** (4 December 2026: EXP-112's first map, E3c; the built map's stored tiles and the tile build's own
working read offline.)
- **Seen.** The L vault (legs 96, crown 200, two tiles wide, drawn about 186 over its tiles' middles) could not be
  entered. A cursor inside it offered no path, a move into it did not happen, and a soldier put inside by the
  console was moved out past its wall. The S0 vault on the same map (legs 120, crown 224) kept its floors.
- **Cause.** The game's standing-room step (research/native/cover-build.md, section 2; `tile_build.standing_room`)
  takes a tile's floor away when the tile over it is filled whole: something in that tile's middle box, 40 by 40
  round its middle and 124 to 156 over the floor's level base. The vault's collision follows its arch by straight
  chord pieces under the drawn surface. The piece over each wall's top comes within 20 of a tile's middle below 156
  (the crown's pieces start at 157.3, just clear), though the drawn arch stands 186 over the middle. The S0 vault's
  pieces stay 3 to 4 clear of the box. The built map's stored tiles already leave those 24 tiles without a floor,
  as the Build's own emulation works them out. The shape checks looked only at tiles that had a floor, so nothing
  was reported.
- **What follows.** F-311's 150 over a tile's middle is not enough: what counts is collision, in a box 40 wide round
  the middle, up to 156 over the level's base. Check F5 now asks the game's rule of a built map (`belong.lost_floors`):
  a floor a made piece takes away though its drawing stands 150 or more over it must be none. The E3 vault is made
  again with its collision clear of the box.
- **Fixed in the game** (EXP-114, 4 December). The vault made again (legs 128, crown 232, its collision clear of the
  box) was entered from its open end, a soldier standing inside at floor level, and walked round its corner.

### F-315: A made UFO's roof and crest are never drawn in the game, though their collision is there
**Open** (4 December 2026: EXP-116, the Small UFO Crescent's first baked build, a prefab test on the blank stage; the
cause not looked for yet: the work was paused.)
- **Seen.** In every shot the ship's halls and rooms were open to the sky, wherever the cursor stood:
  - in the court;
  - on the crest's top;
  - with the soldier and cursor wholly outside the ship.

  The cursor stopped on the crest's top (z 361), so the roof record's collision is built.
- **The page draws them.** The roof record (roof, crest, ceiling 12 under the roof, upper seals) is cut at 186 and
  listed on the upper floor, and the builder showed it hiding and showing with the floors as meant. The tips' tops,
  outside the building's boxes, never hid either.
- **Not known:**
  - whether the roof is built and hidden from the start, or not drawn at all;
  - whether the cause is the floor lists (a roof on the upper floor alone, with the lower floor's boxes stopping at
    194), the building's boxes made from the walkable tiles, or the mesh itself.

  The S8 corner block's made roof drew and hid as meant in EXP-114.
- **What follows.** Read the built map's actors for the roof record (hidden flags, floor lists, the cutaway volumes)
  before the crescent's next build.

### F-316: The power core copied into a made UFO gives no cover beside it
**Open** (4 December 2026: EXP-116; not looked into yet.)
- **Seen.** The game's power core (an XComCollectible, health 110, filling four tiles) copied into the Small UFO
  Crescent's core room gave cover 0 on its south and west sides.
- **Not known:** whether the game's own power core gives cover where its maps place it, or the copy lost a flag it
  needs. Read the scout's own core's flags, and the tiles' cover beside it in a game map, before the next build.

## Performance in the game

### F-293: Tall sight-blocking pieces in open ground multiply Long War v3's flank checks, so moves stutter with a squadsight soldier
**Open** (2 December 2026: a user's report of stutter on a generated farm map; the game's log read, the mission
reproduced from its save in the LWR v3 lab copy, the game thread sampled, the built map measured in eight variants.
Nothing in the editor is wrong; a report for Long War's team is kept in `private/`.)
- **Seen.** LWR v3 beta 21, a crash site on a 98 by 51 farm map built by the editor (base LAbductor_FarmOutskirts):
  frames of 50 to 82 ms for a few seconds on each move order. LWR's own timing lines (`LWRMOVE ... move timed ...
  flank sync`): 107 frames of 50 ms or more over 30 moves (0 to 2 per mission on 22 other missions), flank sync 18 %
  of move time, 1.0 ms per unit synced (0.03 to 0.27 elsewhere). Without a squadsight soldier in the squad every
  mission costs 0.00 to 0.05 ms per unit; with one 0.04 to 0.27. The one 3.7 s frame in the log was the pause menu.
- **What LWR does** (`LWRebalance.u` and LWR's `XComGame.upk` decompiled). `XGUnit.OnUpdatedVisibility` queues the
  unit (`LWRFlankSync:`); each tick `FlankSyncFlush` runs `FlankListFix` both ways for every enemy pair of every
  queued unit. For a squadsight shooter (character upgrade 3) and a target in cover that it does not see, that is
  `CanSeeActorToLocation` with line checks; `LWRFlankedBy` then calls `CanSeeActorToActor` with `bCheckRange` false,
  which beyond sight radius is line checks too ([line-of-sight.md](native/line-of-sight.md) 2.1, 2.4), from the
  default place and each step-out. A blocked line leads on to more step-out combinations. The logging helper
  `FlankNote` repeats the sight test for each pair it has not logged (`FlankRecordCheck`). In the slow frames all 21
  to 26 units were queued at once.
- **Where the time goes.** The game thread sampled over three moves: the sight line check (0x619670) is on the stack
  in 9.6 to 15.1 % of the samples, the flank sync's share of move time by LWR's lines 10.2 to 15.5 %, and the check
  never shows while idle. Inside it: 69 % the per-actor collision test (the component's `LineCheck`), 18 % the
  octree's candidates (every actor within 0.6 times the line's length of its midpoint), about 8 % the filter.
- **What the map adds.** The same save and moves, ms per unit synced: as built 0.90 to 1.24; without the Build's
  1,204 rebuild volumes 1.04; without its 97 short hay bales 0.87; without its 44 tall ones (`HayBaleTall_A`/`_B`,
  121 and 124 high) 0.45; without every bale 0.44; with only the base map's own pieces 0.38. The tall bales,
  scattered as cover in open fields, are the map's whole surcharge; the short ones block no sight (64 high) and cost
  nothing.
- **Not their triangles.** Every hay bale mesh is met triangle by triangle in line checks (`UseSimpleLineCollision`
  False), though its BodySetup holds one box hull equal to its drawn bounds. Switching that flag on changed nothing:
  three sessions at 0.89, 1.19 and 1.25 against five of the built map at 0.90 to 1.24, alternated. The tall bales
  cost by blocking long sight lines.
- **Timing on the test PC.** Sessions of one file land at about 0.9 or about 1.23 ms per unit whatever the file; the
  level changes between sessions, never within one (perhaps which kind of core the game thread runs on; not
  tested). A variant needs several sessions to be compared.
- **Census.** Of the 5,299 meshes on the level pieces of the editor's 151 donor maps, 33 are met by their triangles in
  line checks (521 of 95,432 pieces): the four hay bales, flat decals and stains, and a few large pieces (a silo, a
  windmill, a semi cab). A ray test against triangles and body tells the hay bales (95 to 100 % alike) from the rest.
- **A wall's collision count** (EXP-113, 4 December). A made wall 288 high met by 1, 20 or 200 collision boxes cost
  the same: 0.018, 0.018 and 0.020 ms per unit over three sessions each. That is 50 times under this map's levels,
  because the eight Sectoids stood behind the wall in no cover and no soldier saw them, so the costly checks for
  unseen targets in cover were probably never asked. The count is not ruled out where those checks run.
- **Cause.** Long War v3's flank sync repeats the same sight tests for pairs whose answer cannot have changed, and with
  a squadsight soldier those tests are line checks across the map; every tall sight-blocker standing across long
  sight lines multiplies them.
- **What it reaches.** LWR v3 battles with a squadsight soldier, on maps with many tall sight-blocking pieces in open
  ground. Not LWR 2.x or plain EW (no flank sync).
- **Way round it.** Fewer tall sight-blockers scattered in open ground: low cover there (short bales). Turning their
  sight off would change play.
- **Long War's side.** Changes that keep the results: remember each pair's result until one of its inputs changes
  (the two tiles, the units' cover and flying states, the shooter's step-out tiles, a counter of tile rebuilds); the
  diagnostics behind a switch; the queue spread over frames with a flush before any read; squadsight asked only about
  enemies the squad sees (if nothing reads an unseen alien's flankers); a list of units for the loops.

## Toolchain

### F-450 · A made shape's cached facts did not name the DXT1 encoder, and the test meant to catch it checked nothing

**Fixed** (18 December 2026, offline; no game run needed: what the game is given did not change). The made shapes'
store names an entry by the SHA-256 of the code that makes it (`made_store.code_digest` over `SOURCES`), so a change
to that code makes the entries again. `made_shell.check_skin` imports `material_make` inside a function, which
imports `dxt1`; `dxt1.py` was not in `SOURCES`, so a change to the DXT1 encoder alone would have served entries made
by the old one. `test_made_store.py`'s check of the list read the modules a subprocess loaded by splitting its output
on spaces, so in a checkout whose folder holds a space it matched nothing and passed. The check now reads the lines
whole, requires `made_shell.py` among them, and holds `SOURCES` to `made_shell.py`'s whole import closure, imports
inside functions included; `dxt1.py` is in the list. The asset library's derived cache
(`asset_model.SOURCES`) is held to its imports the same way.

### F-422 · One edited layout can serve another layout's Council missions

**Verified on Research Outpost** (17 December 2026, [EXP-177](experiments/EXP-177-paired-council.md)).
The original record's display name and ship type select the mission while `Name`
selects the edited package. Keep its original family, mission level and patch
selection. Asset Recovery needs its own regular Outpost dropship flight.
Rescue keeps the exit separate from the soldier starts in the same prefab.
Both missions reached victory through the campaign with console assistance.
The [layout list](../tools/viewer/council_pairs.py) covers seven mission records
on five maps. The other four layouts have package and configuration checks only.

### F-420 · The LWR squad loadout description comes from the mission name

**Verified** on the LWR 3 squad screen (17 December 2026,
[EXP-176](experiments/EXP-176-new-map-loadout.md)). The last digit of the mission's display name
selects one of ten shared Area of Operations texts. The title and picture are separate. Changing
the ending from `|0` to `|8` on a copy changed Commercial District to Railway. Leave the ending
alone by default. Keep the ship words and bomb marker intact when choosing a description.
Each new name can affect saves that refer to the old name.

### F-419 · Custom New map dimensions and later grid changes

**Verified** in the editor and built packages (17 December 2026,
[EXP-175](experiments/EXP-175-new-map-sizes-and-missions.md)). Starter floor pieces span
9 × 9 tiles. A partial edge still needs a whole piece. Expanding inside its remaining area
can reuse that piece. Shrinking the play area preserves the project's placements and source.
When lowering the grid, refit the cursor volumes to the new height. Separate the lighting
of any extra floor pieces before baking. Abduction stays in the generated source as the
template even when the project selects only Terror. These are package and editor checks.

### F-418 · Shadows on repeated starter ground planes

**Fixed** (17 December 2026, [EXP-173](experiments/EXP-173-new-map-battle.md)). The expanded
stage copied the original ground plane's lightmap coordinates. Relighting one plane repeated its
shadows on empty ground nine tiles away. The [bake](../tools/bake/starter_lighting.py) now separates
duplicate readers in the working copy. All 49 planes of a 63 × 63 layout had independent rectangles.
The source digest stayed unchanged. The final battle showed no repeated dark marks.

### F-416 · An empty scene on the blank stage retains multiplayer content

**Verified** for the independent LWR 3 Abduction starter in
[EXP-174](experiments/EXP-174-relay-yard-campaign.md) on 17 December 2026.
The original test was [EXP-169](experiments/EXP-169-new-map-foundation.md), offline.
Quick Build on `CB2_MP_Blank` at 54 × 54 × 12 with all 22 scenery actors deleted gave a fresh
export with one level volume and one light. All 22 actors remained stored outside the live list.
The equipped level had six soldier starts and four cursor volumes alongside the twelve original
spawn points. Selecting just Abduction produced one Abduction record with the multiplayer
map's family. No Skyranger was found. A grounded version stripped of the five test props kept
the same spawn and identity constraints. Check the minimum live and stored dependencies, landing,
campaign selection and saves before using a derived package as a single-player starting map.

[EXP-170](experiments/EXP-170-reusable-stage.md) kept the ground and equipped the level
before removing the twelve multiplayer points, their two prefab instances, two vehicle prefabs,
two markers and the original pod. The 54 × 54 × 12 source kept six soldier starts, four cursor
volumes and 2,916 floor cells. A fresh workspace reproduced the same package digest. Adding a
two-floor platform then gave the same floor membership and tile counts as building the edit
directly on stock. A cleared campaign control also had twelve multiplayer points. Their presence
alone cannot diagnose a play failure. The trimmed stage still needs a verified landing and
encounter setup. No campaign was run.

[EXP-172](experiments/EXP-172-independent-starter.md) checked all nine sizes of the experimental
New map recipe and reproduced its largest package in a fresh workspace. A baked build retained a
foreign crate, one light and a single independent Abduction record. The Additional planners kept the
new family in rotation and refused Replace. There is still no landing intro. Deployment, encounters
and campaign saves need game checks.

[EXP-173](experiments/EXP-173-new-map-battle.md) added a real ten-actor landing, retained the
six soldier points and gave the map a private intro in stream slot zero. In LWR 3 direct battles,
both the Skyranger and Rope cinematics completed and the six soldiers deployed at the requested
zone. A move, alien activity and XCOM turn two succeeded. The rope branch followed the second,
east-facing zone. Campaign selection, extraction, mission completion and save recovery remain open.

[EXP-174](experiments/EXP-174-relay-yard-campaign.md) then verified rotation and a turn-two
reload on a 63 × 63 Rope map. Combat continued through turn nine. On a separate copy of the
save, the lab command to defeat the aliens triggered the victory screens, squad debrief and
rewards. HQ reflected the four additional scientists and saved again. This leaves evacuation,
an unaided win and wider campaign coverage outside the evidence.

### F-415 · Two bare stream names hide Research Outpost's extraction level

**Verified** (17 December 2026, [EXP-168](experiments/EXP-168-research-outpost-extraction.md), formerly KB-102).
On LWR 3.00.00, [slot_streams](../tools/viewer/mapsini.py) used to see only the quoted patch
on the Covert Extraction record for `URB_ResearchOutpost_EWI`. The game also loads
`CIN_FastropeIntros` and `URB_ResearchOutpost_CovExt`. Quoting those two names in
a test copy restored 41 objects, five wave sets and a landing in a fresh export.
[Build](../tools/editor/build.py) and [Play](../tools/viewer/installs.py) also looked
for literal quoted names when substituting copies.

With autosave enabled, both launches on the unchanged variant crashed in
`XComWaveSystem.UpdateSetEventLinks` on stale events from the fast-rope intro. Its
map switch goes straight to the stop event for the unknown variant name. Giving
the variant its own case restored the six-second intro and player control twice
with the original extraction level. Omitting just that pack record also worked.

Export 60 reads both spellings and the writers now substitute the same names.
The editor-built pack passed the same campaign check, including a moved radar,
the shared intro, tactical autosave and squad selection. Earlier builds and packs
need rebuilding from a refreshed export.

### F-327: A one-storey invisible ladder would have climbed down from its foot
**Verified** (5 December 2026: found reading the exe for the invisible ladder plan, fixed before
[EXP-122](experiments/EXP-122-invisible-ladders.md), whose L8 climbed up and back). A fault the toolchain would have
had, by the game's rule.
- **Cause.** The climb's action tells up from down by where the unit starts (`IsAtBottom`). It climbs up when he
  stands below the ladder's place + 40, which a ladder can only give where `GetHeight` is over 80. A one-storey
  ladder (64) as tall as its climb would read its foot as its top.
- **Fixed.** The Build's box mesh stands 30 over the ladder's height, so the game reads `GetHeight` as the height +
  32 (its bounds grown by 1 each way): `ladders.PATH_OVER`, the twin `pathHeight`. The compiler and the page count
  its ends at that height, so a one-storey climb reads 96.
- **Played.** L8, one storey onto an invisible floor: up onto it, and down again to its foot.

### F-325: A ladder sized taller played its donor's climb and jumped the rest
**Verified** (5 December 2026: a user's video of a built map, two drain pipes sized 2.11 as tall and one 2.13; the
fix played by hand the same night in a build of that project, [EXP-121](experiments/EXP-121-sized-pipes.md): each
of the three pipes played its climb to the top). A fault of the toolchain: the Build sized the ladder but left its
climb's length.
- **Seen.** A soldier climbed the pipe about as far as the unsized pipe reaches, then stood on the roof: the rest of
  the climb was not played.
- **Cause.** The climb moves the unit by its animations alone, with root motion: get-on, `LoopAnimations` half loops
  (a whole loop for every two, a half for an odd one), get-off; then the unit is set at the link's end
  (`XGAction_ClimbLadder`, `<lab>\reference\XComGame-decompiled`). The height (`GetHeight`, the scaled bounds) sets
  where the climb ends, not how far the animation goes. Every ladder of the game has `LoopAnimations` = its nominal
  height / 64 - 3 (the invisible ladder plan's census, 453 ladders): a half loop is one storey. A copy kept its
  donor's count. The pipes' donors are EWI_ChryssalidHive's `ARC_DrainPipeA_192` (no loops saved) and
  `ARC_DrainPipeA_256` (1): played at 192 and 256 units where they stand about 406 and 545.
- **Fixed.** The Build writes a sized ladder's `LoopAnimations` (native_copy.py `ladder_loops`, read back by
  `check_sizes`, `loopAnimations` in the copy's section).
  - The copy's nominal height is its donor's times the Z multiplier, in storeys.
  - Of the whole storeys either side of it, the Build takes the one nearer the copy's climb: the storeys from its
    foot tile to its top tile, the compiler's ends (`ladder_climb`). With no climb it takes the nearer one.
  - The count is never under no loops. A donor with no loops and under 192 tall (the game's two 128 drain pipes, the
    APC's 140 ladder) counts its height's whole storeys. A size that keeps the count writes nothing.
  - The reported pipes' roofs stand 399 and 511 over their feet. Their nominal heights are 405.7 (6.3 storeys) and
    544.7 (8.5); their climbs are 6 and 8 storeys; they get 3 and 5 loops. By the nearer storey alone the second
    would get 6 and climb about a storey past its roof.
  - The climb is not the whole rule. The game picks the get-off by a check of its own at the top
    (`DoClimbOverCheck`, native), and a ladder over a parapet climbs higher than its roof: URB_Bar's 448 ladder has 4
    loops for a roof 378 up.
- **Over a parapet** the game's get-off rises the same and drops a storey (`StopB`), so there the climb needs a
  storey more. Since 5 December the Build looks for a parapet at each climb's top, by the game's own two lines, and
  counts that storey (native_copy.py `ladder_parapets`; the census: 372 of the game's 389 ladders and pipes fit). A
  sized copy whose nominal height is the climb's whole storeys reaches that storey too. In
  [EXP-122](experiments/EXP-122-invisible-ladders.md) invisible pipes up URB_Bar's wall ended on its roof behind the
  parapet, but the game sets a soldier at the link's end whatever the count, and the get-off was not seen: the count
  rests on the exe's read and the census, not on that run.
- **What is left.** The climb still ends set at its end, up to about half a storey up or down, as the game's own
  climbs do where a roof is not a whole number of storeys up.

### F-322: Long War's map patches set a sized ladder back to its own size when the battle loads
**Verified** (4 December 2026: [EXP-119](experiments/EXP-119-sized-doors-ladders-bodies.md) runs 1 and 2). A fault
of the toolchain, met by Long War Rebalance's patches.
- **Seen.** In run 1, the two sized ladders were drawn and climbed as their unsized selves. The game read both clones
  at DrawScale3D (1, 1, 1.001), where the built map holds (1, 1, 0.8) and (0.5, 1, 1).
- **Cause.** patch_bar's script, run when the level loads, takes every actor of archetype `ARC_LadderMetalA_448` or
  `ARC_LadderVehicleA_256` and sets its DrawScale3D to (1, 1, 1.001), to have the ladders registered again
  ([EXP-03](experiments/EXP-03-patch-in-game.md); patch_farm sets 1.0001 on its kinds). A copy keeps its donor's
  archetype, so the script finds it too.
- **Fixed.** The Build puts a ladder's size on its mesh components' Scale3D, which the script leaves alone, and keeps
  the actor's DrawScale3D the donor's (native_copy.py `mesh_sized`, `mesh_scale`; read back by `check_sizes`;
  `meshScale3D` in the copy's section). It applies only where every component stands at the actor, as the map's
  ladders do. In run 2 the actor read (1, 1, 1.001) again:
  - the ladder sized 1.15 as tall was drawn rising above the parapet, and gave no climb to the roof (the compiler's
    `ladder-climb` warning had said so);
  - the one half as deep climbed to the roof.
- **What follows.** With the actor unscaled, the climb's points are 76 along the ladder's facing and its height plus
  8 up, its height (GetHeight) being its component's scaled bounds'. The compiler counted them so. Two others did not:
  - the bake's link predictor put the offsets through the scaled matrix; now tile_links.py `ladder_points`;
  - the page's end marks took the unsized height; now ladders.js `ladderHeight` with the size.
  Whether the game scales the points with a scaled actor is still unseen: no map scales one
  (research/native/ladder-links.md).

### F-321: The pose rule called a fracturing piece mirrored across a tile line off the grid
**Verified** (4 December 2026: found while making [EXP-118](experiments/EXP-118-mirrored-bar.md)'s project, fixed
before its run; check 4 played the mirrored walls). A fault of the toolchain.
- **Seen.** URB_Bar's bar mirrored whole across x = -432 (a tile middle): the compile warned 35 of its fracturing pieces
  off the grid, and the page showed their Off the grid chip.
- **Cause.** The rule (compiler `grid_move`, poserule.js `gridMove`) measured a pose as a move of the original's pivot
  by whole tiles and quarter turns. A mirror moves a pivot by twice its distance from the plane, rarely whole tiles,
  though the piece's tiles map exactly onto tiles.
- **Fixed.** With a size the rule works on the full move M = A(pose) · K · A(source)⁻¹. A mirror keeps the grid when
  M keeps up up and maps the tile grid onto itself (quarter turns, mirrors across tile lines or tile middles); any
  other size never does, and the warning then names no nearest pose. The page's twin and the gizmo's grid snap take
  the size too. Shared cases: `pose_rule_cases.json`, seven of them sized. In the run, a mirrored fracturing wall broke
  where the grenade hit and its tile was open floor afterwards.

### F-320: A ladder mirrored by place and facing kept its facing and stood off the mirrored wall
**Verified** (4 December 2026: found offline while making [EXP-118](experiments/EXP-118-mirrored-bar.md)'s project,
fixed before its run; check 3 climbed it). A fault of the toolchain.
- **Seen.** In the mirrored bar's state, `XComLadder_3`, against the west wall facing it (yaw 0), was mirrored to
  (816, 336) still facing +X, away from the east wall.
- **Cause.** Mirror moves a door, ladder or physics asset by place and facing, flipping its own axis nearest the
  mirror's normal. A ladder's mesh stands ahead of its pivot, against the wall it climbs (18 to 48 units on URB_Bar).
  For a ladder facing a wall parallel to the plane, the flipped axis is its facing, so the facing came out unchanged
  and the ladder stood 66 to 96 units off the mirrored wall. A door's leaf is centred on its pivot (within 3 units),
  so a door lands in its mirrored frame either way.
- **Fixed.** A ladder flips its own Y or Z, as a light does (mirror.js `mirrorPlace`), so its facing is reflected.
  Browser check `mirror-building`: a ladder mirrored alone, its box the reflection of its box. In the run, the ladder
  stood against the east wall facing it, and a soldier climbed it to the roof.

### F-317: The Build read a piece placed by its archetype as unturned, or at the map's origin
**Fixed offline** (4 December 2026: found going through the Build's reads of a pose after F-108; measured on the
installed URB_Bar and URB_PoliceStation and over the 52 maps of the cache; no game run needed it). A fault of the
toolchain: F-108's, in the rest of the Build.
- **Seen.** A placed actor saves only what differs from its archetype. On URB_Bar 92 level actors take their Rotation
  from it: 64 destructibles (the stool `XComDestructibleActor_100`, yaw -24576), the sedans' glass
  `XComFracLevelActor_42` and `_50` and the street lights `StaticMeshActor_11`, `_35` and `_37` (a quarter turn,
  -16384), 16 emitters, the landing's six soldier points and its player start. On 21 of the 52 maps destructibles take
  their Location from it too, and level actors on 20 (URB_PoliceStation's `XComFracLevelActor_58` and
  `XComDestructibleActor_161` take both). No volume and no Kismet location action does: 257 volumes have an archetype
  of the map's own, and none takes a pose from it.
- **What the Build read.** The export reads a pose through the archetype (`Package.effective`), so the editor, the
  project and the compiler have the true one. The Build read many with `Package.own`, which gives none: a box at the
  map's origin or unturned, a move started from no turn. `XComFracLevelActor_42`'s box at its own pose is [100, 315,
  -740, -502, 67, 104], where the map has it [19, 257, -692, -477, 67, 104]; `StaticMeshActor_11`'s x and y [-2665,
  -2121, -2721, -2655] against [-2427, -2361, -2961, -2417].
- **What a user could have met**, in a Build of a project that moves, deletes or changes such a piece (on most maps
  the props and fracturing glass that prefabs placed):
  - a moved fracturing piece's fragment columns (a car's glass) carried by a turn it never made, so their boxes no
    longer lay over the copy's fragments;
  - effects carried with a moved piece turned on from no turn rather than their own; a copy given no turn (the copy
    tool's `--copy`) built unturned, its tiles seeded where it does not stand;
  - a building edited in place or made: the piece's box at the origin or unturned, so the floor rule left it off the
    floor it stands in (`XComFracLevelActor_58` stands in `XComBuildingVolume_2`'s floor 1, which the map lists it on;
    at its own pose no floor took it), and it would not hide with that floor; a copy of one was listed in its
    building's cutaway as though its original stood in no floor;
  - the map's own landing moved by a zone: its player start's and soldier points' turns read as none, the player start
    turned from 0 by the zone's turn (17,824 off on URB_Bar), a soldier point given the turn 0 left at its archetype's;
  - tiles worked out again under a wrong box: a prop built broken where it stands (URB_Bar's sedan
    `XComDestructibleActor_136` and its glass), a piece whose flags or blasts change in place, a landing taken out, a
    hidden piece given no box (the copy tool's hides; the editor's carry their boxes), a break group's member listed
    in a made wall's columns;
  - smaller: a building floor's emitters kept or dropped by a place read at the origin, a made wall's even light taken
    from another piece, a grown map's ground plane laid unturned beside a turned one, the squad's places and a based
    player start's relative place from a base read at the origin.
- **Fixed.** One reader of where the map places an actor, `native_copy.placed_pose` (`Package.effective`, as
  `stream_copy.pose` read for F-108; the stream copy reads through it now): every read of a pose for a box, the start of
  a carried move, a base's place, a nearest piece or a template's place goes through it (native_copy's hide boxes, the
  copies' poses for their columns, heights and effects, a copy's kept turn, a van's volumes, flags and blasts in place,
  a break group's boxes, a clear's keep-outside, the diagonal carry and the parts' distances; `buildings.piece_box` and
  the floors' emitters; `prop_state.state_box`; `native_effects`; `native_spawns`' bases, take-out boxes and the lane's
  start; `shell.py`'s squad places, scenery and ground plane; `frac_walls.even_light`), and
  `scene_metadata.landing_metadata` reads a landing actor's place and turn through the archetype (`savesRotation` still
  says what it saves). What the Build writes still asks what an actor saves: a turn that does not change is left to the
  archetype (stream_copy, native_spawns' landings and lane), and the lane's read-back reads through the archetype. Code
  that reads volumes alone is left as it was: no volume of the game's maps takes a pose from an archetype, so its own
  pose and the archetype's agree.
- **Checked** offline, each test failing before the fix: `test_native_copy.PlacedByTheirArchetypes` (the reader
  against the export's pose; both sedans' glass moved on URB_Bar and read back: the hide boxes, the copies' turns,
  tiles and columns), `test_building_edits.PlacedByItsArchetype`, `test_native_spawns.BarMoved` (the player start's
  turn), `test_native_effects.CarriedTurnedByItsArchetype`, `test_prop_state.InTheMap` (the sedan's and its glass's
  tile boxes). Not tested on its own: the diagonal carry and the parts' distances, which take the same reader.
- **In the game** nothing was played: what changed is where the Build puts boxes, columns and turns, which the tests
  read back against the pose the game reads.

### F-235: A baked Build of about 580 copies or more passes the command line's length when it starts the relight
**Fixed** (found 27 November 2026 from a build report of editor 0.7.2 on Act1_IntroLevel, the project's revision 26;
rebuilt on main offline: the full Build stops the same way, the quick one completes. Fixed 28 November, checked
offline; no game run, since the relight gets the same arguments by another road).
- **Seen.** The Build stops in `native_copy.py` (making the edit in the map, `build`, line 3546 in 0.7.2) at the
  `subprocess.run` that starts `relight.py`: `FileNotFoundError: [WinError 206] The filename or extension is too
  long`. Windows' `CreateProcess` takes at most 32,767 characters of command line.
- **The command.** `relight_command` names each copy on the command line: `--native-copy <copy>=<source>` for a
  copy of the map's own pieces and `--foreign-copy <copy>=<staged>` for one from another map, about 53 characters
  each. Only pieces with a mesh are copies here (in the report 472 `XComLevelActor`s, 81 destructibles, 13 static
  meshes, 13 physics props, 9 fracturing pieces and a ladder); effects and sounds are not. The report's revision
  makes 589 (537 and 52): its relight command is 32,908 characters as logged, 32,922 with the quotes round its seven
  paths with spaces, and 33,160 here. The hidden pieces go in a file when there are more than 100
  (`CASTER_ARGS`, `--remove-caster-list`; 522 here), so do the lights a clear takes, and the light edits go in a
  JSON file; the copies have no such file.
- **Why this project.** It moves Act1_IntroLevel's two buildings with floors whole, and every piece in them is a
  copy. Its revision 17 (the KB-29 reports) makes 574 copies: rebuilt here with KB-29's workaround, its relight
  command was 32,367 characters and the Build completed. Revision 26 adds 17 pieces and 10 edits of the map's own,
  and the 15 more copies take it over. The limit falls between about 575 and 600 copies, by the names' lengths and
  the length of the install's and the builds folder's paths (about 1,700 characters of the report's command are not
  copies).
- **Quick builds.** A Build with Bake the lighting off runs `native_copy.py` without `--bake`, so with no relight:
  the report's revision builds that way here.
- **The same pattern elsewhere** (read from the code, not run): the relight's `--moved-in-place` for each moved
  landing piece with a mesh (a few), `shell.py`'s `--floor-off` for each piece whose floor flag is off, and
  `stream_copy.py`'s `--hide` for each hidden piece of a streamed level. Each item is an argument of its own, with no
  file past a threshold.
- **What a fix needs.** The copies (and the other lists that grow with a project) passed in a file, as the hidden
  pieces already are past 100; a test that builds the relight command for some thousands of copies and checks that
  it stays well under 32,767 characters.
- **Fix.** Always a file, by argparse's own `@FILE` (each line of the file one argument): `relight_command` writes
  every per-piece argument (`--native-copy`, `--foreign-copy`, `--fresh-copy`, `--remove-caster`, `--remove-light`,
  `--moved-in-place`) to `<out>/<variant>.relight-args.txt` in the build's `lit` folder and names it; the fixed
  arguments stay on the line. `relight.py`'s parser is `relight.arguments()`, with `fromfile_prefix_chars`;
  `CASTER_ARGS`, the two `.removed-*.txt` files and `--remove-caster-list` and `--remove-light-list` are gone.
  `shell.py` and `stream_copy.py` take `@FILE` the same way, and the Build writes their `--floor-off` and `--hide`
  lists to `shell-floor-off.txt` and `stream-hide-<stream>.txt` in its work folder (`Build.args_file`). A net:
  `procs.command_too_long`, asked by `Build._run` and before the relight starts, stops a command past 32,000
  characters with a sentence that says so, in place of WinError 206. Checked offline: a made-up state of 5,000
  copies, 3,000 hidden pieces, 150 cleared lights and a moved landing gives a relight command under 4,000 characters
  (over 250,000 before), and parsed back through `relight.arguments()` every list is as the state held it; 2,000
  pieces with their Floor off keep the shell's command under 2,000 characters, and shell.py's own parser reads all
  of them from the file. The 589-copy project itself was not at hand; the made-up state stands in for it.

### F-117: A variant replacing Commercial Alley Redux left a new campaign's first mission with no map
**Fixed** (17 November 2026, offline: `test_manager` `test_a_variant_replacing_the_first_missions_map_takes_its_record_name`
and `test_a_packs_scripts_give_the_first_missions_name_to_the_variant_that_replaces_its_map`; not played).
- **Seen.** A user installed a map pack with its `Install.cmd`: 15 maps made with 0.5.2, each replacing its
  original, one of them a variant of `URB_CommercialAlley_EWI`. A new campaign's first mission didn't start.
- **Cause.** The first mission asks for its map by the record's DisplayName,
  `URB_CommercialAlley_EWI (Commercial Alley Redux) |0` (`XGGeoscape.TakeFirstMission` calls `DetermineMap`, EXP-03),
  although that record is in rotation. A replacing variant kept the base map's DisplayName only on records out of
  rotation (council and story missions), so its abduction record took a name of its own, and replacing commented the
  original's record out. No live record had the name, and the travel falls back to `Command1` (EXP-03, route 2). The
  pack's scripts and the editor's Install in the game (Replace) both did it: both take the records from
  `installs.rotation_plan`.
- **Fix.** `installs.FIRST_MISSION` names that record (LWR's name, and plain EW's guessed one without ` |0`). In replace
  mode the variant's record that stands for it keeps that DisplayName and stays in rotation (`rotation_plan`,
  `_rotation_from_build`); the record counts as asked for by name (`byName`, `firstMission`), and the Replace
  warnings say the variant plays the first mission. Beside the original (Additional) nothing changes: the original
  keeps the first mission. The user's pack was mended by hand, with that record's DisplayName changed in its
  `pack.json`; a pack made before the fix needs the same.
- A replacing variant whose build has no abduction record left the first mission without a map too: F-118.

### F-118: Replacing commented out the base map's records for missions the variant has no record for
**Fixed** (17 November 2026, offline: `test_manager` `test_a_variant_for_other_missions_leaves_the_first_missions_record_in_use`
and `test_a_packs_scripts_leave_the_records_its_maps_have_none_for_in_use`; not played).
- **Cause.** A build has records for its project's missions only (mission types plan, D4), but Replace commented
  out every record of the base map: the editor's install by the base map's name (`_sync_off`), a pack's script by
  the `Name` field. A mission the variant has no record for lost the map altogether: harmless for a rotation
  mission (other maps serve it), but a mission that asks for its map by name found none. A variant of
  `URB_CommercialAlley_EWI` for covert extraction only left a new campaign's first mission with no map (F-117),
  and one leaving out a council mission left that mission with none.
- **Fix.** A rotation install records the base map's records its build has records for (`standsFor`, from
  `recordMissions`); only those are commented out (`installs.replaced_records`, `_sync_off`), and the others stay in
  use. An install written before `standsFor` still replaces every record of its base map. A pack lists them in
  `pack.json` (`switch`, the display names `Install.cmd` comments out; `keep`, the ones it leaves), and a pack from
  before `switch` comments out every one. The Replace warnings name the missions left to the original (and say when
  the original plays the first mission); the project manager works them out from the last build's records. The Game
  maps window marks only the replaced records.

### T-45: The game crashes as it starts when Windows sees no mouse
**Fixed in the tool** (18 November 2026, five hidden starts from 09:09, EXP-72 run 11's two among them; no EXP file).
- **What**: every hidden start from 09:09 crashed about 3.3 seconds in, before the main menu, URB_Bar's plain start
  too. `Launch.log` ends `Init: XAudio2Device initialized.` and then `Critical error ... Address = 0x11fb6b8 [in
  ...\XComEW.exe]`. DXVK's log stops before `Creating device`, and DXVK's mode options (`d3d9.modeCountCompatibility`,
  a forced refresh rate and aspect ratio) changed nothing. The same starts worked at 04:08.
- **Cause**: the dump shows an access violation reading address 0 at `XComEW.exe+0x31b6b8`. The code there is the
  client's input set-up: `IDirectInput8::CreateDevice(GUID_SysMouse, &device, NULL)`, then `device->SetDataFormat`
  without a check that a device came back. At the time Windows had no mouse and no keyboard: `GetSystemMetrics
  (SM_MOUSEPRESENT)` was 0, and the HID mice and keyboards were not present (switched to another computer, asleep or
  unplugged). So CreateDevice gave no device and the next call read through nothing.
- **Fix**: `tools/lab/hidden_game.py` counts Windows' raw input devices before it starts the game. With a mouse or
  keyboard missing it puts a stand-in `dinput8.dll` beside the game for the run (`tools/lab/StandInInput.c`, built
  into `<lab>\\bin` by `build_stand_in_input.py`). The game imports `DirectInput8Create` from `DINPUT8.dll` by name,
  so it loads that DLL first. The DLL hands every call to Windows' own `dinput8.dll` and gives a still mouse or
  keyboard (attached, never moving, no key down) where Windows has none, and writes what the game got to
  `<out>\\input.log`. Without the DLL, no mouse stops the run with the reason. The `game-test` skill says so under
  "Before a run".
- **Verified** (18 November 2026, the mouse and keyboard there, the stand-ins forced by `--stand-in-input`): outside
  the game a 32-bit check (`tools/lab/tests/StandInInputCheck.cs`) got both stand-ins and every call the game makes
  answered. In the game, URB_Bar started to turn 1 with the squad and the interface drawn; `input.log` showed the
  stand-in mouse asked for twice and the keyboard once; `goto` moved a soldier two tiles, and Escape opened the
  pause menu. A start with the devices really gone hasn't been played; the DLL takes the same path then (Windows'
  CreateDevice fails, the stand-in is given).
- A player's own game has a mouse, so this only stops unattended runs.

### T-46: In a hidden run, every load of a save with aliens in the battle crashes: DXVK's texture budget
**Fixed** (18 November 2026, EXP-72 runs 12 to 16; the mouse was a wrong lead).
- **What**: in a hidden run the game crashed about 1.4 seconds after a save's `LoadMap ... LoadingFromShell=1`, just
  after `XGBattle_SP.PostLoadSaveGame`, with an access violation, nothing in `Launch.log` and no dump: Long War's
  reload of Police Station's data recovery (runs 12 and 13) and a quicksave loaded from the pause menu on URB_Bar
  (run 14, a traced rerun, and a rerun with the mouse and keyboard there and no stand-in). The battles started and
  played; only the loads crashed.
- **Not the mouse**: the first runs had no mouse in Windows (the stand-in, T-45), and every load that had worked
  before had a real mouse, which pointed there. But the load crashed with the real mouse too, and the same load of a
  battle **without aliens** went through (run 15). Every load that had worked (EXP-70, EXP-71, the 17 November save
  checks) was of a battle without aliens; every one that crashed had aliens, and Long War's pod mutator's own pods.
  In a visible game Long War's reload of a data recovery with aliens had gone through (EXP-57 runs 2 and 4).
- **Where**: the stand-in DLL's crash log (`--crash-log`, below) named it: a thread of the game's own (not the one
  that made DirectInput) read address 0x61300001 at `XComEW.exe+0xf1331`, from code at `+0x222ee6` and `+0x300639`
  under the thread's start at `+0xed9ed8`; `edx` held 0x61300000, a block of memory no longer there.
- **Cause** [inferred from the fix]: DXVK, which the hidden runs need (T-43), keeps only so much texture memory
  mapped in a 32-bit game (`d3d9.textureMemory`, 100 MB by default) and unmaps the rest; a load of a battle with
  aliens brings in many textures at once, and a thread of the game's then read one DXVK had unmapped. Which texture
  and which thread is not read.
- **Fix** ([hidden_game.py](../tools/lab/hidden_game.py) `dxvk_config`): every hidden run gives DXVK its own
  `<out>\dxvk.conf` (`DXVK_CONFIG_FILE`) with `d3d9.textureMemory = 0`, the budget off. Also `--crash-log`: the
  stand-in DLL stands beside the game in any case and logs the run's first faults to `<out>\input.log` (thread,
  code, module and offset, what it touched, registers, the module addresses on that thread's stack).
- **Verified**: run 16, the same Bar quicksave and load with aliens, went through twice, once with the setting given
  from outside and once through the tool's own file (`Found config file: <out>\dxvk.conf` in DXVK's log; 18 units
  read back after the load). Before it every load with aliens had crashed (six of six).
- **Known gap**: with the budget off the game's textures all stay mapped in its 32-bit address space; a long
  session might run out of it. Not seen in runs of a few minutes.

### T-57: A hidden run of URB_PoliceStation's abduction record never ends the battle's intro
**Open** (11 December 2026, [EXP-137](experiments/EXP-137-patch-levels-editor-builds.md), the LWR v3 lab copy,
beta 27). Three starts by `--map` hung the same way: two of a variant built on that record and one of the game's
own map with nothing changed. `m_bTacticalIntroDone` never came (300 s waited on the control); a run with
`--crash-log` recorded no fault. The log's last lines before the repeating ones: `Failed to submit visibility
update for viewer index` 0 to 25, then Long War's `LWRDOORVIS tile rebuild (15.0 s), 26 new sight maps`, a line
URB_Bar's and URB_Trainyard's starts do not log; after it only the achievements line (`why=PostLevelLoaded`) and
the mutator's lookup line repeat, as in T-53. The map's data recovery, staged by Play in game and started with
`--play-file`, ended its intro in 12.7 s the same day (and in EXP-135). So a check on this map goes on its data
recovery record. The cause is not traced; the same record has not been tried in a game played by hand.

### T-56: The console's `getall` lists an actor a level's copy no longer spawns
**Open, got round** (10 December 2026, EXP-136). An actor taken out of a streamed level's actor list keeps its
export in the copy, and `getall <Class> Location` walks every loaded object: the actor is listed with its old
place as if it stood. What tells that it is out of the level: `getall StaticMeshComponent bAttached` reads False
for its component (True for the level's standing pieces). A run's brief should ask for that, not for the name
missing from the list. An actor nothing else in the copy names is not loaded at all and is listed by nothing
(EXP-137's deleted block of `patch_policestation`, which no script op names).

### T-55: An experiment script's build reads the settings' game, which need not be the lab copy the run plays
**Open** (10 December 2026, EXP-136's preparation). `tools/editor/examples/exalt_runs.py` `Run` takes the install
from the settings (`resolve_game`), and the settings never resolve to a lab copy. A build made that way copies its
map and levels from one copy and is then staged into another; where the two copies' files differ (another Long War
beta) the run plays a mixed install. It only reads there. `exp136_project.py` asks for `--game` and never looks
the install up; the earlier scripts (EXP-125 on) still use the settings.

### T-54: From LWR v3 beta 24 the console is a Long War setting, off by default, and hidden runs can't open it
**Worked around in the LWR v3 lab copy** (6 December 2026: beta 24 laid over both LWR v3 copies; three hidden runs
on URB_Bar).
- **Seen.** In a hidden run on beta 24, `console getall XGUnit Location` got no answer and `shot` wrote no picture.
  The log reads `LWRSET console off: no key opens it (saved to XComInput.ini)` as the battle loads.
- **Cause.** Beta 24 ships one `Engine.upk` that holds the console, and drops the separate
  `Engine.upk.renamethistoenableconsole`. Its LWR Settings page has a Console row, setting 39, stored in the
  profile's stats as `LWR_SET_` keys. When the battle loads, `RebalanceMutator.LWRSApply` calls
  `LWRSConsoleApply(LWRSValue(39))`, which sets `Console.TypeKey` to `Backslash` or `None` and saves it to
  XComInput.ini. With no stored value the default is 0, written into the code (`LWRSDefault`), with no ini to change
  it. A battle opened by `-EXEC` never logs in (F-89), so it gets the default and the console goes off.
  A `[Engine.Console] TypeKey=Backslash` line in DefaultInput.ini reaches the game, but LWR overrides it.
- **Workaround.** A key binding runs a command without the console. The LWR v3 lab copy's DefaultInput.ini has
  `.Bindings=(Name="ScrollLock",Command="set Console TypeKey Backslash")` under `[XComGame.XComTacticalInput]`. A
  `key 0x91` step before the first console step turns the console on for that run, nothing saved. Checked in a
  hidden run: the console answered with 15 unit locations, and `shot` wrote its picture. Long War counts console use,
  so the first command shows its "Consultant" achievement pop-up in the run's pictures.
- **When to press it** (EXP-133, 8 December 2026). After the battle has loaded: Long War sets the console off as
  the battle loads (the `LWRSET console off` line, about 5 seconds in), so a `key 0x91` sent as a run's first step is
  undone, and the console and `shot` steps after it are typed into the game as hotkeys. Send it after the wait for
  the intro's end.
- **Left.** GameRemote does not press the key by itself yet, so on beta 24 each run needs the `key 0x91` step until
  it does. A `setbind` in the start file would not last past the map's load.

### T-53: Hidden runs of a large generated snow map's 5 December builds never end the battle's intro
**Open** (5 December 2026: [EXP-121](experiments/EXP-121-sized-pipes.md), six starts on both lab copies).
- **Seen.** `m_bTacticalIntroDone` was never set in 240 s. Long War's achievements line `why=PostLevelLoaded` repeated
  about 600 times, where a good run logs it until the intro ends. With no shots and no console input, the run could
  check nothing. The same happened:
  - on the LWR 2.x lab copy and on the LWR v3 lab copy;
  - with the map's own fastrope intro, and with a map pack's intro streamed in its place (below);
  - with a build of the user's own project, which got through the intro in the user's own game.
- **Not the cause.** That project's builds of 29 November ended the intro in 10 to 13 s on the LWR 2.x lab copy.
  F-325's loops are ruled out: a build without them hung the same way, and a build with them played by hand.
- **New since 29 November.** Many edits to the project, among them three ladders sized unevenly whose box collision
  the game cannot scale (F-319: the log's `Cannot 3D-Scale rigid-body primitives` for each). Which edit stops the
  intro is not known. A build without the sized ladders would tell.
- **Two staging traps met on the way** (the game-test skill names the first):
  - an older copy of the same map in the LWR v3 copy's `LWRMapPacks` made the name ambiguous, and the game stopped
    loading;
  - a map pack's line for the test slot's display name (Billys_Fix_Pack_V2's Commercial Alley Redux) won over the
    test slot's line, and its intro and patch levels were streamed instead.

### T-52: The game allows one instance per Windows session; a second copy's game quits at once
**Worked around** (21 November 2026: the LWR v3 copy's game started and played on the desktop beside a hidden run of
the lab copy, both alive and logging).
- **What**: with a hidden run's game open, a second `XComEW.exe` started from another copy's folder
  (`-FROMLAUNCHER -nohomedir`, `SteamAppId` and `SteamGameId` set) ended about 0.1 s in with exit code 1 and wrote
  no `Launch.log` at all. The hidden desktop makes no difference.
- **Cause**: the game itself, not Steam. `WinMain` (0xBF0911 at the exe's preferred base 0x400000) calls a function
  (0xEEF7E0) that makes the named mutex `UnrealEngine3_8` and returns 0 when it exists already; `WinMain` then
  returns 1, before the log is opened. Named objects belong to the Windows session, not to a desktop. Steam's own
  objects are per process (`STEAM_DATA.<pid>`) or held by Steam (`STEAM_DRM_IPC`), and Steam took the second game's
  process once it was past the check. The mutex's handle is used nowhere else in the exe.
- **Fix**: [XComSideBySide.cs](../tools/lab/XComSideBySide.cs) (`<lab>\bin\XComSideBySide.exe`) starts the game
  suspended, replaces that call in the new process's memory with `mov eax, 1` and resumes it; no file is changed.
  The exe loads at a random base (read from the process), and the bytes are checked before the change. A game
  started this way never makes the mutex, so it starts beside a running game, and a game started the usual way
  after it starts too. It also sets the two Steam variables and `__COMPAT_LAYER=HIGHDPIAWARE` (T-48). A game played
  by hand is started with it; hidden runs start theirs as before.
- **Hidden runs**: [hidden_game.py](../tools/lab/hidden_game.py) refused whenever any `XComEW.exe` was running. It
  now refuses when the game of the copy it runs is open (told by the exe's folder), or when another copy's game is
  open and the mutex exists (that game was started the usual way), and says which.
- **Staging beside it** (22 November 2026): the editor's install and Play in game steps, `lab_install.py` and
  `deploy_fixture.py` refused while any `XComEW.exe` ran; they now ask only about the game of the install they change
  (`installs.game_running(game)`, `procs.running(image, folder)` by the exe's folder; one whose path can't be read
  counts), so a map is staged into the lab copy while another copy is played. Two hidden runs at once are not
  tried. A hidden run started while such a game is open is not played yet
  (the first one was open before it); the checks were tried against both games open. F-84's quit within 200 ms has
  the same signs and may be this check; not looked at.

### T-51: Most maps' own landings read as moved with nothing changed: the soldier points stand off the mutator's layout
**Fixed** (21 November 2026, verified offline and in the page; found by the editor follow-ups' stage P5 on the police
station, there since 18 November 2026). Was known bug KB-13.
- **What**: URB_PoliceStation opened in the editor (no project change) hid its Skyranger, drop zone frame, dust and
  sound: the page's `movedLandingActors()` listed six pieces of the landing (XComLevelActor_2, Emitter_43,
  Emitter_477, XComLevelActor_664, PointInSpace_254, AmbientSoundSimpleToggleable_4), on main's code as on the
  follow-ups'.
- **Cause**: the page (`tools/viewer/web/spawns.js` `landingUnmoved`) and the Build (`tools/bake/native_spawns.py`
  `unmoved`, which `plan` asks for each of the map's own landings) took a landing with a frame as unmoved only when
  its frame and each of its six soldier points stood within 4 units of where LWR's mutator lays them out for the
  zone. The map's own points are often not at that layout. On the police station they stand on raised ground, 86 and
  118 high where the layout gives 48, and 3 to 5 units across (soldier1 at 1870, -1392 against 1867, -1397).
- **How far it went**: over the install's 96 base maps, 89 of the 141 own landings with a frame read as moved by
  their own zone (71 maps): 24 with points a third of a tile (32 units) off, 18 4 to 10 off, 14 just over 4 (4.0 to
  4.01, rounding), 12 at 300 units or more (a layout of their own), 11 higher or lower than the layout, 10 10 to 100
  off. The Bar's first landing passed, so the checks on the Bar never saw it. In the view such a landing's pieces
  were hidden as moved (seen on the police station as it opened); in a Build of a project that changes its landing
  zones, `plan` moved each such landing's soldier points, evac volume, player start and PointInSpace onto the layout
  (the points up to 384 units across, or down from raised ground); its frame and Skyranger stayed where they were.
- **Fix**: both rules compare the zone's layout with the layout of the landing's own zone (the one its frame gives,
  `zone_of_frame`): the same direction, and the frame and six soldier points within 4 units. The map's own soldier
  points are not compared, so an unmoved landing keeps them as the map has them; a zone moved, turned or of another
  kind (an inside landing at the same place) still moves them. A landing with no frame keeps its fitted-zone rule.
- **Verified**: the same survey after the fix: 0 of 141 read as moved. New tests failed before the fix:
  `clear_map_test.mjs` and `test_native_spawns.py` (points 3 to 5 off and 38 to 70 higher, 32 off, 384 off: unmoved
  by their own zone and by a line a unit off; moved by a tile, a turn or another kind), and the police station's and
  the Boulevard's own landings read from the install, each unmoved by its own zone. In the page on a test server the
  police station opens with nothing listed as moved and its Skyranger and frame drawn.
- **Not changed**: where the squad's spots are drawn and checked for a landing with a frame (`soldier_spots`) stays
  the mutator's layout, as LWR plays it; plain Enemy Within plays the map's own points.

### T-50: Two near-black made ground blocks' relight previews moved up to 29/255 with the DXT1 reading; no stored texel did
**Accepted** (21 November 2026, measured offline; no code change, by the editor follow-ups' decision D2).
- **What**: the editor refactor's final checks compared the made-ground real baked Build (EXP-77's project on URB_Bar)
  with the refactor's start: 181 of 214 relit images moved, all within 6/255 but two `Ground_block_1x1` blocks
  (`XComLevelActor_482`, `483`), up to 29/255 with 274 texels over 6/255. It was bisected to the commit that made
  `lightmap_textures` read the original bakes with `dxt1.py` in place of Pillow (a DXT1 block's two in-between palette
  colours exact, where Pillow rounds them down to whole 255ths). The images compared are the relight's previews
  (`<variant>-<actor>.png`: original and relit side by side, both divided by the original's 99th percentile).
- **Measured**: the ground Build at the follow-ups' stage R1, once as it is and once with the Pillow reading put back
  in a scratch copy of the tools. The Pillow Build reproduces the final checks' moves exactly (181 of 214 previews,
  largest 29/255, 274 texels over 6). Each relit component's written lightmap was decoded to light (the flat light
  the relight reports, summed over R, G and B, in the codec's linear units). The scale is URB_Bar's median lit level:
  the median of the covered texels above 0.05 over its 930 texture-lightmapped components, 0.443; a 255th of it is
  0.0017.
  - **The two blocks** are made pieces lit from nothing (`--fresh-copy`): their written texels don't read the
    original bake at all. Only the report's original median and the preview's scale do. Under the two readings their
    lightmaps are byte for byte the same: the largest difference is 0. An absolute relight of the two in the built map
    gives the Build's relit medians exactly (0.118 and 0.114); the stored texels lie within the DXT1 encoding of it
    under either reading (median 0.0022 and 0.0028, at most 0.030 and 0.037).
  - **Why their previews moved**: their original is the donor's cloned bake, near black, with directional values of 0
    to 6.7/255. Pillow read 2.667, 5.333 and 6.667 as 2, 5 and 6, so the preview's scale went from 0.000147 to
    0.000193. Both tiles moved with it: the original's up to 29/255 (123 texels over 6), and 482's relit tile on its
    28 darkest texels (all of 483's relit tile lies above the scale).
  - The cause the refactor's follow-ups guessed (`apply_change`'s weight near a zero original) is not it:
    `apply_change` is used only for pieces relit as a change.
- **Where the reading does move the light**: 8 of the 26 components the Build wrote, all pieces of the map relit as a
  change under their original slot scale. Before the DXT1 encoding their light differs by at most 0.022 at a texel
  (99th percentile at most 0.012). Stored, at most 0.23 at a texel (99th percentile at most 0.030), the size of
  each Build's own encoding error (at most 0.13, 99th percentile at most 0.047): the encoder picks other endpoints
  for a block whose texels moved a little. This is the move the DXT1 reading was accepted with; D2's floor, which
  acts only where an original is within the codec's step of nothing, would not touch it.
- **Fix**: none. Under D2's rule (a difference under a 255th of the median lit level changes no code) the blocks
  stay as they are. A check that compares relit Builds by their previews magnifies a near-black original's moves;
  the written lightmaps decoded to light are the measure.

### T-49: Furies didn't build: LWR stores the map uncompressed, and the package writers took only compressed maps
**Fixed** (20 November 2026; built offline, not played).
- **What**: a user's 0.6.0 build of a Furies project (`DLC2_3_Furies`: six cover blocks and two pieces' Mouse flag)
  stopped in `native_copy.py` with `package is not compressed; edit its bytes directly`. The same project failed the
  same way here.
- **Cause**: every cooked map of the game is stored compressed (LZO chunks) except `DLC2_3_Furies.upk` as Long War
  Rebalance ships it: no chunk table, compression flags 0 (the same file, SHA-256 `98e351e3...`, in both LWR copies
  here and on the user's computer); no other map of either LWR copy is. Reading such a package always worked (the export, the map browser), but the writers (`package_edit.write_edited`,
  `package_grow.Grower`, which every build that changes a map goes through) refused it.
- **Fix** (`package_edit.compressed_layout`): an uncompressed package is first put in the layout of the compressed
  cooked maps, and written from there: the summary uncompressed with a chunk table added (logical offsets unchanged),
  PKG_StoreCompressed and LZO in its flags, the header's tables whole in the first chunk (from the summary's end to
  the header size, as URB_Bar and Portent have it), the export data in chunks of up to 1 MB cut only where an
  export's data starts (T-14), as literal-LZO blocks of 128 KB. The converted Furies has the cooked maps' flags
  exactly (`0x228a0009`, LZO) and 27 chunks; the user's project now builds whole here.
- **Not seen in the game**: the built Furies is a map of the kind the game already loads (literal-LZO chunks, tables
  after the data), only with every chunk literal.

### T-48: A parked game copy started from its own folder is scaled by Windows
**Worked around** (19 November 2026, EXP-85 runs D).
- **What**: on a screen with display scaling above 100%, the beta 15 copy started on the desktop from its own folder
  (`XComEW.exe -FROMLAUNCHER -nohomedir`, as `hidden_game.py` starts it, but visible) came up the wrong size, and the
  game saved the size Windows gave its window (`ResY=1317` instead of 1440) into the copy's `XComEngine.ini`.
- **Cause**: the copy Steam starts has the exe's compatibility setting "high DPI aware" (`HIGHDPIAWARE`), which
  Windows keeps by the exe's full path; the same exe in a parked copy's folder has none, so Windows scales the game
  as a program that knows nothing of scaling. Hidden runs don't show it (their own desktop, their own size).
- **Fix**: start the parked copy with `__COMPAT_LAYER=HIGHDPIAWARE` in the game's environment: the same layer for
  that process only, with no setting of Windows changed. A copy the scaled start already ran has the wrong size in
  its `XComEngine.ini` until it is set back.

### T-44: Police Station's Data recovery never begins on the Play in game path: its covert operative copies a SHIV
**Fixed** (18 November 2026: EXP-72 runs 12 and 13 began; runs 5, 10 and 11 had not).
- **What**: on URB_PoliceStation's Data recovery (EXALT, `eMission_CaptureAndHold`) the loading movie never stopped.
  Long War never saved and "Mission Started" never came: `why=PostLevelLoaded` repeated every 0.39 seconds for four
  minutes. The same on the editor's variant and on the map as installed, with saving on (as an EXALT mission needs
  under Long War, F-109), and with the mission's open-line options too (run 11).
- **Cause** (read from the game's script and the logs): with no campaign behind the battle,
  `XGBattle_SPCovertOpsExtraction.SpawnCovertOperative` makes the stand-in operative with `CreateDebugCovertOperative
  (squad member 0)`, which copies that unit's looks (`XComHumanPawn(kTemplate.GetPawn()).m_kAppearance`). The editor's
  test squad had "Tracks", a SHIV (`iType=3`), first. A SHIV's pawn is no human pawn, so the copy read nothing
  (`Accessed None 'm_kPawn'`), and the operative asked for a body, head, hair and voice of id 0
  (`CacheRequiredArchetype: Requested missing ... content: Id=0`), which don't exist. The battle waited for them on
  its loading screen. A MEC trooper's pawn is a human pawn (`XComMecPawn extends XComHumanPawn`), so only a SHIV does
  this. Data recovery's battle class inherits covert extraction's, so both kinds have it. The two starts that began
  on 15 November had a soldier first.
- **Fix** (play.py, missions.py, squadrecords.py): a play of a kind with a covert operative (data recovery, covert
  extraction) lands the squad's first soldier or MEC trooper first, and the play's notes say who and why. With only
  SHIVs the play goes ahead and says the battle will stay on its loading screen.
- **Verified**: run 12 (the editor's squad with Iron Fist first): no `m_kPawn` warning and no content of id 0; the male
  operative took Iron Fist's head and hair; the loading movie stopped at 8.3 seconds, Long War saved at 15.0, and
  "Mission Started" came at 16.4. Run 13 (six soldiers) the same. Both then crashed in Long War's reload, a separate
  matter of the hidden runs (T-46, fixed: DXVK's texture budget).

### T-43: The game runs on a hidden desktop only through DXVK; there it draws, takes console commands by window messages and saves its own shots
**Verified** (17 November 2026, the lab copy, five starts; no EXP file).
- **With DXVK it runs.** DXVK 3.1.1's 32-bit `d3d9.dll` (DirectX 9 over Vulkan) beside `XComEW.exe`, the same start:
  compatibility level 2/2/4 as on the screen, the main menu after 3.8 seconds, still running when the timeout ended it.
  - A battle: `-EXEC=<file>` with `set XComContentManager bAllowJITLoad True` and `open URB_Bar` loaded the map and
    stood at turn 1 with the squad and the interface drawn, 75 seconds after the start.
  - Commands: a helper on the same desktop posted `WM_KEYDOWN`/`WM_KEYUP` to the game's window (class
    `LaunchUnrealUWindowsClient`): backslash, the command's keys, Enter. The log shows each (`Console Command Use:
    shot`, `togglefow`), and the fog was gone in the next picture. No window is in front on that desktop
    (`GetForegroundWindow` is 0) and the game doesn't mind. Only keys were posted: no mouse, and no character that
    needs Shift (an underscore), which a commands file run with `exec` gets round.
  - Pictures: the game's own `shot` writes `XComGame\Screenshots\PCConsole\ScreenShotNNNNN.bmp` at the asked size
    (1280 by 720, though the window's client area was 1024 by 576) and they show the game as it looks on the screen.
    `PrintWindow` from outside gives a black picture.
  - Left as it was: the DLL is out of the lab copy again (DXVK is unpacked in `<lab>\dxvk`), `XComContent.ini` put
    back after the battle (F-73). Steam's shader cache for the game got DXVK's pipelines.
  - **The tool** (17 November, later): [tools/lab/hidden_game.py](../tools/lab/hidden_game.py) puts the DLL in for
    the run, starts the game through [GameRemote.cs](../tools/lab/GameRemote.cs) on the desktop `XComLab-Game`, does
    a list of steps (wait, wait for a log line, a console command, a key, a shot) and puts back the DLL and every
    config file the run changed (`XComContent.ini`, and `XComInput.ini` too). Three runs with it:
    - the main menu: Right twice and Enter opened Options, so menus go by the keyboard;
    - a battle on URB_Bar: the log's `m_bTacticalIntroDone` came 21 seconds in and the first shot at 73 showed turn
      1; a console command written to a file and run by a typed `exec <file>` worked (`ToggleFOW`: the bar's inside
      showed in the next shots; a `getall` with a wrong property name was answered in the log); Tab picked the next
      soldier (his name and weapon in the shot), E three times and G four turned and pulled back the camera.
  - **No mouse there.** Posted `WM_MOUSEMOVE` and button messages at the main menu's Options button did nothing (no
    highlight, no screen), and `SetCursorPos` and `GetCursorPos` are refused on a desktop that isn't the one shown
    (error 5), so the game has no cursor to move. Pointing goes by the camera instead (below).
  - **Turns played there** (17 November, evening; URB_Bar, the default LWR test squad, two sessions of
    `hidden_game.py --serve` with steps sent as the answers came back):
    - Where the mouse is: the game's `UIMouseCursor.m_v2MouseLoc` stays 0,0 (a timer reads it from the interface ten
      times a second, so `set` doesn't hold), and the tile under the picture's top left corner is where its 3D cursor
      goes, every frame. Edge scrolling stays off (the mouse never left its first place).
    - Pointing at a tile: with the camera straight down on the active soldier (`SetOverheadCameraParameters <fov>
      1256 -89`), the corner's tile lies 1440 × tan(fov / 2) world units from him, in the direction of the camera's
      yaw plus 72° (`SetCameraYaw`; yaw 0 gave the tile 96,288 from him, 90 gave -288,96, 180 gave -96,-288, 270 gave
      288,-96). The cursor's place read back (`getall XCom3DCursor Location`) was the asked tile each time, once the
      camera had stopped turning.
    - A look-at (`ViewLocation`) is no way to point: while one is up the camera hides the cursor
      (`m_bHiddenOverride`) and no path is built.
    - The order: `Right_Mouse_Button_Press` and `Right_Mouse_Button_Release` as two console commands. The log:
      "Alpha moved 2 tiles", and his place was the tile's (1583,911, then 1391,1103 by `hidden_game.py goto`). The
      controller's `A_Button_Press` does nothing while the mouse is on (the game drops controller events then), and
      `UseController` stops the game at "Please Reconnect Controller".
    - **The game's own squad for this path can't walk**: its soldiers stand and show, but their animation trees have
      no movement node (`Accessed None 'Animations'` in `PostInitAnimTree` as they spawn), so an ordered move starts
      and never ends (`XGAction_Move_Direct`, `Accessed None 'MovementNode'` every frame) and the console stops
      answering. With the test squad's records (`--squad`) the soldiers walk.
    - Aliens: `DropSectoid` with the cursor aimed (`hidden_game.py aim`) put a Sectoid on that tile.
    - A shot: key 1 opened Standard Shot on it (100% to hit), Enter fired; the log has the hit, 9 damage and the
      death.
    - A grenade: its key opened the view aimed at the thrower's own tile, and Tab did not move it; the same camera
      commands while the view was open moved the aim onto the Sectoid (the view stays on the thrower), Enter threw,
      a second Enter answered the box about a friendly unit in the blast. The log: 29 damage and the Sectoid's
      death, 16 to the soldier beside it.
    - The turn: `EndTurn` ran the aliens' turn (15 seconds) and XCOM's turn 2 began with a pod revealed.
    - Read back: `getall XGUnit m_bInCover`, `m_iCurrentCoverValue` (50 for the one soldier in cover) and
      `CurrentCoverPointFlags`; `getall XGUnit m_arrVisibleEnemies` printed nothing for anyone (an array `getall`
      doesn't print, or nobody in sight: not told apart).
  - **A ladder, a roof and the inside of the bar** (17 November, later; a third session):
    - The storey the cursor picks on is the mouse wheel's count, `XCom3DCursor.m_iRequestedFloor`:
      `Mouse_Scroll_Up` and `Mouse_Scroll_Down` as console commands change it by one and it stays (the F and C keys
      did nothing). On 0 the pick over a building goes through its cut-away roof to the ground floor inside (URB_Bar
      at 431,1199: height 81); on 1 the same tile read 221, on 3 the bar's roof (335,1103: 466).
    - Up the ladder: Alpha, teleported beside the ladder at 432,1296 (`TeleportToCursor` with the cursor aimed, then
      Tab round to him again), was ordered to the roof tile 335,1103 on storey 3: "Alpha moved 5 tiles", and he
      stood at height 472 on the roof above the ladder (the shot shows him there). The game took the ladder by
      itself. Orders to 431,1199 on storey 1 and to tiles the pick could not reach gave no move: the first has no
      path (the readout's `PathActionEmpty: True`), though the cursor stood on it.
    - Inside the bar: Delta, teleported to -241,1103 on storey 0, walked to -433,1007 ("Delta moved 2 tiles") and
      the shot shows him on the bar's floor between the counters, the roof cut away. A tile with a counter on it
      (47,1199: height 148) took no order. Bravo's order to -145,1295 ended on the pavement outside the fence, in
      cover (value 50): that tile is outside, the bar's floor starts north of it.
    - After a move the game goes on to the next soldier, and one who has no move left is not in Tab's round any
      more. A look-at (`ViewLocation`, then `RemoveLookAt`) still serves to take a picture of a place.
    - Aiming at a roof from 26 tiles away failed (the aim's correction ran off: "59 tiles away"); from three tiles
      it held. `hidden_game.py`'s `--floor` set the storey to 3 and back to 0 in a fourth, short session.
  - **Sounds** (17 November, night; a session on URB_Bar without aliens):
    - The console's `ListWaves` writes the sounds playing now to the log, a line each: whether it started, a time,
      the volume, the wave and the actor it belongs to. At the landing: the dropship's idle (0.09), two ambience
      loops and the music of the sound manager (0.18, 0.60, 0.60). `ListSounds` lists loaded waves only and
      `ListAudioComponents` every component, playing or not: neither says what is heard.
    - The game hears from the camera, not from the place it looks at. The map's five `AmbientSoundSimple` have a
      reach of 300 to 1000 (`getall SoundNodeAmbient RadiusMin`, `RadiusMax`, `SoundSlots` give radii and wave), the
      play camera stands 1256 from what it looks at, and none of the five was in the list with the camera looking
      straight at them.
    - With the camera brought closer (`ViewLocation` at the sound, `SetOverheadCameraParameters 70 <distance> -45`)
      the bar's music (`SoundBarMuzak.BarMuzakStereo`, radii 550 and 1000) was listed at 0.60 from 400, 0.40 from
      700, 0.27 from 800, 0.07 from 950 and not at all from 1256; the machine hum on the roof (radii 100 and 300) at
      0.32 from 150. So the list follows the radii, and 0.60 is a full ambient sound here.
    - `hidden_game.py listen <folder> <x> <y> <z> [--distance <d>]` does this and prints the list.
    - Nothing was recorded: the list is the engine's own account of what plays, not a recording.
    - **Muted for the run** (later the same night): `GameRemote` mutes the game's audio session (Core Audio,
      `ISimpleAudioVolume.SetMute` on the session of the game's process on the default output) as soon as it exists,
      1.5 seconds after the start, and unmutes it before ending the game, because Windows keeps an application's
      mute for its next start. A battle on URB_Bar run so: "sound muted", `ListWaves` answered as before (two
      ambience loops 0.18 and 0.60, the music 0.60), "sound unmuted (1 session)". Not heard by anyone: that the
      speakers were silent rests on Windows taking the mute. A run ended from outside keeps the mute until the next
      run ends by itself or the mixer is used.
  - **Saving and loading** (17 November, night; `hidden_game.py --saving`, URB_Bar without aliens): the start F-89
    found for the editor's Enable saving works there too. The game stood at its main menu, logged in ("Obtained
    steam user stats" 3.7 seconds in), F5 as a posted key ran the battle's commands and the map loaded. Alpha
    walked to -2257,1009; F10 quicksaved (the log's checkpoint lines, the save in the load list as "QUICKSAVE");
    he walked on to -2065,1009; Escape, Down twice, Enter opened Load Game with the quicksave first, Enter and
    Enter again at "Confirm load game" loaded it (`LoadMap: URB_Bar?...LoadingFromShell=1`), and 60 seconds later
    he stood at -2257,1009 again, the others where they were. An order after the load moved him ("Alpha moved 3
    tiles"). The run put back the config it changed (`XComLZMutator.ini` and `XComMaps.ini` too, which the load
    wrote), `profile.bin`, and `save8`, the slot the quicksave had taken from an older save.
    - An order onto a tile with a prop (the cursor's height 128 there) ended on a tile beside it, twice.
  - Not tried: stairs inside a building, a climb down, more than one game at once, the LWR install.
- **Without DXVK it doesn't**, the first two starts:
- What: `XComEW.exe` started by `HiddenRun` on a private desktop (`SteamAppId` and `SteamGameId` set to 200510,
  `-FROMLAUNCHER -nostartupmovies -nohomedir -forcelogflush -windowed -ResX=1280 -ResY=720`) logged `Failed to get
  Caps bits info from the D3D Object`, pixel and vertex shader version 0, compatibility level 0, and then nothing
  more: it stood for 70 seconds (a box nobody sees, as in T-01) until the timeout ended it.
- With `-dx11` added it took the DirectX 11 path (`Shader platform (RHI): PC-D3D-SM5`) and stopped after 3 seconds:
  `Failed to compile global shader FResolveVertexShader` (`Common.usf(789,55)`: undeclared identifier
  `ViewportPositionScaleBias`). The shipped game has no DirectX 11 shaders, so T-01's way out is closed for it.
- The second start rewrote the lab copy's `XComEngine.ini` (its compatibility levels unchanged: 2, 2, 4) and left a
  crash dump in its `Logs`.

### F-116: A wall's end on a tile edge reaches a unit into the next tile; a one-tile doorway with no door gives cover toward its sides
**Fixed** for the ends (17 November 2026; seen in [EXP-67](experiments/EXP-67-fracturing-wall-poc.md) run 1); the
doorway's cover is the game's own rule, **open**.
- **Seen.** In EXP-67 run 1 a tile near the custom door gap acted as an invisible cover or blocker: with the move
  cursor on the doorway's tile, its picture shows a shield toward each side of the doorway.
- **Cause.** The game counts its tiles from a unit under the grid the pieces stand on (`WorldBounds.Min`,
  [cover-build.md](native/cover-build.md)), and its occupancy test is a box the size of the whole tile against each
  piece's collision (section 2). So a solid whose side lies on a piece-grid edge reaches one unit into the tile column
  beyond it, and that tile is marked partly occupied (`0x8000` with `0x10000`): every direction gets a cover test
  there, and its neighbours test toward it. The custom wall's doorway side at x −96 and its east end at x 192 did
  this. The game's test, run on the wall's own triangles (all fragments standing), marks the doorway's column (game
  tile x 28) and the column past the east end (x 31) partly occupied on both sides at every level, and the run's
  save shows both so at level 1, where the wall still stood. The doorway's tile then gets cover toward both of its
  sides, each 47 to 49 units from its centre. The twin, whose ends stand inside its tiles, marks exactly its own.
- **The game's walls.** Their inside walls end 8 short of their tile edges: on URB_Bar, URB_PoliceStation and
  URB_CommercialStreet no wall end lies within 6 units past a tile boundary. Their openings' sides do lie on the
  edges (242 of the openings in seven URB maps' fracturing walls; the bar's `URB_BarIntWallA` has its jambs'
  collision boxes exactly there, 176 tall as ours), and their doorway tiles are partly occupied likewise (24 of 26
  measured). But 68 of the 74 spilled doorway tiles measured have a door in them, and 67 of those carry no cover. No
  open one-tile doorway at ground level was found in the game's fracturing walls to compare with.
- **Fix.** [frac_wall.py](../tools/bake/frac_wall.py): a wall's numbers are its tile edges, and its solid stops
  8 short of each end (`RECIPE['endInset']`, `solid_wall`), as the donor's −376 and 184 for −384 and 192. The
  compiler's box for the copy and the shortest wall (40) follow; an opening's sides stay where they are given, as the
  game's do. Checked: the same test on the rebuilt custom wall marks its own four columns only, the doorway's
  included; test_frac_wall, test_frac_walls and test_compiler_generated.
- **Open.** The doorway tile's cover follows from the game's own rule for a tile between two pieces of wall. The
  game's doorways hold doors; whether a door in this one (a copy of one of the bar's) takes the cover away is not
  tried. Since the same day the editor draws a made wall as it is built, so the doorway shows there and a door can be
  placed in it. A door was then put in it (EXP-67, run 2), and doors work in the custom walls too; the run's
  pictures show it shut beside a soldier in cover and open with a soldier at the doorway. Whether the doorway
  tile still gives cover with the door in it was not told apart.

### T-42: Generated geometry is currently box-specific; custom visible walls and terrain need another authoring path
**Open** (16 November 2026; [EXP-66](experiments/EXP-66-custom-geometry-feasibility.md), read-only audit and code
inspection, no new visible mesh played).
- The existing cover-block writer creates new cooked meshes and BodySetups, confirmed in game in EXP-31/EXP-32.
  It writes hidden boxes with a fixed triangle collision tree, one overlapping UV channel, no bound section material
  and no component texture lightmap. It is not a general mesh importer.
- The farm's `TornEarth.Meshes.SmallscoutRamps` is a StaticMesh: 1,123 vertices, 1,788 triangles, two UV channels and
  ten simple collision elements. Replacing this slope does not require native Terrain/Landscape support.
- A visible-mesh writer needs qualified material binding, render/collision geometry, lightmap UVs and allocation,
  actor flags and tile rebuilding. `relight.prepare_component` has fresh lighting but requires an allocated LOD-0
  texture lightmap. An opening must remain open in collision and pass the game's tiled movement/headroom checks.
- Custom fracturing also needs native fragment topology, component state and the actor's fragment columns and
  neighbours (F-69). Four sampled Bar wall meshes have 30-77 fragments; reading/carrying their data does not author
  it for a changed shape. Whole-panel destruction is a possible intermediate experiment, not yet qualified.
- Checked: [repeatable audit](evidence/custom-geometry-audit.py), [measurements](evidence/custom-geometry-audit.json)
  and the existing cover-block suite (36 tests passed, no skips). F-81/F-83 still constrain terrain floor and cover.
- Next evidence needed: a visible generated primitive, a wall aperture and a terrain wedge, with full lighting,
  movement, cover, sight, building cutaway where applicable, and save/reload checked in game.
- **Review, 16 November 2026** (read only: the notes below and a scratch count on URB_Bar and CSmallScout_Farm,
  which the audit script is to take over; nothing built or played):
  - Collision is two things. Every tactical test (occupied, floor, cover, the walking and sight bits) reads a mesh's
    simple collision, its BodySetup's hulls, and never its triangles
    ([cover-build.md](native/cover-build.md), sections 2, 4 and 5; F-80, F-83). So one hull for each convex solid of
    a generated shape decides play, and a wall cut into boxes at its openings has hulls that cannot span one. The
    triangle tree only has to be sound data.
  - The triangle tree is regular: 6-byte nodes, 8-byte triangles, and on all 579 static meshes of the two maps the
    node count is the smallest power of two that gives at most five triangles a node (11 triangles: 4 nodes; 5,118:
    1,024; 5,166: 2,048). The cover box's 12 triangles and 4 nodes fit. How the triangles are sorted into the nodes
    is not read yet.
  - The lighting list has one item more: the dominant light. Of the two maps' components with a texture lightmap,
    all but five either have a shadow map of the dominant light or list irrelevant lights, the dominant light among
    them in 470 of the 499 lists. A generated piece needs one or the other, as well as its lightmap.
  - Breaking a generated wall a panel at a time rests on what the Build already makes: a destructible prop whose one
    destroyed event hides it, taking its collision and cover (the breaking cover block, F-101). Shown, with a
    toughness that takes damage, it is not played yet.
- **What one of the game's fracturing walls is** (16 November 2026, read only, a scratch count, on
  whether a generated wall can look and break as the game's do, with a proof of concept of that first):
  - `URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED` (560 by 24 by 400, 902 triangles) has six sections: each side's
    face in two (lower and upper storey), one for the trims (skirting, cornice, end caps, 4 units proud), one for
    the faces inside the wall. The mesh's sections name no material: the component's `Materials` does, with a
    `DestroyedMaterials` list beside it (the same names with `_Destroyed`). Its vertex colours are one value; 25 of
    the Bar's 44 fracturing meshes have varying ones.
  - Its 30 fragments are irregular chunks about 100 by 100 through the whole thickness, each saving its centre,
    box, the fragment across each face with the shared area, three flags and an outward direction; all can be
    destroyed, none is a root, there is no core, and EW's added index is -1 on every one. The actor is an
    `XComDecoFracLevelActor` with a toughness of the game's table (`GameData_Toughness.Toughness_MASONRY`, health
    80), rubble meshes and impact effects.
  - `FragmentColumns`: one for each tile along the wall and each storey of 192 (18 here). `FragCache` holds
    `{FragIndex, MinZ}` for each fragment in the column, sorted by `MinZ` on every column of three maps (2,520).
  - "The fragments whose box overlaps the column's box" gives exactly the saved list on 951 of URB_Bar's 1,037
    columns and 934 of URB_PoliceStation's 1,172, the misses going both ways (a rule on the true shape would miss
    so against one on the boxes). On CSmallScout_Farm, whose fracturing pieces are the UFO's, it gives 24 of 311:
    those follow something else. Unlike the neighbours' lists (F-69), a column's own fragments look derivable.
  - Not known: what the game's code expects of a fracturing mesh beyond its saved data, and whether its checks go
    through the triangle tree a fragment at a time (then the tree's order matters for these, as it does not for a
    plain piece).
- **The proof of concept, built** (17 November 2026, offline: the custom geometry plan's section 0, stages F0 to F3;
  [EXP-67](experiments/EXP-67-fracturing-wall-poc.md) prepared, not played):
  - The audit over the install's 151 maps ([frac-wall-audit.py](evidence/frac-wall-audit.py),
    [its numbers](evidence/frac-wall-audit-2026-11-17.json)): every one of 25,209 static and 1,679 fracturing meshes
    is written back from its numbers byte for byte (tools/bake/gen_mesh.py). On all 664 fracturing meshes the node
    count follows the static rule, the last node is zero padding, and a collision triangle's fourth value is its
    section's slot times the fragment count plus its fragment (858,183 of 858,183). The collision triangles are the
    index buffer's on 646 of them, never in its order; the inner nodes narrow on all but 50 of 249,031 (the byte
    rule is read, its rounding is not pinned).
  - The columns of the 644 placed walls (246 meshes named "wall"): 13,392 columns. The box rule gives 11,069 of the
    11,463 a tile long and a storey tall, 11,074 of all; every column of 521 walls. The rule on the true shape is
    worse (8,409). A column's `MinZ` is its fragment's lowest corner (57,112 of 57,112, within 0.01) and `FragCache`
    is sorted by it (13,392). The component's `FragmentBoundsMinZ` and `MaxZ` are the fragments' world heights (620
    and 621 of 621) and `NumResourceIndices` the index count (644 of 644).
  - Built on that (tools/bake/frac_wall.py, frac_walls.py): a wall from its numbers on the donor's six slots, its
    cross-section and texture repeats, Voronoi fragments with their inside faces, records and neighbours, lightmap
    coordinates, one collision box for each solid round its openings; in the map, the donor's clone given the mesh,
    its body setup, the component's numbers and painted colours (the donor's LOD 0 overrides all 1,053 of its
    vertices' colours), its columns by the box rule, lit from nothing. The twin (the donor's size) has its box,
    30 fragments; the custom wall (four tiles, a doorway) 27 and 3 boxes. Every fragment is closed, the neighbours
    mutual, every triangle faces out; the built map reads back whole and its export shows the walls on the donor's
    materials.
  - Left as they are, for the run to judge: the tree's nodes don't narrow (every check tests every triangle); the
    lightmap packing leaves about 30% of its square unused; the columns' lists of props and neighbouring walls are
    empty (F-69).
  - **EXP-67 run 1 passed** (17 November 2026, played by hand: every check passed in the game): the twin looks like
    the reference beside it, all three break under rifle fire and grenades, cover, sight and walking through the
    doorway and the holes, and a save and reload with them broken. One tile at the custom wall's doorway acted as
    invisible cover (F-116, its end part fixed). By the plan's section 0.2, both questions pass. Run 2: a door in
    the custom wall's doorway works. The proof of concept worked. Still to learn, for walls beyond
    the proof of concept: recipes for other walls (outside walls, other heights), joints and corners (the columns'
    neighbour lists), walls inside buildings (cutaway), and whether a door takes the doorway tile's cover away.

### T-41: Map grid snapped back on maps past 128 tiles at their own size
**Fixed** (16 November 2026, seen on a temple map).
- **Seen.** On TempleShip the rail's Map grid drew a larger grid while a handle was dragged, then snapped back to the
  map's own size on release, and nothing changed. The blue (Y) handle did worse: it jumped down to 128 as soon as it
  moved, and on release left a hidden `grid: [45, 128]` in the project, smaller than the map, which the Build refuses.
- **Cause.** TempleShip's own grid is 45 by 203 by 15 tiles, and the editor capped a project's grid at 128 tiles a
  side (`STAGE_GRID_MAX`) whatever the map's own size. Every size dragged on it kept the 203, so `project.js
  validStage` turned it down and the stage went back to none. The drag's bounds put the Y handle's limit (128) under
  its floor (203), so the clamp gave 128. The compiler refused the same sizes. AlienBase01 (63 by 168) had the same
  bug; no other map in the cache is past 128.
- **Fix.** Each axis now goes up to 128 tiles or 30 levels, or the map's own where that is more (`project.js
  stageMax`, `compiler.py stage_max`). The drag bounds, the checks as a stage is set, loaded or recovered, and the
  compiler use it. `sortState` checks only the stage's shape, because its size was already checked against the map,
  so a save keeps the larger grid. The same day the limit went up to 256 tiles a side, and the
  prefab builder's "largest map the editor makes" with it. TempleShip now grows to 256 across and deep, and up to
  30 levels. No map of the game's is past 256, so the own-size rule only matters again if the limit comes down.

### T-40: The output-name check took the lab's earlier tests of a project for someone else's files
**Fixed** (16 November 2026, seen in the build queue: temple_improved failed at once).
- **Seen.** "The build would write names that are taken: patch_templeship_templeim_2001 (… in XCom-Enemy-Unknown's
  CookedPCConsole)". The file was the lab's patchtool deploy of the same project (EXP-14, 7 November), from before
  the editor could install, and the build would not even have written it: no edit of the project makes a patch.
  24 projects were refused the same way (the EXP-11 to EXP-28 projects, Large remix, Loot check), each by its own
  earlier test's map, patch or intro copy that the bake fixtures' installer or patchtool had put in the lab copy.
  EXP-65's first refusal was this too. Play in game and the campaign install refused those files as well.
- **Cause.** The ownership check of the output names plan (stage N1, earlier the same day) counts a file in
  CookedPCConsole as a stranger's unless the editor's own ledgers note it, and the lab's deploys noted theirs in the
  lab's ledgers only. The Build also checked the patch's name whether or not it writes a patch.
- **Fix.** build.py checks the patch's name only when the edit makes one. In the lab copy (its marker, with the lab
  setting set) a file the lab's deploy tools put there (installs.lab_deploys: the bake fixtures' deployed.json with
  its hash, patchtool's deployed.txt and seeded.txt) is a soft claim (outputnames.Claims: it doesn't stop the
  project's build, and still keeps a new project from the name), and an install replaces it if it still has the
  bytes the lab gave it, keeping it in that change's backup folder (`labFiles`) and putting it back when the editor's
  file comes out. Anywhere else nothing changes. test_build, test_play and test_outputnames check it.

### T-39: A Job Object's count of active processes drops before they have ended
**Fixed** (16 November 2026, found while building the build queue's containment, stage Q0).
- **Seen.** A contained build tree (procs.py) killed with `TerminateJobObject`: the job's `ActiveProcesses` read 0 at
  once, while the processes still answered as alive for about 10 to 16 ms more (waiting on them had not yet returned).
- **Cause.** Windows takes a process out of the job's count when it is told to end, not when it has.
- **Fix.** `Contained.drain` remembers every process it has seen in the job (its id and creation time) and waits
  until the count is 0 and each of them has ended. test_procs checks the grandchild is gone, not merely told to go.

### T-38: A leftover process holding a build's output pipe kept the server's build running
**Fixed** (16 November 2026, found by the build queue's Q0 tests with a stand-in build; not seen with a real build).
- **Seen.** A stand-in build.py that started a child and exited left the server's build `running` for as long as the
  child lived.
- **Cause.** The server followed a build by reading its output to the end, and a child inherits that pipe: the end
  never came while the child lived, so the job never ended and the build slot stayed taken.
- **Fix.** Since the build queue's stage Q0 (builds.py) a watcher waits for build.py itself, gives its leftover
  processes 15 seconds, then kills the rest of its tree, which closes the pipe; the build ends only once every process
  of it has gone (test_builds: a good build waits for its leftover processes). Builds are contained process trees
  (procs.py), so the server's own death ends them too (EXP-65 run 4).

### T-37: A full build of a map grown with nothing else stops in the relight
**Fixed** (16 November 2026, found while checking the piece flags plan's Build routes; fixed 28 November, checked
offline; no game run, since the variant is the map a quick build of the project makes).
- **Seen.** A scratch project on URB_Bar whose only change is a grid grown from 52 by 39 to 56 by 39 tiles: its quick
  build is made, its full build stops with `relight.py: error: --receivers-near needs an edit`.
- **Cause.** The Build's light stage sends a project that changes nothing in the map but its size to `relight.py`
  with the patch spec as `--edit-spec` and with `--receivers-near`. The spec has no objects, and with no copy, hide,
  light edit or landing moved the relight has no edit to model, so it refuses the option.
- **Not affected.** A grown grid with anything made in the map: cover blocks, buildings, a cleared map and pieces'
  flags take the lighting-unchanged route (`native_copy.py` without baking); copies, hides and light edits give the
  relight its edit.
- **Fix.** A resize alone takes the lighting-unchanged route too (the ground planes a grown grid lays read the
  original's lightmaps): `Build.light`'s first route no longer leaves out a resized map, so a grid alone, or a grid
  with a mission's objects moved in their stream (the other road to the same stop: it reached `native_copy.py
  --bake`, whose relight had no edit), is the grown map with its lighting unchanged, as its quick build makes it.
- **Two more roads, and a guard.** Two other edits reached `native_copy.py --bake` with nothing the relight models:
  a clear of the lights that takes no enabled static light, and a landing moved when none of its actors has a mesh.
  The second was run: DEMO_SonOfFacemelt's landing has no drop zone frame and no grounded Skyranger near it (so does
  a landing of the DLC1_1_LowFriends stream), and a baked copy with it moved started the relight with no per-piece
  argument, which refused with the same message. `native_copy.build` now asks `relight.edit_given` of the command it
  made; with no edit it starts no relight and writes the edited map as the variant with its own lighting and the
  relight's record saying so (`relight.nothing_to_relight`), which the Build reads as lighting unchanged.

### T-36: A map whose level volume falls a unit short of its tiles was exported without a tile grid
**Fixed** (16 November 2026: a tester's report from 0.5.2, a project on CSmallScout_Roadhouse that moved a van;
export 25 the same day, export 26, the game's own grid, after it).
- **Seen.** The Build stopped with "nothing of the project can be built: its one edit is left out (the export of
  CSmallScout_Roadhouse has no tile grid, which a van needs)". Every piece of a grid family (vans, among others)
  needs the grid for its pose rule, so no such piece of the map could be moved.
- **Cause.** The export takes the grid's corner from the level volume's box and its size from the tile header, and
  dropped the grid when the box missed the header's whole tiles by more than one unit on any side. Roadhouse's box
  is 5470.996 wide for 57 tiles of 96 (5472): 1.004 short on the far side. Act1_IntroLevel is short by exactly 1
  and passed.
- **The corner is the one every tool uses.** On all 31 maps in the lab's cache (Roadhouse included), the floors
  the map saves sit one unit below the tile centres counted from the box's low corner, the same on every map, so
  the box's corner keeps the relation every map has, and only the far side falls short. (The game's own tiles
  start a unit lower, at `WorldBounds.Min`: native/cover-build.md and below. The box's corner is where the maps'
  pieces stand: two lattices, a unit apart.)
- **Fix.** First `scene_metadata.GRID_SLACK`: the box could miss by up to 2 units (export 25). The reported project
  then compiled with all ten of its moves, and one off-grid warning: its van moved 8 units. Then, the same day, the
  game's own record (export 26, below): every map with tile data gets its grid from what it saves, and the slack is
  gone. The reported project compiles the same on export 26.
- **The three tall maps** had no grid until export 26: their boxes are taller than their levels (CBattleship_01 and
  DLC2_2_Deluge 32 units over, DLC2_3_Furies 16). Their levels count from the bottom as on every other map: every
  saved floor lies in the level it was saved under only for a corner within a few units of the bottom (a corner
  counted down from the top puts them in the wrong levels).
- **The game's own record.** The level volume's XComWorldData has `WorldBounds` (the grid with one unit more on
  every side, which `shell.py` already writes when it resizes a grid) and `NumX`, `NumY`, `NumZ`. Over the 143
  installed packages with tile data, its numbers equal the tile header's, its low corner is one unit below the
  box's, and every map's saved floors sit at the centres of the tiles counted from it, across and along (up, from
  2 units under a level's bottom to 62 over it). Since export 26 `scene_metadata.game_grid` reads it for the export
  and for the Build's `native_copy.level_grid`, which had counted the levels from the box, rounded: 16 on
  CBattleship_01, where the game has 15. `tools/upk/tests/test_game_grid.py` checks every map the editor lists (it
  runs with every suite, as the release does). Its notes say where a map's box is off (seven maps, for example
  "the level volume's box is 32 units taller than its 15 levels").
- **Two lattices.** The maps' pieces stand on the box's lattice, not the game's (pieces at a tile corner or centre
  of either, counted 16 November: URB_Bar 94 and 0, CSmallScout_DirtRoad 299 and 0, CLrgScout_DeepWoods 368 and 0,
  URB_TruckStop_EWI 316 and 1), so every piece of a map stands a unit off its tiles in X and Y. The game's tile
  build lets them: a wall on the box's lines reaches a unit into the next tile's box and does not fill it (how far
  in a piece must reach isn't known exactly; F-113's 4 units are how thick it must be, not how far in). The editor
  places on the box's lattice, which keeps what it places in line with the map's pieces. One consequence: a
  quarter-turned grid piece is turned about a corner of the box's lattice while the Build turns its tile data by
  whole tiles (about a corner of the game's), so its carried tile data lands 2 units off it, within the same tiles;
  turning about the game's corner instead would put the piece 2 units out of line with the walls round it. Not seen
  in a game run.
- **Two corners** (export 26, editor-contracts.md section 3): `tileGrid.origin` stays the box's corner for placing,
  and `tileGrid.tiles` is the game's. A point's tile counts from the game's corner (a ladder's ends, a mission
  object's, a soldier's spot, the floor under a piece placed, `save_tiles.py --box`, the Build's model of the
  rebuild queue); the rules for boxes keep the box's corner, as they were played (the floor a flat piece gives,
  the cover block panel's tiles, the Build's seeds and rebuild volumes), because how the game treats a piece a unit
  into a tile isn't known exactly. Checked on 16 November: the 52 saved projects and 18 example projects compile to
  the same specs and reports as before; three Builds (cover blocks on Bar, the blank map grown, Bar cleared and
  resized) come out byte for byte the same.

### T-35: A staged piece of another map is in every tool's scene unless told otherwise
**Fixed** (11 November 2026: seen while building the relight of pieces from other maps, plan step X8).
- `transplant.py` stages a piece of another map under the level and leaves it out of the level's actor list, where
  its home map has it. The game never spawns it (EXP-37). The bake's tools don't read the actor list: the shadow
  casters (`shadows.caster_triangles`), the receivers near an edit (`relight.receivers_near`) and the shadow-map
  receivers walk every export under the level.
- So a staged lamp post was a shadow caster of the bar at the police station's coordinates, and removing it as an
  edit would have made its far-off box a place the edit changed.
- Fix: `relight.Scene(ignore_casters=...)` leaves the staged actors out of both scenes without recording them as
  an edit, and `relight.py --foreign-copy COPY=STAGED` leaves their components out of the receivers.
- A second fact of the same build: a folder's `tfc-folder.txt` pointed at the staged map's folder, which has no
  cache of its own, only such a file. `package.link_caches` now follows it to the folder it names.

### T-34: Long War took a property out of a struct's field chain
**Open** (11 November 2026: read from the LWR install's `XComStrategyGame.upk` while building the property schema).
A reference fact, not a defect.
- A struct's properties are linked in a chain (its first field, then each field's next). In LWR's
  `XGFacility_Engineering.CheckpointRecord_XGFacility_Engineering`, `m_arrFoundryProjects` points past
  `m_arrAlloyProjects`: the property's export is still there, under the struct, and no chain reaches it.
- So a reader that takes a struct's properties from the chain alone misses one. `tools/upk/schema.py` takes them
  from the exports under the struct, and only the order (which matters for a struct saved as plain bytes) from the
  chain; a plain-bytes struct with a property outside its chain is an error.

### T-33: An export's properties were read 4 bytes early when the bytes there looked like a tag
**Fixed** (11 November 2026, offline: `test_a_kind_whose_name_carries_a_number_is_not_a_tag`; the walk of all 150
Firaxis-cooked packages, 1,408,360 exports, now ends each at its closing None). Found by that walk.
- `props.props_start` finds where a component's properties begin by trying the places they can begin and taking
  the first that reads as a tag. `EWI_ExaltHQAssault_Stream`'s `TriggerVolume_0.BrushComponent_15` read as one 4
  bytes early: its net index a valid name, the first property's name where the number would be, and that name's
  number (0) the place in the name table of a property kind.
- A kind's name is a plain name, with number 0; in the false reading the "number" was the real kind's name index.
  The check now asks for that zero.
- One export of the install was affected, a brush component of a stream. Every tool that reads properties goes
  through this function, so the bake suite was run again.

### T-32: Firaxis's levels import art only from packages loaded before them
**Open** (11 November 2026: read from the install's packages and config with `tools/upk/audit_cross_map.py`; how
the engine loads a companion is a reading, not run). A reference fact, not a defect;
cross-map-assets-plan.md 2.4, 2.5 and 3.2.
- What the 150 Firaxis-cooked maps and streams import that isn't a class: materials, textures, physical materials, a
  skeletal mesh and archetypes of `EngineMaterials` (124 packages), `PhysicalMaterials` (121), `GEN_MaterialParents`
  (107), `UI_Cover` and `UI_Range` (95 each), `XComEngineMaterials` (67), `HotButton` (8), `FX_Weather` (5). Each is
  held by `Startup.upk` (the `[Engine.StartupPackages]` list cooked into one package) or by a script package
  (`XComGame.upk`, `Engine.upk`), which carries the art its classes' defaults name.
- No map imports art from a package that is only a file on disk.
- Thirteen levels (the tutorial's two sublevels, eight cinematics, `DLC1_2_CnfndLight_Stream`, `Soldier2Spotted`,
  `SurvivorReturnsMC`) import voice lines (58 `SoundNodeWave`s) that only their `<level>_LOC_INT.upk` holds, beside
  an `ObjectReferencer`. So the engine loads that companion before the level. None is a battle's base map.
- What it means for us: a donor map's imports are good in any map (added as they are); and a package of our own can
  only feed a map's imports if it is loaded first, for which the companion is the one route Firaxis uses per level.
- LWR's own content packages (`LWRFX.upk`, `LWRPictures.upk`, `LWRRange.upk`: uncooked, licensee 0) are loaded by
  name from its scripts at run time, which a map's imports are not.

### T-31: The game's art is the same bytes in every map that holds it; shaders and textures are shared
**Open** (11 November 2026: measured offline with `tools/upk/audit_cross_map.py`, result in
`research/evidence/cross-map-assets-audit-2026-11-11.json`; no transplanted piece has been built or played). A
reference fact; cross-map-assets-plan.md section 2.
- The library: 150 Firaxis-cooked packages (96 base maps, 54 streams) hold 5,771 distinct static meshes, 664
  fracturing meshes, 740 materials, 2,895 material instances, 5,763 textures and 2,538 destructible archetypes under
  the game's asset packages. A base map holds 22 to 429 static meshes, 249 at the median.
- The same object in two maps (each base map against the next, 318,982 comparisons): 317,628 differ only in the
  numbering of names and object references, the file offsets of bulk data, and in materials the `LightingGuid`,
  `ParentLightingGuid` and a base material's last four bytes (one value per package).
  - 490 have another size, nearly all 25 bytes: one more bool property saved by one cook than by another, on
    archetypes' components. Such a path has an older and a newer form across the install.
  - 864 have other bytes: destructible archetypes with a reference to a differently named object (448), cubemap
    faces' last 16 bytes (198, a GUID per cook), material instances with four bytes of one of two values (162),
    static meshes with one reference empty in one map (29), class default objects and three particle objects.
- Shaders: no package has a `ShaderCache` export. All 784 base materials (740 `Material`, 44 `DecalMaterial`) have
  their ID in `RefShaderCache-PC-D3D-SM3.upk`, the 180 that one package alone holds among them.
- Textures: 4,376 name `Textures.tfc`, 140 `CharTextures.tfc`, 1,247 are whole in their package; none names the
  numbered caches.
- LWR's 87 patch maps (licensee 0) hold modder copies under some of the game's names (157 static meshes) and are
  left out of the above.
- Measured later the same day with scratch scripts (not yet in the audit; the implementation plan's X0 adds them):
  - an asset's export-table entry (flags, export flags, net count, package GUID) and its net index are the same in
    every map: 7,194 objects and 581 asset packages over three pairs, bar `FX_Shared`'s GUID in one pair and the
    class defaults under `XComGame`. An asset package's entry carries its original package's net count;
  - every lightmap and shadow-map texture of twelve maps names the shared `Lighting` cache or is whole in its
    package;
  - only 13 of 130 asset classes keep a name, a reference or an offset beyond their tagged properties (six pairs):
    the texture classes, `Material`, `DecalMaterial`, `MaterialInstanceConstant`, `StaticMesh`,
    `FracturedStaticMesh`, `SkeletalMesh`, `SoundNodeWave`, `StaticMeshComponent`, `Model`, `Polys`;
  - property types can be read exactly from the script packages' export tables (an array's element is the export it
    holds): 71,563 properties, 4,035 arrays; URB_Bar's 10,603 arrays all typed and of the size their kind gives,
    bar an editor-only property.
- Later still, the same day: those four are in the repository and run on the whole install (the audit's
  `entriesOfSharedObjects`, `bakedTextureCaches`, `fieldsBeyondProperties` and `walk`), and they hold: 13 of 158
  classes keep numbers beyond their properties; every entry field is the same bar `FX_Shared`'s GUID and the
  `XComGame` package's net count; 18,513 baked textures name `Lighting`, 24 are whole in their package. The
  property count above took in functions' parameters; classes and structs have 24,925 properties and 2,293 arrays.
- **The transplanter is built** (`tools/bake/transplant.py`, with `tools/upk/schema.py`, `typed_props.py` and
  `native_fields.py`) and its oracle run over every base map against the next: of 318,982 shared objects, one
  map's bytes renumbered are the other's for 316,830 (302,067 exactly, 14,414 but for values one cook writes
  differently, 349 of plain classes). The rest is known: 490 of another size, 448 archetypes naming an object the
  other map lacks, 29 meshes with one material reference kept by one cook only, 24 class defaults with a net index
  of the map, 3 particle modules, and 1,158 objects of four classes whose native data has no layout yet
  (`FracturedStaticMesh`, `SkeletalMesh`, `Model`, `Polys`: refused when asked for).
- What one cook writes differently from another, and no renumbering explains: a material's `LightingGuid` and
  `ParentLightingGuid`, the last value of its compiled resource (a base material's last four bytes; in a material
  instance before its static parameters), and a 2D texture's cache GUID (a cubemap's faces).
- URB_Bar grown with two props of URB_PoliceStation (31 exports, staged: under the level, in no actor list) reads
  back as intended, offline.
- The copier (`native_copy.py`, unchanged) clones a staged actor as it clones one of the map's own, with seeds and
  a rebuild volume. A variant with a lamp post of URB_PoliceStation and an alien wall of CAbductor_Cliffside in the
  bar's car park is built and in the lab's test slot; our own exporter draws both from it with their materials.
  **Played and passed** ([EXP-37](experiments/EXP-37-foreign-props.md) run 1, 11 November): both draw with their
  own materials, stop a unit, give cover and come back after a save and reload. So the game takes a transplanted
  piece for one of the map's own, a base material new to the map finds its shaders, and the donors' baked textures
  are read from the shared cache. A full build's light for such a piece and the other families are still ahead.
- What it means: a piece can be copied from its home map into another with its dependencies, by renumbering alone,
  and it finds its shaders and textures there. Still to show in the game: a transplanted visible mesh drawing with
  its own material (EXP-37). The work is laid out in
  cross-map-assets-implementation-plan.md.

### T-30: A build stopped when a deleted piece stood outside the map's tiles (the tutorial map's backdrop pieces)
**Fixed** (11 November 2026, offline: `test_pieces_outside_the_maps_tiles_are_hidden_and_copied_without_a_rebuild`,
the reporting project rebuilt here; not played). Found from a user's build report (editor 0.4.0, plain EW,
`Act1_IntroLevel`, project TutorialPlus: 12 deletes, 5 copies, a quick build).
- What: `native_copy.py` ended with `ValueError: the hidden piece at [-3358.822, -3265.26, -1630.897, -1440.922, 16.0,
  143.629] crosses no tile of the map`, and the build failed at the light stage.
- Cause: the map's level volume runs y -1248..576 (62 x 19 x 12 tiles from x -5377). `StaticMeshActor_10` and
  `StaticMeshActor_9` stand at y -1631..-1441, two tiles past its edge, so with the quarter-tile margin and the ring
  of one tile they still reach no tile. `hide_tiles` raised for that instead of adding no rebuild volume. The other
  ten deletes and the five copies (two of them reaching past the edge, but crossing tiles) were fine.
- Fix: a piece outside the tiles has nothing to re-check. `hide_tiles` and `add_tiles_box` return None for such a box;
  the piece is still taken out of the Level's list (or the copy or cover block still made), with no rebuild volume
  and no seeds, and its manifest section's `tiles` (and a hidden piece's `volume`) is None.
- Not covered: a ladder copy outside the tiles (its top tile's volume, `tile_volume`) is untouched; a full (baked)
  build of the project was not run, only the quick build the report made.

### T-29: The viewer cut masked props away by their colour texture's alpha (the farm's tractors drew as glass)
**Fixed** (10 November 2026, offline: `test_material_rules` (`test_what_an_opacity_mask_input_samples`,
`test_a_masked_cut_out_follows_the_opacity_mask_input`), the Farm re-exported and looked at; a viewer-only fault, the
game never had it). Found in the editor: CSmallScout_Farm's tractors (`VEH_commercial.Mesh.TractorB`) showed only
their glass and a few orange lights in the editor.
- Cause: the viewer drew every `BLEND_Masked` material with the colour texture's alpha as its cut-out
  (`materials.profile`: `diffuse-alpha`). The game cuts by whatever the parent material wires to its OpacityMask input.
  - MINST_Tractor's parent, `GEN_MaterialParents.Obsolete_Materials.PROP_Objects_Old`, has an `OpacityMask` static
    switch, off for the tractor. Its cooked OpacityMask input is blanked (cooking keeps parameter nodes and blanks
    links to the rest), but the tractor is solid in the game while 99.6% of `Tractor_DIFF`'s alpha is under the 0.333
    clip, so with the switch off nothing is cut. Five more of that parent's 15 materials lost over 90% the same way
    (dairy tanks, blue pipes, a vent).
  - `GEN_MaterialParents.Master_Materials.PROP_Objects`, the common prop parent (240 materials on the exported maps),
    wires its OpacityMask straight to the `Spc_Ems_Mpc_Opc` texture sample's alpha (`MaskA`). Its colour alpha is
    unrelated: 12 of its materials lost over 90% to it (133 pieces on the exported maps: the farm's metal lamps,
    the tutorial's bike, a facade door, street lamps), and the others were drawn with the wrong mask (trash piles
    showed a brown smudge their real mask leaves out).
- Fix (export 19): `materials.opacity_input` reads what a cooked material's OpacityMask input samples: a texture
  parameter with one masked channel. The exporter cuts by that channel (`packed-alpha`, the colour drawn without its
  alpha), draws a material whose `OpacityMask` switch is off solid, and otherwise keeps the colour's alpha
  (PROP_DifOpc_Nrm, foliage, CarLift with its switch on). On the Farm 24 materials now cut by their packed mask and the
  tractor, lamps and trash piles draw right.

### T-28: A component with no mesh but a shadow map stopped a full build's shadow relight
**Fixed** (10 November, offline: `test_shadowmaps.MeshlessReceiver`, and the tester's project rebuilt to the end;
not played). Found by a tester on 0.3.1 (bug report `DLC1_1_LowFr_FILPBu_81c4-report.zip`, plain EW): a full build
of DLC1_1_LowFriends with 41 copies and 16 hidden pieces stopped in the relight.
- What: `relight.relight_shadow_maps` raised "TheWorld.PersistentLevel.XComLevelActor_16.StaticMeshComponent_166 has
  no static mesh in this package" from `component_box` (the quick reach test), which stands outside the per-receiver
  `try`, so one receiver stopped the whole relight.
- Cause: that component names no `StaticMesh` (None) and has no lightmap, yet keeps a shadow map of the dominant
  light (`ShadowMap2D`, export 6788). `shadowmaps.dominant_receivers` listed it as a receiver.
- Fix: `dominant_receivers` and `relight.receivers_near` leave out a component with no static mesh in the package (it
  draws no surface to relight).
- Checked: the tester's project (from the report) built here with `tools/editor/build.py` on the same map (same
  SHA-256), exported into a scratch cache: 168 lightmaps written, 98 shadow maps, no failed receiver (18 skipped: the
  16 hidden pieces and two by the exclusion rule).
- The tester needs a release with the fix (0.3.1 has neither T-27's nor this one's); release 0.4.0 has both.

### T-27: A lighting texture kept wholly inside the map stopped a full build
**Fixed** (10 November, offline: `test_fixture.TextureWithoutCacheName`, and the failed build rerun to the
end; not played). Found: a full build of URB_StreetOverpass with 13 copies stopped in "Make the edit in
the map and bake its lighting".
- What: `native_copy.py` failed cloning the copies' lighting textures: `lightmap_fields.texture_fields` raised
  "Texture has no own 8-byte TextureFileCacheName" (from `grow_fixture.clone_texture`).
- Cause: `XComDestructibleActor_18` (a copied piece) has a shadow map for `SpotLightToggleable_2` whose texture,
  `ShadowMapTexture2D_173` (1024 x 1024 G8, `NeverStream`), keeps all 11 mips inline and saves no
  `TextureFileCacheName` at all. The reader required one on every lighting texture. The audit reader already read it
  (cache None). Across the install's EW maps, 25 shadow-map textures in 10 shipped maps save no cache name
  (Act1_IntroLevel 4, DLC2_3_Furies 2, URB_Bar 1, URB_FastFood 1, URB_Highway1 4, URB_HighwayBridge 4,
  URB_HighwayFallen 1, URB_OfficePaper 1, URB_StreetHurricane 3, URB_StreetOverpass 4); after the fix every one reads.
- Fix: `texture_fields` accepts a texture with no cache name when no live mip lies in a cache (`cache` and
  `cacheNameOffset` None), and refuses one that has cached mips but no name; `lighting_fixture.Fixture.redirect` treats
  such a texture as one kept inside the package (edited in place, never moved to the variant cache) instead of
  refusing it as "not in Lighting.tfc".
- Checked: the build's own `native_copy.py --bake` command, rerun on the shipped map, finished (13 copies, 4 min); the
  copy's clone `ShadowMapTexture2D_299` stays inside the map with no cache name. The test writes the texture in place
  and reads it back.
- Still open: the shadow relight rewrites only the dominant directional light's shadow maps, so a copy keeps its
  original's shadow maps for other lights (here the spotlight's), as every copy does.

### T-26: A piece lit per vertex couldn't be copied or moved by a build
**Fixed** (9 November, offline; `test_native_copy.VertexLit` and `BulkOffsets`, and a copy full-built on each map;
not played). Found while checking T-25.
- What: a full build that copied CLrgScout_Stonewall's vine (`XComDestructibleActor_124`) stopped in
  `native_copy.lighting_textures`: "is vertex lit: its lightmap holds inline data the copy can't move". The compile
  report had no error or warning for it, so the editor let the edit be made and the build failed. A quick build
  never asked, and made a clone whose lightmap still named the original as its owner and pointed at the
  original's samples.
- Where: of the 96 listed maps here, only that vine and Temple Ship's four `AlienDoorVolume_96x96x256` pieces
  (`XComLevelActor_0`, `_2`, `_3`, `_4`: hidden volumes at the alien doors) have a mesh component with a vertex
  lightmap (lightmap type 1).
- The record, in the mesh component's own LOD data after the light GUIDs: the owner (the component itself), the
  directional samples' bulk record (8 bytes a vertex: 184 for the vine, 24 for a door volume), three scale vectors
  (36 bytes), the simple samples' bulk record (empty in all five). Each bulk record is inline and holds the
  absolute offset of its payload, 16 bytes on, as a texture's inline mips do. None has a lightmap in a mesh-swap
  record.
- Fix: `lightmap_fields` locates the owner and the bulk records; `native_copy.clone_assembly` gives the clone its
  own copy (the owner remapped to the clone, the bulk offsets moved to where the clone lies, as
  `grow_fixture.clone_texture` moves a texture's), in both kinds of build; after the write
  `check_vertex_lightmaps` reads every clone back, so a clone relocated later can't leave its offsets behind. A
  vertex lightmap in a mesh-swap record is refused.
- Still open: the relight writes texture lightmaps only, so the copy keeps the light of the place its original
  stands in (the relight lists it as skipped, "has no LOD-0 texture lightmap"); it does cast its shadow from its
  new place. For the door volumes this shows nothing: they are hidden. A vertex relight would compute the
  samples at the vertices and write them in place (the record's size wouldn't change).

### T-25: Two more maps whose full build stopped while reading the shadow casters
**Fixed** (9 November, offline; `test_props.py`, `test_shadows_bounce.Casters`, and a copy full-built on each map;
not played). Found by the scan made for T-24.
- CLrgScout_Stonewall: `CemeteryFoliage.Meshes.VineTop_2` (`XComDestructibleActor_124.StaticMeshComponent_1002`) is
  a caster whose `LightMapCoordinateIndex` is 1 while the mesh has one UV channel; it is lit per vertex (lightmap
  type 1), so nothing rasterises it. `lightmap_texels.component_mesh` raised "has no UV channel 1" for the shadow
  casters and for a piece's box alike.
  - Fix: `component_mesh` gives such a mesh with `uv` None; `rasterise` refuses it with the same message.
- URB_CommercialStreet_Terror: the properties of `StaticMeshActor_19.StaticMeshComponent_115` (a tree outside the
  tiles) couldn't be read ("Read of 8 bytes outside payload"), and `shadows.is_caster` asks for them outside its
  `try`.
  - Cause: the component's net index is 2315, and the map's name table has None at 2315. `props.props_start`
    tries the offsets a property block can start at and took those 4 bytes for the closing None, so the properties
    were read from 4 bytes early.
  - Fix: the closing None must be the plain name (number 0); here the first property's name stands where the
    number would be.
  - How far it reached: of 2,757,592 exports in the install's 3,052 readable packages, the start changes for 54,
    and each of them failed to read before and reads now. Among them, besides this tree: a light component each
    in CSmallScout_DirtRoad, EWI_ChryssalidHive, Addon_GollopChamber, Addon_PowerGenerator, Static_Barracks,
    patch_xcomhq-mp and XComShell; a floor component each in patch_alienbase2, patch_battleship_roof and
    patch_truckstop; a mesh component each in Act1_IntroLevel, Static_ScienceLabs, patch_clean_overlook,
    patch_researchoutpost and patch_rooftopconstr; the rest particle modules, emitters, a sprite, a light
    environment and prefabs' mesh components.
- After both fixes the caster read passes on every map package of the install but the lab's own `patch_exp05`
  (its borrowed meshes).
- Not checked: what the editor and the builds made of those lights and floor components while they couldn't be
  read. Maps exported before this keep what they had: the export version stays 18.

### T-24: A mesh's colour stream can be longer than its vertex stream
**Fixed** (9 November, offline; `test_formats.test_colour_stream`, and the reported project full-built here; not
played).
- What: a full build of URB_FastFood failed on another computer with `FormatError: Invalid colour stream`, whatever
  the edit (the report's was one copied car). It failed the same way here: the map file is the same.
- Cause: `FX_Cloth.Flags.Flag_B` (and `Flag_A`) saves 180 vertex colours for 90 vertices, the 90 colours twice
  over; the rest of the mesh reads as usual (its indices go to 89). `mesh.read_mesh` wanted exactly one colour per
  vertex. The relight reads every shadow caster, the flags among them, so the whole build stopped; the export only
  left the cloth out with a diagnostic, which is why the editor showed nothing wrong.
- Where: the two flag meshes only, in ten of the install's 456 map packages: URB_FastFood, URB_OfficePaper (both
  also as _EWI), URB_OfficePaper_Terror, URB_LiquorStore, URB_SlaughterhouseA, URB_Boulevard_Euro, and
  EWI_ChryssalidHive (there not a caster).
- Fix: the stream is checked against its own header and read as far as the vertices go (it is indexed by vertex);
  a shorter one is refused. Exports made from now on draw the flags' cloth.

### T-23: A tactical save holds the game's tile flags, readable without the game
**Fixed** (9 November; `test_save_tiles.py`, and EXP-28 run 1's save).
- What: until now, what the game's tile rebuild made of an edit (floor, occupied, cleared) was known only from what
  was seen in the game, or from probes a patch logged. A tactical save holds the battle's static tile store in the layout of
  the map's `XComWorldDataContainer` (`wdparse.py`): a 1,024-byte header, then compressed chunks as a cooked
  package's (tag `0x9E2A83C1`, LZO1X blocks), and in the decompressed data the store's header (the chunk count
  twice, the chunk order, the grid's dims). The dims alone occur elsewhere in a save too.
- Tool: [`tools/lab/save_tiles.py`](../tools/lab/save_tiles.py) `<save> <map.upk> --tiles … | --box …` prints each
  tile's flags, baked and saved, with F for a floor and O for occupied. It answered both of EXP-28 run 1's open
  reports (F-71, and the deleted wall's tiles) from one save.
- Not read: the stores after the static one (floor heights, pathing links), which the container's parser
  (`world_links.py`) would take the same way.

### T-22: A fractured mesh's painted fragments were read as object references
**Fixed** (9 November, offline; the wall tests of F-69 compare the copy's array with the original's).
- What: `FracturedStaticMeshComponent.EditorPaintedVisibleFragments` is saved as an array of 4-byte values holding
  bytes of 0 and 1 (16843009 is four set bytes). `native_copy.Walker.refs` takes any array of 4-byte values for
  object references, so a clone would have rewritten a value that happened to equal the export number of one of the
  clone's own exports (only numbers such as 1, 256, 257, 65536 can occur, so no build so far was affected).
- Fix: the property is in `NOT_REFERENCES`, with the brush and deco arrays found the same way.

### T-21: The viewer's export lists actors a build took out of the Level
**Open** (9 November, offline; a reading of our own variants only). Found while checking EXP-26 run 1's build.
- What: exported back into a scratch cache, the run 1 variant still lists `SpotLight_3` (deleted) and the lamp post
  `XComLevelActor_37` at its old place (moved: the build hides the original and makes a copy), neither marked hidden.
  The variant's persistent Level doesn't list either (`native_copy.level_actors`), and lists every edited and new
  actor, so the build is right.
- Cause: export.py reads every actor export of the package, whether or not the Level's actor list holds it. A
  shipped map holds them all; a Build's variant leaves a deleted or hidden actor's export in place and takes it out of
  the list only (native_copy's hides, native_lights' deletes).
- Fix (not made): mark or skip actors the Level doesn't list when exporting, so variant checks don't need the Level
  list. Until then, variant checks read the Level list for deletes and hides.

### T-20: A build's bake changes only its map's lighting
**Fixed** (9 November, offline; not yet played). A reference fact behind the editor's Quick build (`build.py --quick`),
which skips the bake to build in seconds.
- What: a quick and a full build of the same project revision (temple_improved, revision 13 of Temple Ship: 33 copies,
  7 hides, 14 break groups) were compared export by export.
  - The world data (the tiles: cover, movement, line of sight) is byte for byte the same.
  - native_copy.py's record of the edit is the same in both, export numbers aside: copies, tiles, rebuild volumes,
    hides, ladders, wall columns, floor cutaways, vans and break groups.
  - Every other difference outside the lighting is a shifted reference or net index. The full map's 66 extra lightmap
    textures shift the numbers of every export and net index after them (T-15).
  - What really differs is the lighting: lightmap and shadow map textures, and the lightmap part of 242 mesh
    components (their tagged properties are the same, references aside).
- Cause: in native_copy.py, `--bake` switches only the copies' own lighting textures, the extra lights that reach them
  and the relight; the edit itself is made the same way either way.
- Fix: Quick build runs native_copy.py without `--bake`, so its pathing and cover are a full build's. Its lighting is
  wrong: the copies read their originals' lightmaps (EXP-20 run 2), cast no shadows, and hidden pieces leave theirs
  (F-24). Still to confirm in the game: a quick build plays as the full build does, apart from the light.

### T-19: Police Station's standalone police light bars weren't part of their sedans
**Verified** (EXP-24 run 2, 8 November: the sedan moved with its light bar, none left where it stood, and the deleted
sedan took its light bar along; `test_compiler.test_a_part_the_glass_names_at_the_bodys_place_joins_the_car`,
`test_links.test_police_stations_car_glass_names_its_car_and_its_standalone_light_bar`, `browser_smoke.check_light_bar`).
- What: four of Police Station's sedans (`XComDestructibleActor_1056`, `_1059`, `_1062`, `_1072`) carry a police light
  bar (`ARC_SedanBPoliceAddon`, `_468` to `_471`) 2 units from the body that no prefab places with them, so the
  editor and the compiler took the sedan without it: moving the sedan would leave the light bar floating where it
  stood, and its glass's copy would drop the light bar's column entries.
- Cause: assemblies were joined by prefab, partner and door frame; only the glass's fragment columns name these
  parts (plan 2.3 and 3.3).
- Fix: export 16 records, for each fracturing piece, what its columns break (`breaks`;
  `scene_metadata.fragment_breaks`); `compiler.assemblies` joins to a car each XComDestructibleActor its glass names
  that stands at the body's place (within `PART_AT`, 8 units). On the seven maps in the cache exactly these four
  join. The page gives a pasted light bar its sedan copy's link tag (`app.js` `copyTag`).

### T-18: The Build couldn't size a door leaf
**Fixed** (8 November; `test_native_copy.test_a_door_leafs_box_comes_from_its_skeletal_mesh`).
- What: copying, moving or deleting a door failed in `native_copy.piece_box`: the leaf's `StaticMeshComponent` has no
  mesh ("has no static mesh in this package").
- Cause: a door leaf draws a skeletal mesh and saves an unused static mesh component beside it (plan 2.2).
- Fix: `piece_box` takes a skeletal component's mesh in its reference pose (the door closed); components without a
  static mesh have no lighting textures and get no extra lights (plan step G4).

### T-17: A project on a map whose package and records differ in case couldn't build
**Fixed** (8 November, found preparing EXP-22 run 2; `test_compiler.test_a_map_whose_package_and_records_differ_in_case`).
- Symptom: none seen yet; the compiler would have refused every edit on CSmallScout_Farm.
- Cause: the package is `CsmallScout_Farm.upk`, its records say `Name="CSmallScout_Farm"`. A project takes the
  record's name (the map browser's id, which Builds look records up by), the export and its pieces the package's
  (`sourcePackage`). The compiler compared them exactly: a `source-mismatch` for the project, a `level` error for
  each piece, and no assemblies.
- Also: `CIN_DropshipIntros` names the farm's landing `CsmallScout_Farm`, and `intro_copy.py` matched the record's
  case, so EXP-22 run 2's first build had no intro copy and would have landed no Skyranger (F-45 again).
- Fix: the compiler matches the map's name whatever its case and finds the pieces, assemblies and helpers under the
  package's own (`Compiler.package`); the spec keeps the record's name for the records. `intro_copy.same_map`
  renames a switch entry naming the map in any case (`test_intro_copy.test_a_map_named_in_another_case_is_renamed_too`).
  The landing zones and MiniMods rules use the records' case.

### T-16: The viewer drew pink where it found no colour texture
**Fixed** in the viewer's export 14 (8 November); checked by a scan of every map, not yet by eye on each.
- Symptom: pink pieces (the viewer's diagnostic colour) across LWR's maps: pink trees and wreckage showed on
  a crashed UFO map (CLrgScout_ForestTrench).
- Scan: every piece the 95 maps and their streamed packages draw, by the exporter's own rules (meshes read, textures
  not decoded). 2,810 visible pieces on 79 maps were pink, from five causes:
  - colour textures the compiled shaders sample under names the `_DIFF` rule missed (`pineBranchSplit` on burning
    pines, `Rough_Debris` on burning logs). The alien wreck debris (1,350 pieces on 29 maps) samples only
    `T_Alien_Destroyed`, a packed mask that draws as green blotches: it takes charred metal by kind instead;
  - diffuse parameters under other names (`Diffuse_Map`, `Diffuse Map A | CMod Mask`, `StaticScreenTexture`);
  - LWR's patch packages (`patch_clean_*`, `patch_<map>`) carry the materials of their pieces as stubs: an export
    with only its texture GUIDs and lighting GUID, no parent, no parameters. The game resolves them by path from the
    map, which is loaded first (the alien crates on the supply ship maps, the debris tiles on Nuked City);
  - fractured meshes' inside faces have no material (car glass, abductor railings): the game draws them only where
    a fragment has broken off;
  - materials whose colour is computed in shaders the cook stripped (the marsh bottom, burnt debris, water planes),
    or that live in another package (the highway bridge's cables).
- Fix: `export.diffuse_parameter`, `export.compiled_colour`, `materials.approximate_colour` (a colour by kind, else
  neutral grey, flagged in Import notes), `Exporter.section_material` (stubs and imports from the map's exporter,
  interiors hidden, other missing materials grey). After it the scan finds no pink piece; 35 visible pieces draw
  neutral grey and 1,811 a colour by kind (1,350 of them the alien wreck debris).
- Left: burning trees show their unburnt texture; colours by kind are guesses.

### T-15: Clones that keep their originals' net indices are duplicates to the game
**Verified** (EXP-20 run 6: no net-index error names a clone; the 10 left are the engine's own, as in older logs).
- Symptom: the game logs `Error: (AddNetObject) ... have duplicate NetIndex` at every load for each cloned
  component, shadow map and texture, and `RemoveNetObject` errors at a save and reload (EXP-20 runs 3 and 4b). It
  carries on regardless.
- Cause: `native_copy.py` gave only the new actors a fresh net index. Every other clone kept its original's.
- What the map holds: net indices are counted per top-level package. In URB_Bar's own space, 1,948 objects share
  index 0, and the game reports none of them. The rest are unique and below the package's net object count (7,578),
  except one dominant light component at 12,804.
- Fix: `package_grow.Grower.fresh_net_index` gives a clone whose original has an index above 0 the package's next,
  and the count grows. `native_copy.py` and `grow_fixture.clone_texture` use it for every clone. A clone inside a
  forced-export package is refused, since those count their own.
- Run 5's log: fixed for textures, shadow maps, damage actions and cues, but not for components.
  - A component's data starts with its template owner class (an empty reference, 0), and its net index comes after.
  - The writer read the 0 at the start and skipped the clone as unregistered.
  - The net index is the 4 bytes just before the tagged properties, for actors (after the state frame), components
    and plain objects alike. `native_copy.py` passes that place since the run.

### T-14: A read across a compressed chunk boundary hangs the game's loader
**Verified** (EXP-20 run 4b: the same content, cut only where an item starts, loads).
- Symptom: EXP-20 run 4 hung while loading the mission, twice. Windows logged it as "stopped responding", and the
  log stopped where the load began.
- Cause, most likely: `tools/upk/package_grow.py` cut its appended data into 1 MB chunks wherever the cut fell.
  - In run 4 a cut split one export-table entry's 4-byte field across two chunks. The game's loader serves a read
    from one chunk only.
  - The cooked maps never split a read: in URB_Bar no export's data and no table entry crosses a chunk boundary.
  - In runs 1–3 the cut fell between fields by chance.
- Fix:
  - The writer cuts appended chunks only where an export's data or a table starts.
  - Its write check refuses any export's data or table that crosses a boundary.
- A tool that grows or re-chunks a package must keep this rule.

### T-13: patchtool refused an editor spec with exactly one copy

**Fixed** (7 November 2026; [EXP-17](experiments/EXP-17-lighting-edits-in-game.md) run 11).
- Symptom: the first build of an added piece (one copy, no hides) stopped at patchtool's spec check: "boxes needs one
  box per name in from". Earlier editor specs had two copies (run 10) or none (run 9).
- Cause: `Read-Spec` read `boxes` through `Opt`, a function. PowerShell unrolls a list a function returns, so a list
  of one box came back as that box's six numbers, and six is not one.
- Fix: the copy's `boxes` property is read directly. The same spec then passed `t3d` (18 tiles planned) and the
  build.
- Not covered: other list-of-lists properties read through `Opt` would unroll the same way; `boxes` is the only one
  today.

### T-12: Pasting two copies of one original gave them one name, and the save merged them

**Fixed** (6 November 2026; [EXP-14](experiments/EXP-14-temple-variant.md) run 9).
- Symptom: two copies of an alien console were stacked and the pair pasted. Revision 4 saved one actor,
  `XComDestructibleActor_60_copy11`, with one pose and its template's mesh component listed twice. The compiler
  refused it (`template-changed`).
- Cause: `pasteSnapshot` named each pasted piece `<its original>_copy<the paste's serial>`. Two pieces copied from one
  original got the same name, and the project groups an actor's pieces by name.
- Fix: each pasted actor takes a serial of its own (the paste's first serial still tags its prefab groups).
  [`browser_smoke.py`](../tools/viewer/tests/browser_smoke.py) pastes a piece twice, then pastes both copies together,
  and checks four actors with names of their own and no repeated component. It fails against the old code (three
  actors) and passes on both maps.
- Projects saved before the fix keep the merged actor. Revision 4's lost console was rebuilt for EXP-14 run 9 from the
  paste's shift.

### T-11: patchtool took a test slot named after the base map for the base map's record

**Fixed** (6 November 2026; [EXP-14](experiments/EXP-14-temple-variant.md) run 2).
- Symptom: the redeploy at 15:28 rebuilt the Temple variant's record (`DefaultMaps.ini` line 184) from the test slot
  (line 42), with map family `URB_Bar` and an abduction. Before, it had been made from Temple's own record (line 182,
  `eMission_Final`).
- Cause: run 1b had named the test slot `TempleShip`. `Set-ShipConfig` takes the first `Maps=` line named after the
  base map as its record, and line 42 comes first.
- Fix: `Set-ShipConfig` skips the line `-Stream` points, which is never the base map's own record.
  [`test_ship_record.ps1`](../tools/patch/tests/test_ship_record.ps1) covers it with a test slot named `TempleShip`
  in a copy of LWR's config: 69 of 69 checks pass. A `deploy` at 15:39 rebuilt line 184 from Temple's own record.
- Not covered: a test slot named after the base map when patchtool is run without `-Stream`. It still takes the
  first line with that name.

### T-10: A standalone patch writer can target compiled helper settings, but is unproven

**Open** (6 Nov, [EXP-12](experiments/EXP-12-standalone-toolchain-audit.md), read-only audit).
The [dependency assessment](dependency-replacement-feasibility.md) separates direct cooked-file reading, which
our viewer already performs, from UDK's editor, script compiler and cooker roles.

- EXP-11's cooked patch embeds 14 classes and 107 functions. Its four placed helpers total 2,243 serialized bytes,
  all tagged properties with no native tail. Their property shapes, array counts/sizes and scalar values match
  the source map. Cooking embeds dependencies; decompression alone cannot replace it.
- Proposed first backend: preserve a qualified cooked template's code/object identities and write supported
  helper properties, then reuse the existing base-map seeding and variant configuration steps.
- Missing: variable-size property and name-table writing, offset/dependency validation, template provenance and
  versioning, and game checks including save/reload and coexistence with other patches. The current EXP-11
  package has not yet passed its own gameplay check.
- This could remove UDK from ordinary layout builds. Rebuilding helper code would still require UDK until an
  independent compiler/linker exists. Existing floor, lighting, cutaway and piece-family limitations remain.

### T-09: UDK can't save a package name over 30 characters

**Verified** (6 Nov, [EXP-11](experiments/EXP-11-static-placement.md): the 30-character
`patch_urb_bar_exp11static_b7f3` saved without the dialog). The editor named a project's patch
`patch_<map>_<project name>_<id>`, which came to 39 characters for EXP-11 (`patch_urb_bar_exp11staticplacement_b7f3`).
UDK's Save As then shows a warning: `Filename '…' is too long; this may interfere with cooking for consoles. Unreal
filenames should be no longer than 30 characters.` The hidden build kept meeting the dialog until its save timed out
after 3 minutes; nothing was saved.

- **Fix:**
  - The viewer names a new project's output so that both names fit in 30 characters (`project.js` `outputNames`):
    at most 12 characters of the map's name, then as much of the project's name as fits, then 4 digits of its id.
  - The compiler refuses longer names and says to save the project as a new one.
  - patchtool refuses a spec `name` or `map.shipAs` over 30 characters before it opens the editor.
- Projects made before the fix keep their names (no migration before the tool is public); saving one under a new
  name (Save as…) gives it short ones.

### T-08: Renamed-map registration assumes stream slot 1 is replaceable

**Verified** (6 Nov, [EXP-10](experiments/EXP-10-variant-stream-slot.md) run 1, on URB_Bar). Read-only check in
[EXP-09](experiments/EXP-09-editor-placement-audit.md): `Set-ShipConfig` in patchtool unconditionally substituted the
patch into `StreamingMaps[1]`. In the recorded Temple Ship map configuration that slot contains
`CIN_TP12A_ArriveTempleShip`; the old rule would replace its arrival cinematic. No Temple deployment was attempted.

- **Wider than Temple.** In LWR v2.06.03's `DefaultMaps.ini`, slot 1 holds an intro, a mission stream or a cinematic
  rather than a patch in 47 of 161 records with streams. Slots are sparse in 120 of 188 records (URB_Bar: 0, 1, 5).
  - Slot 5 is `patch_hide_randomized_objects` in 119 records.
  - In the lab's Bar logs, the travel loads only the slots before the first gap. Slot 5 arrives later through
    `AddStreamingMap`.
- **Fix:**
  - The spec field `map.streamSlot` takes a slot number (default 1, as before) or `"free"`: the lowest slot the base
    record does not use, added to the shipped record so every stream stays. That is slot 2 for both Bar and Temple.
  - patchtool warns when a numbered slot replaces a stream that is not a `patch_*` map.
  - Checked without the game: `tools/patch/tests/test_ship_record.ps1`, 66 of 66 against LWR's real records.
- **Verified in game** (EXP-10 run 1):
  - URB_BarSlot's record kept slots 0, 1 and 5 and added `patch_exp10slot` in slot 2.
  - The travel loaded slots 0 to 2, and `patch_hide_randomized_objects` streamed after the load.
  - `patch_bar`'s 28 actors loaded once, the intro played, and the patch's wall stood in the game with high cover.
- **Still to do:** before a Temple build profile is verified, test the renamed map's mission initialization and
  progression (plan M4).
- **Choosing the base record.** 65 map names have several records, and for 38 of them the free slot differs between
  records. patchtool takes the first record with the map's `Name`, so the editor must choose the base record by
  `DisplayName`. That is fine for URB_Bar.

### T-01: The authoring editor on the hidden desktop needs DirectX 11
**Verified** (3 Nov). With DirectX 9 it stops at a "floating point render targets" box, because DirectX 9 finds no
hardware on an undisplayed desktop. patchtool passes `-dx11` there.

### T-02: Everything that drives the editor runs on the hidden desktop
**Verified.** Window lookups and window messages only reach windows on the caller's own desktop. So patchtool runs
its whole build step there (HiddenRun), not just the editor.

### T-03: The cooker can't run on the hidden desktop
**Verified.** `UDK.com CookPackages` exits 3 there, with no log, with or without a console. patchtool cooks on the
user's desktop without a window.
- Never give it a new console: a new console opens in Windows Terminal, on the user's desktop.

### T-04: Changed scripts stop the editor at a prompt nobody sees
**Verified** (00:20, 4 Nov: patchtool compiled the changed scripts itself, then built). Extended 01:05: a failed
make deletes the packages it was rebuilding (`XComGame.u`, `XComMapEd.u`). The check only compared existing packages,
so the next build opened the editor into the prompt again. It now also counts a missing package as stale, going by
`EditPackages` in `UDKEngine.ini`.
- Symptom: "the editor did not open in 3 tries".
- Cause: the editor asks to recompile when a `.uc` file is newer than its package, and on the hidden desktop the
  question is invisible.
- Fix: patchtool runs `UDK.com make` first when any package is older than its sources.

### T-05: Game functions must be declared in the UDK-side stubs
**Verified.** The authoring XComGame classes are stubs. Any game function the patch calls must be declared there with
the game's exact name and signature; the body doesn't matter. Added so far in `XComDestructibleActor` and
`XComWorldData`:
- `ApplyDamageToMe`;
- `RebuildTileDataExtents`, `IsRebuildingTiles`, `SetRebuildTileProcessRate`, `IsLocationFlammable`.

The real code is in `<lab>\reference\XComGame-decompiled\`, and LWR's mutators are in
`<lab>\reference\XComLZMutator-decompiled\`.

### T-06: The game log runs behind
The game writes `Launch.log` only when its buffer fills: about a minute behind during play, and longer when the game
sits idle. An F9 look can come before the log lines for what it shows.

### T-07: Saving crashes while WSL2's hypervisor runs
**Accepted.** A save crashes (Address 0x0) because of the exe's CEG CPU check, not the mods. Either test without
saving (autosave off), or turn the hypervisor off yourself (`bcdedit /set hypervisorlaunchtype off`, reboot; `auto`
restores it). The copy protection's stored values must never be patched. Since 7 November 2026 the hypervisor is
off on the test PC, so game checks can save.
