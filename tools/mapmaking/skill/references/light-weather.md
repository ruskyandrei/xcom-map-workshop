# Light, time and weather

Read this when you set a map's time of day, fog and colour, place lamps and room lights, add fires, snow, rain, mist
or other weather effects, or judge how a map looks. Light is the part of a map least like what the editor shows: a quick
build is lit by where pieces came from, the fog only changes with a new build, and colour and shadow are told only by
a baked build or the game.

## Time of day, fog and colour

On a flat New map starter, use `mapmaker settings time <key> 13:00 --sky follow` for midday: the
starter's own sky is the Bar's night dome, which stays behind a day light unless the Sky row is
changed, and `--sky follow` takes the dome the hour picks (`mapmaker settings show <key>` names it,
and `--sky own` or words of another sky's label choose otherwise). Replacing the backdrop needs the
scanned piece library. Use a baked build to refresh the starter's static sunlight on the ground.

The sky dome is the backdrop. The sky light fills shade and lights moving units. A midday
preset can still give a cool cast. For warmer shade, set the sky light colour and strength
under Sun, moon and sky > More after picking the time. Check the saved light, sky and
custom settings with `mapmaker settings show <key> --json`. A custom value stays set when
the hour changes. Keep the sun high for short shadows.

On a resized flat starter run `mapmaker build <key>` with lighting. When the starter lacks
sky lighting, the bake uses the current sky and sun and fits the character light samples
to the playing grid. Check soldiers in sun and shade at each landing and near the far
edges in a fresh battle. The Game look does not show the game's lighting on moving units.
Tactical fog of war and the atmosphere's height fog are separate.

**Check background light before adding lamps.** In a baked build, look across the landing at
a roof, a wall in shade and a path between lights. If those surfaces disappear even in sight,
adjust the sky light and the sun or moon. If only unexplored terrain turns black, check
`postProcess.XComFogOfWarColor` in `mapmaker settings show <key>`. New maps start with
the Bar and Pier's dark blue. Older projects keep their saved settings. A generator can use
`d.colour(XComFogOfWarColor=[0.054902, 0.070588, 0.121569, 1.0])` for that blue.
`HaveSeenTintColor` controls previously explored terrain. Compare all three states in a
fresh battle with fog of war on. The editor preview cannot show the squad's actual visibility.

- **Start from a base whose light already fits** (see [base map](base-map.md)); far scenery keeps its baked light
  whatever the new time.
- **Set the time first, by command:** `mapmaker settings time <key> <hours>` drives the editor's own time bar
  (Map settings, Sun, moon and sky) and saves. The time bar writes the project's `sun` record (the sun or moon's
  direction, colour and brightness, the sky light, and the sky dome where the Sky row follows the time, which
  `--sky follow` chooses) and the fog and grade
  members that go with the hour. On a map `mapmaker new` made it writes them into the map's base too, so every
  later `mapmaker generate` keeps it; set it again only to change it. On a project the user already has (fetched or
  published) it changes the working copy alone, which `mapmaker put <key> --editor` sends on their word. Never invent
  a `sun` record's numbers. An answer that says partial saved the project and left a step of its own undone: run the
  same command again, which saves nothing twice.
- **Then fog and colour on top, in the generator.** The project's `atmosphere` holds only the fog and post-process
  values that differ from the base map's own; `mapmaker settings show <key>` lists what the project sets beside
  the base's values, which is where to start from. `d.fog` and `d.colour` write members over what the time bar
  set, by the game's own names:

  <!-- api -->
  ```python
  def generate(ctx):
      d = ctx.doc
      d.fog(FogDensity=0.032, FogHeight=535, FogHeightFalloff=5, FogMaxOpacity=0.70, StartDistance=720)
      d.colour(Scene_Desaturation=0.15)
  ```

  `FogDensity` runs from about 0.012 (a thin haze) to 0.05 (thick); `StartDistance` is how far from the camera
  the fog begins; `LightInscatteringColor` and `OppositeLightColor` are the fog's two colours, `[r, g, b, 1]` from
  0 to 1. A member given as `None` is the map's own again.
- **Read the base's fog when choosing.** A warm sun under a thick dark blue fog (density 0.05) reads as dusk; a thin
  pale haze (about 0.012) reads as day.
- **Keep height fog falloff positive when fog is on.** In `mapmaker settings show <key>`,
  look for `fog-zero-falloff`. Both settings and compile check inherited values.
  At zero the preview stays clear and the game can handle the value differently
  across renderers. Use the base map's positive value or try
  `d.fog(FogHeightFalloff=0.5)`. To turn height fog off, use `d.fog(bEnabled=False)`.
  Rebuild and check the landing in a fresh battle with the squad and terrain in view.
- **The New map's fog is off.** `mapmaker settings show <key>` says so (`fog.bEnabled`, the map's own False): the fog
  colours the hour sets draw nothing in the game till `d.fog(bEnabled=True, FogDensity=0.012)` turns it on, and
  without it nothing lifts a surface the bake leaves unlit. In a baked build, the exposed faces inside a broken
  made wall take a little indirect light from nearby outside faces of that wall. A wall in total darkness stays
  dark. Leave fog off if the horizon should stay clear.
- **Keep a coping attached.** A separate strip on top of a low wall can shade the exposed faces and
  stay suspended after a blast. A plaster look's trims on a stone wall's faces
  ([pieces](pieces.md#a-faces-trims-and-a-walls-fragments)) break and light with it.
  To attach a thin cap, use [Join cap or the wall's cap argument](pieces.md).
  Leave it separate only if it should survive that break.
- **Check a morning or evening from both heights,** the battle camera and low over the ground. A morning that worked:
  07:45, heading 265, an amber sun (255, 185, 112 at 1.09), a blue sky light (124, 163, 185 at 1.30), and fog clear
  for the first 720 units. Fog density 0.018 left a far building very crisp; 0.032 at height 535 with falloff 5 and
  maximum opacity 0.70 kept the long sight lines legible.
- **At night, leave mist emitters out and keep the fog near the base map's.** Eight low mist cells and a pale fog
  laid an even haze over all the ground, indoors too: cars and snow could not be made out. A dark scene has nothing
  to outshine a pale fog.
- **The fog can't be tried in a running game:** it is copied to the renderer when the level loads. Each try is a
  quick build and a new start, so settle it in the editor's Game look first and confirm with few builds.
- **A known fault:** on `URB_Bar` given another time of day, the map is lit by the new sun but soldiers are not
  shaded by it in the game. There is no workaround; say so if a map on that base changes the time.

## Judging light

- **If identical pieces differ at a seam, check the last bake.** In Game look the editor can use
  baked light on one piece and live light on the next. Changing a lamp can switch an entire
  piece to live lighting if its bounds touch the lamp's old or new radius. Compare the same join
  in Neutral and Game looks, then check it after a fresh `mapmaker build <key>` with lighting.
  In View options verify which build is lighting the preview before changing the material.
  The workspace bake stays in the workspace. After a transfer the user can bake the project
  in their editor to update its Game look.
- **A quick build is lit from where its pieces came from.** Use it for geometry, cutaways, cover, movement and sight,
  not for colour. Drawn walls, floors and ground take one flat sample from the nearest eligible
  piece still in place. When no sample is available, they keep their donor's lighting, even
  if that donor was removed. In the manifest kept by `mapmaker build <key> --quick`, check
  the light stage's `quickLighting.inherited` count and examples. Bake to judge colour and shadows.
- **Use the Neutral look to judge the fit of textures,** and the Game look for mood. Night maps are too dark to judge
  a shape in the Game look: take the same pictures in Neutral.
- **Label pictures from an unbaked build as unbaked** in reports.
- **Compare baked pieces with the game's own:** `mapmaker check light <key> <mesh>` reads how a built map's pieces of
  a mesh are lit (lightmap kind, colour scale, shadow maps, lighting flags) beside the same mesh in its own map.

## Lamps and room lights

- **Set the radius for reach and Falloff for the fade.** Lower values keep a point or spot light brighter farther
  from the source. Higher values make it fade faster within the same radius. Use `falloffExponent` in a change
  list or `falloff` in a generator (0.1 to 64). Compare at the same distance with brightness and radius fixed.
- **Indoors every room gets a light; outdoors every lamp post gets one.** Write brightness, radius and colour per kind
  of lamp once and reuse them.
- **A room under a roof with no light inside bakes dark, as the game's own do.** The bake lights its floor and walls
  only by the lights inside it (the roof keeps out the sun and the sky), and a roof cut away or broken in battle leaves
  them as baked: a closed upper storey with none drew its floor black from above. After a baked build, look at each
  storey from above in the game look (`mapmaker shots floors <key>`) before calling a room done.
- **A building's lights don't come with a paste** (see [prefabs](prefabs.md#pasting-a-game-building)).
- **Things come with their light:** a lamp post, a fire, a fog pod (a green light over it), lit headlights (only on a
  car that could be running). Group a lamp post with its light so a later move takes both.
- **Switch off lights, emitters and ambient sounds when a prop breaks.** In a map or prefab,
  group the breakable prop directly with the items that should stop. Pass `together=True` to
  `d.group` or `p.group` (see `mapmaker api group`). One prop is enough. Keep each target on
  initially. Lens flares, buildings and protected mission objects are skipped. Nested groups have
  their own setting. Check `mapmaker compile <key> --json` for `groups[].breakEffects` and
  `group-effect-skipped`. Use `mapmaker build <key>` with lighting when linking an existing
  static lamp so its old light leaves the ground. Quick and full builds trace shadows for
  switchable lamps from the geometry at build time. The editor previews these lamps without
  their shadows. In game, compare the floor behind a wall with an exposed patch at the same
  distance. Destroy the linked prop and check that the exposed patch goes dark as well.
  Breaking a wall during play cannot recalculate the lamp's shadow. In the build's
  `manifest.json`, look in the stages for `lights.liveShadows`. Each lamp lists its receiver
  count and any pieces without usable lightmap coordinates in `withoutUVs`.
- **Copy a stock set together.** Use `mapmaker scene near <map> <actor> --radius 320` to find
  the emitter or sound to include. Keep the donor actor identities and relative positions or put
  each set in a separate group. Build can restore a stock link even when Break together is off.
  A mission script is separate. In battle, break one copy and check the original and other copies.
  Check the beams and the light on the ground separately after the blast clears.
- **Ceiling fittings hang in the storey above's slab** so they cut away with the right floor (see
  [buildings](buildings.md#a-storeys-parts)).
- **Look at lamps standing on made floors in the game:** whether light reaches across a made floor or ground patch is
  only told there.

### Lamps that fit the place

- **Lights fit the place.** Park lanterns (`ParkLampPost_B`) round a remote outpost read as city street lights.
- **An outpost, a yard or a depot** is lit by plain floodlight posts (`LightPost_Tall` from `DLC1_2_CnfndLight`, a
  steel post 594 high on a concrete foot; fewer and brighter: radius 980, brightness 3) and by floodlight heads over
  doors (`FloodLightA`, the Research Outpost's: at no turn it looks toward -x; 16 off the wall's face, 166 over the
  floor, with a small light 70 out from it).
- **A radio mast** (`RadioTower` from `URB_PierA`, 2,566 high) past the fence says "outpost" from every side.
- **Hanging lanterns on a cable** follow the cable's sag (see [placement](placement.md#what-holds-it-up)).

## Weather

- **For continuous rain on a New map**, use `mapmaker settings rain <key> on` or tick
  **Continuous rain (game only)** in Map settings under Fog and colour. Check
  `mapmaker settings show <key>`. Use `mapmaker settings rain <key> off` to disable it.
  Quick and baked builds add the intro's moderate storm, including rain audio, rumbling thunder
  and intermittent lightning flashes with delayed claps. Tell the player to expect flashes.
  Background sound plays separately. Leave it off if it would double the rain.
  The build manifest's `rain` entry records the preset, sound cues, light strength and volume bounds.
  This option is experimental. Only the game plays the storm. Check the sound at the landing,
  flashes over several turns, rain outdoors, shelter under roofs and transitions between storeys.
  Existing game maps keep their own weather.

- **A blizzard is four things:** a background sound, falling-snow emitters in a grid over the whole map with their
  parameters, low mist emitters, and fog and light. Mist emitters hide the editor's Game-look picture more than they
  do the game.
- **Keep falling-snow cells off the buildings** (their flakes show over a cut-away room) and blow them away from them.
- **Snow drifts and clumps glow in the fog of war** (see [pieces](pieces.md#what-a-piece-does-in-battle)); under a
  blue moon that shows most.
- **Snowy pines** show their crowns in both editor looks. The game can switch to a bare trunk up close.
  See [tree clearance](pieces.md#pieces-that-are-cheap-and-telling).
- **The intro uses continuous rain.** In `Act1_IntroLevel`, the live `XComWeatherControl` and `XComRainVolume`
  work with a `ModerateStorm` setting on `WorldInfo`. The controller creates `RainDirectional` and `P_Splashes`
  at runtime. Searching the placeable effects alone misses this weather system. When checking another map,
  look for the controller, volume and storm setting together. Check falling drops outdoors and shelter under a
  solid roof in the game. A wet surface, a storm sound or a still editor picture cannot confirm either behaviour.
- **Check the direction of local water effects.** Compare pitch and roll with the source actor.
  A copied drip line aimed with yaw alone can spray sideways. The Hurricane street's ragged
  drip line points down at a pitch of -90 degrees. Inspect it from the side in game. For standing
  water use a puddle mesh.
- **For wet surfaces and local splashes**, search `FX_Water` with `mapmaker library puddle` and `mapmaker library drip`.
  The placeable pieces include
  - standing and running water as flat meshes: `ASE_Puddle_Simple`, `ASE_Puddle_Simple_B`, `ASE_Puddle_Rivulets`
    (and `_Half`), `ASE_Flow_Wandering`, the gutter runs `ASE_Gutter_Long`, `_Short` and `_Corner`, and the
    `ASE_Water_Stream_` and `ASE_Water_Flow_Hump` pieces;
  - drips and splashes as effects (kind Water): `P_Drip_Line_Ragged_Variable` (water dripping off an edge in a ragged
    line), `P_Drip_Single`, `P_Drip_Line_Placid`, `P_Spouting_Water`, `P_Splash_Combined_Flowing` and
    `P_Flat_Splash_Flowing`.

  The game's storm-hit street, `URB_StreetHurricane`, shows how they go together: it places running water and
  puddles (`ASE_Flow_Wandering`, `ASE_Puddle_Simple`, rivulets), drip lines, splashes and spouting water, floating
  and blowing trash (`P_Trash_Floating_Stream`, `P_Trash_Blowing_Constant`), and plays the background bed `Hurricane`
  (`SoundHurricane.HurricaneLoopCue`; `mapmaker settings sounds` lists it). Study where each stands with
  `mapmaker scene pieces URB_StreetHurricane --kind effect` once it is prepared. Whether a bed carries rain is only
  heard: listen to it before choosing it (see [missions](missions.md#background-sound)), and set a wet night's mood
  with the fog and light (above).

## Effects that make sound

- **A fire's crackle is its particle system's,** not a sound to place: the game plays a small, medium or large fire
  cue (`FireSmallCue`, `FireMedCue`, `FireLargeCue`) where the effect is, and each cue limits how many play at once
  (two for the small one). Birds' calls come with their effects the same way. The Add panel's Sounds: Fire lists the
  effects that crackle, each with a Sound tag. Listen for a copied fire in the game check.
- **Effects that start off and wait for a script never play as copies** (`effect-starts-off`): leave them out.
- **An effect's values** (scale, starts on, its parameters) can be set on a copy or an override; a sound's radii,
  volume and pitch too (see [missions](missions.md#background-sound) for measuring them from the play camera).
