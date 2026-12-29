# EXP-261 · A swimming whale and fish in a tactical mission

29 December 2026 · Workshop 1.0.1 · LWR 3.00.02 · F-1075

## Question

Can an Alien Base variant play ambient animation during combat, including
tail movement on imported animals? The previous [rim trial](EXP-260-alien-base-variants.md)
had moving particles beside a static school. Its retained entrance, first
room and outside reef provide a control.

## Experimental method

Use a copy of a quick build, outside rotation, in the marked lab. The
[model importer](../../tools/mapmaking/skill/references/models.md) supplies
rigid meshes and materials. It does not play skeletal animation. The
following additional package edits are experimental. No installed command
adds this motion.

1. Use the camera-free background movement in the Gangplank level as a
   structural reference. In a separate package copy add an Engine
   `InterpActor` per moving part under the persistent level, with a
   `StaticMeshComponent` and a `DynamicLightEnvironmentComponent`.
   Bind the build's own mesh and material. Disable collision, path
   collision and shadows. Replace the temporary placements in the level
   actor list so the original poses are not also drawn.
2. Add one `SeqEvent_LevelLoaded` to the main sequence. Connect Loaded
   and Visible to Play on one looping `SeqAct_Interp` per distinct
   period. Link its `InterpData` and one object variable per named
   group. Give each group a world-space `InterpTrackMove` with the same
   time keys for position, Euler rotation and lookup. Write the rotations
   as roll, pitch and yaw in degrees, unwrapping heading through a turn.
   Keep dependent parts on the same action. No camera, director, soldier,
   turn or objective link is involved.
3. Give new exports their own net indices and preserve all 872 original
   main sequence entries in order. Read the result back using the
   [track reader](../../tools/upk/intro_flights.py). Compare actor
   bindings and every saved position and angle with the authored
   float32 keys. Check the original export payloads other than the
   level actor list and main sequence. Compare file digests before
   staging the copy with its corresponding entrance.
4. In a normal-fog assault, reach the first player turn. Keep the camera
   fixed against the coral while collecting native frames. Read the actors'
   locations and rotations from the live game. Rotate the view, then
   check motion after a tactical save and load. Use the
   [hidden runner](../../tools/skills/game-test/SKILL.md) with one session
   at a time and restore the lab between builds.

## Moving a school

Replace seven fixed shoal placements with five independently moving groups
using the existing meshes. One 16-second game-time loop contained 97 keys
per group. The 485 transforms read back correctly. The first turn gave
control to the squad. In 130 fixed-camera frames the schools crossed
the coral and repeated after about 12 real seconds at the battle's
1.333333 time scale. A second view also showed movement. The five actors
continued to change position after reloading. The fish within each group
were still rigidly attached to one another.

## Articulating the animals

Use an original 24 m baleen whale with a separate tail stock and flukes
and a 1.4 m fish with a separate tail. Import the five parts in metres
with the pivots at their joints. At the game's 64 units per metre the
whale's first joint is 384 units behind the body pivot. The flukes start
307.2 units behind that joint. Each fish tail starts 24 units behind the
body pivot, scaled with its fish. At each key rotate the local offset by
the parent's world rotation and add its position. Phase the whale's
vertical strokes along the chain. Vary lateral tail yaw and stroke phase
between fish.

The whale travels on an ellipse beyond the low-Y edge and returns behind
the view. One circuit takes 40 game seconds. Three schools of four fish
use 18, 20 and 22 seconds. All 27 actors and 8,187 transforms on four
actions matched on read-back. At keys and midpoints the largest gap
between a transformed attachment point and its child's pivot was under
0.37 game units. The nearest sampled rotated mesh box stayed over 84
units outside the tactical grid. This is a sample of rigid bounds, not a
test of every possible encounter between animals or scenery.

The first pass was visible from above and along the deck. A sequence of
680 native frames at a temporary time scale of 0.48 covered a circuit
and part of the next. Restoring the original time scale gave a second
view with the squad on screen. The logged relative pitch between the
body and tail stock changed from about −14° to +11°. One fish's relative
tail yaw changed from −24° to +9°. The separate parts moved relative to
each other. The whale's back and some fish were difficult to read against
the dark rocks.

## Tactical checks

A soldier walked near insertion. After a quicksave and reload the same
soldier was selected at the same new position. All 27 moving parts were
present exactly once in each of seven complete sets of transforms from
the persistent level, including two after reload. The animals were
still moving. The largest measured joint position discrepancy in these
live samples was below 0.12 units. No test established whether the
animation resumes at the saved phase.

Debug eliminations reached the assault closing conversation and the
mission summary with 14 dead aliens and no soldiers lost. The direct
launch retains the generic skirmish caption seen in EXP-260. Both
reloads logged an invalid net index on a transient world data container.
The earlier variant without moving scenery logged the same message
and index on reload. No motion-specific failure was seen.

The tile dumps and cover words for the two underlying quick builds
were byte-identical. The second retained the rim control's 65 build
warnings and three corner leans for review. These checks describe
the inputs to the movement experiment. The playback checks used the
modified packages.

## Material comparison

For a second articulated trial change only the five material instances'
`EmsValue` scalars in a separate copy. Use 10 instead of 1.15 on the three
whale parts and 6.5 instead of 1.55 on both fish parts. Compare the other
14,561 export payloads byte for byte. Record another 395 native frames
with normal fog at a temporary time scale of 0.42 and look along the deck
at normal speed with the HUD visible. The pale flipper and yellow fish
markings stood out more clearly. The whale's back still read mostly as a
silhouette. Extra emission alone did not bring out the top-side detail.
An oblique view showed the unbuilt space past the rock backdrop.

## Limits

These were three direct tactical tests in modified original rooms.
They establish ambient playback of separate rigid parts. They do not
verify skinned imports, arbitrary paths, a finished underwater perimeter,
unexplored fog behaviour, enemy turns, lighting bakes, frame-time cost,
campaign use or a different game version. A screenshot burst measures
capture cadence, not rendering performance. All three lab sessions ended
with matching pre-run and restored inventories.
