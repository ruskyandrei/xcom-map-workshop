# EXP-259 · Height fog and visibility on The Harbor

29 December 2026 · LWR 3.00.02 · F-1072

The reported view retained unit markers and the interface over a nearly
uniform violet field. That appearance alone cannot distinguish atmospheric
fog from tactical fog of war or another rendering fault. The exact package
and renderer used for the report are unknown.

## What the maps contain

Read the persistent world's `XComHeightFog` and `DefaultPostProcessSettings`
with [the atmosphere reader](../../tools/viewer/atmosphere.py). The table
uses the first twelve digits of each map package's SHA-256.

| TheHarbor build | Package | Enabled | Density | Height | Falloff |
| --- | --- | --- | ---: | ---: | ---: |
| v4 | `40efa9747ddc` | Yes | 0.325 | 1100 | 0 |
| v4 scenery test | `d12e2cbaff3d` | Yes | 0.325 | 1100 | 0 |
| Scenery test with positive falloff | `163c641cd9ba` | Yes | 0.325 | 1100 | 0.5 |
| V9 archive | `0ef659c3a6c4` | Yes | 0.05 | 0 | 2 |

All four have maximum opacity 1 and start distance 0. The V9 archive's
README and INI still say v7. All five installed files matched the archive
byte for byte. Its fog, post-processing and environment colour match
`URB_OfficePaper_EWI`, with no post-process volumes. The earlier map
also had different fog colours, a blue tint and a lift in blue shadows.
Comparing those releases alone cannot isolate any one change.

The private scenery test omits 259 off-grid props from v4. Its fog
values match the original. For a controlled pair, [the package
writer](../../tools/upk/package_edit.py) changed just the falloff in that
test copy. The two decoded payloads differ by one byte. The pack INI
and both intro packages are identical.

## Why check falloff

The [Falloff slider](../../tools/viewer/web/atmosphere_rules.js) goes
down to zero. The [preview](../../tools/viewer/web/atmosphere_shader.js)
uses at least 0.001 in map units, while the [compiler](../../tools/editor/atmosphere_edits.py)
and [writer](../../tools/bake/native_world.py) preserve zero. All 95 maps
with enabled fog in the [97-map catalogue](../../tools/viewer/atmospheres.json)
have falloff of at least 0.2. Their highest density is 0.2.

For the deck at Z 210, with a camera 1256 units away at 45 degrees,
the preview's `fogAt` predicts 17.8% fog at falloff 0 and 20.5% at
0.5. It gives exactly the same result for 0 and 0.001.

Read the game's exponential height fog pixel shader in the SM3 global
cache with [the shader decoder](../../tools/upk/sm3.py). It guards the
vertical ray distance near zero, then multiplies it by scaled falloff.
For that product `x` it computes `(1 - exp2(-x)) / x` using a reciprocal
and a multiply. Zero falloff can therefore put zero on both sides of the
division even with a normal camera angle. How the renderer handles that
multiply can affect the whole scene. The map's enabled flag is separate.

## Controlled battles

Used [one hidden lab runner](../../tools/skills/game-test/SKILL.md) with
the test squad and Sectoid pods. Each start loaded `TheHarbor` at
1280 × 720 under DXVK 3.1.1. Checked the main level in
`getall WorldInfo XComHeightFog` separately from the streamed intros.
The component queries returned no values. We did not read the shader's
live constants.

The two private v4 builds started with VSync off and the same
[DXVK floating-point emulation setting](https://github.com/doitsujin/dxvk/blob/v3.1.1/dxvk.conf#L536-L546)
of `False`. This tests a different way of handling multiplication by
zero. It is a diagnostic setting for the lab. Both battles picked the
deck. At density 0.325 and falloff 0 the deck looked clear. Changing
only falloff to 0.5 produced a translucent violet haze at the same
landing and again at the fixed camera over (817, 1634, 210). Soldiers
and the ground were visible in both. In the matched landing shots,
84% of pixels changed by at least four levels in one or more 8-bit
channels between builds. The command `show fog` did not visibly remove
the haze. Less than 3% changed by that measure across the command in
either battle, including idle motion.

The [DXVK interval override](https://github.com/doitsujin/dxvk/blob/v3.1.1/src/d3d9/d3d9_swapchain.cpp#L118-L146)
made the two VSync settings explicit. The initial swapchain log alone
does not establish the interval when [dynamic switching](https://github.com/doitsujin/dxvk/blob/v3.1.1/src/dxvk/dxvk_presenter.cpp#L147-L149)
is available. The first V9 run with VSync requested ended after the
landing picture because a logging character could not be printed.
The repeat used the interval override.

The V9 battles with forced intervals 0 and 1 logged immediate and FIFO
presentation respectively. Both picked the yard. In the opening frames
93.5% of RGB pixels matched exactly. Both showed soldiers, containers
and ground at the landing, at the first alien turn and on XCOM turn
two. Looking instead at the unoccupied deck showed a dark navy field.
In the v4 scenery test with interval 1, lifting tactical fog of war with
`ToggleFOW` exposed the deck at that same camera. Turning it back on
hid the deck again. The occupied landing was clear throughout the
ordinary v4 checks, including an earlier VSync-off start.

## Deliberately opaque control

A third private copy (`ba3cb245fc5c`) kept the 0.5 falloff and changed
only the density float from 0.325 to 64. This deliberately extreme value
is outside the slider range. In this battle terrain and soldier bodies
disappeared behind a flat violet field while unit markers and the HUD
remained visible. Neither `show fog` nor switching to unlit view cleared
the field. Lit view was restored.

The most frequent RGB value in the game capture was (79, 67, 96), versus
(98, 85, 113) in the reported gameplay area. The hues differ by about
three degrees, but the report is lighter. This is a useful visual match
for fully opaque height fog. It does not demonstrate how the reported
game reached that state.

## What remains open

The V9 map removes the zero falloff and returns to stock fog values.
Use a positive falloff for haze. To disable height fog, clear its
enabled flag. Check the built map in a fresh battle.

No tested release produced the reported failure here. These captures
sample individual frames in a window under DXVK. They cannot exclude
intermittent flashes, native Direct3D 9 behaviour or a display-specific
fault. The tests used fresh starts, with no live VSync change or monitor
reconfiguration. On an affected system, record the package hash and the
unchanged view before switching VSync, after switching and after switching
back. If both settings work after the change, the recovery alone does
not identify a failing setting.

After each exit the lab configuration, saves, logs, screenshots, temporary
DLLs and staged pack were checked against the starting state.
