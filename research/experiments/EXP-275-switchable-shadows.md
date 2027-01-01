# EXP-275 · Local shadows for switchable lights

1 January 2027 · Enemy Within with Long War Rebalance 3 · F-1089

## Native format

[EXP-271](EXP-271-group-switches.md) used a shared white mask. It let a lamp
switch off, but it also let the lamp shine through walls. Compare the SUV's
`SpotLightToggleable_2` in `URB_Bar` and the four `PointLightToggleable`
actors in `DLC2_3_Furies` with each map's moon.

- All 138 local `ShadowMap2D` exports for these five lights omit
  `bIsShadowFactorTexture`, whose default is true. The 2,091 directional
  records explicitly save false. Both use G8 textures. The old reader
  interpreted an absent flag as a distance field. Staging a foreign
  receiver could then give a headlight's shadow map the new moon's GUID.
- Where the local maps have corresponding texture lightmaps, their
  rectangles match in texels. Bar's road uses a 190 by 190 rectangle.
  The lightmap UV channel addresses the rectangle through its own
  coordinate scale and bias. Its origin is a whole number of texels.
- Mixed 2 by 2 blocks of 0 and 255 give 135, 186 and 223 in the next
  mip for one, two and three lit samples. Average linear visibility
  before encoding each level as `floor(255 * visibility ** (1 / 2.2))`.
- The [tracer](../../tools/bake/live_shadows.py) uses the edited actor
  list, world transforms, shadow flags and transmitting material rules.
  It samples 16 positions on the lamp's finite source at each receiver
  texel. The light's range, colour and cone still come from the game.
  The [writer](../../tools/bake/live_lights.py) keeps the result inline
  and binds it to the lamp's `LightGuid`. A component without a usable
  lightmap UV layout cannot read a 2D mask. The fixture lists these
  components under the affected light's `shadows.withoutUVs`.

## Two narrow walls

On Bar's street, make two placements. Use X = −1344 for the red point
and X = −576 for the green spot. Give each lamp brightness 10 and
radius 520 at (X, −768, 180). Aim the spot down and east with rotation
(−8192, 0, 0) and 32° and 49° cone angles. For each, place a copy of
`XComDestructibleActor_180` at (X + 116, −723, −33) with rotation
(0, 16384, 0). Group a copy of `XComDestructibleActor_13` at
(X − 144, −816, 0) with its lamp using Break together. Keep the stock
landing and leave the two panels outside the groups.

Test the sight lines from each lamp to the road at Z 3. For offsets
180 to 260 in steps of 20 along X, the center at Y −768 and both
offsets of 48 in Y are blocked by the panel. Both offsets of 144 are
clear. Removing only that panel from the ray test clears the center.
All 50 probes agreed. The written maps of the two road sections,
`XComLevelActor_244` and `XComLevelActor_242`, read 255, 0, 0, 0, 255
across the five positions at X + 216, with intermediate values on the
shadow edges. Each uses a 256 by 256 texture with a one-texel border
before the rectangle.

## Battle comparison

Use the hidden lab and its standard squad. Run the previous quick
build and the new full lighting build in separate battles on the same
street. Use matched overhead views centered on each wall. The first
build showed colour on both sides of each panel. In the second a dark
shadow extended behind each wall while both lamp components were on.
The third view of each wall checks the ambient level after switching
off that lamp.

Mean channel values in 17 by 17 pixel patches in the 1280 by 720
captures. The center behind the panel is (500, 325). The two exposed
patches are (555, 150) and (455, 490).

| Lamp and channel | Stage | Behind | Side A | Side B |
| --- | --- | ---: | ---: | ---: |
| Point, red | Previous | 107.3 | 97.1 | 89.7 |
| Point, red | Traced | 28.1 | 97.0 | 89.6 |
| Point, red | Off | 28.1 | 27.0 | 27.6 |
| Spot, green | Previous | 118.1 | 104.0 | 99.7 |
| Spot, green | Traced | 31.4 | 104.0 | 99.5 |
| Spot, green | Off | 31.4 | 30.6 | 31.2 |

The first aims picked the tops of the kegs. Use the adjacent pavement
instead, at (−1489, −913, 64) then (−721, −913, 64), with
`ExplodeIt 155 1 1000`. Each keg went from 90 to zero HP. The point
went out first with the spot still on. The spot then went out. Both
panels kept 90 HP. The game exited normally after each test. Inventories
of the lab deployment, map pack, settings, saves and temporary files
matched their respective baselines after restoration.

Rebuild in both modes. All 21 point and 31 spot top mips matched
between quick and full builds. The final full map and lighting cache
were byte-identical to the pair tested in battle. The editor previews
local lights without these shadows. The maps describe geometry at build
time and remain fixed during destruction.
