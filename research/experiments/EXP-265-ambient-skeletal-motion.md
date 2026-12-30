# EXP-265 · A skinned background actor in a tactical mission

30 December 2026 · LWR 3.00.02 · F-1079

## Question

Can an ambient actor play a full skeletal gait, follow the ground and
choose a direction anew without joining a battle? [EXP-261](EXP-261-ambient-marine-motion.md)
tested rigid pieces on independent tracks. This test used a supplied
skeletal model in a retained Alien Base variant. The ordinary model
importer still takes static meshes. The package edits here are a private
experiment outside the installed editor.

## Method

1. Freeze a lit map with moving background scenery. Make a separate
   out-of-rotation copy, keeping the record, intro and both patches.
   Save a digest of each source export and the original level actor
   list and main sequence membership.
2. Add one `SkeletalMeshActor` with its own light environment, component
   and looping `AnimNodeSequence`. Use one local clip on its original
   skeleton. Disable notifications and omit the nine sound notifications
   from that copy. The unit and the original clip stay unchanged.
   Disable projectile targeting, paths, collision and shadows.
3. Lock forward root travel in the clip to its first sample. A world-space
   movement track takes over the same distance, scaled by the size and
   playback rate. The 23-frame clip lasts 23/30 game seconds at unit
   rate and advances 438 units. A separate fit to 28 planted contacts
   gave 437.70 units. The background instance uses scale 0.89.
4. Trace two curves on the seabed in both directions. Sample distance
   along the surface and its slope under the feet. Hide the start and end
   under opaque rock. A second actor carries the particle origin. Bind
   the two to the same action by name and object reference. Give each
   of the four actions its own movement data, rewind on play and turn
   looping off. A single level-visible event starts a four-way random
   switch. Each Completed output waits for the same positive delay and
   returns to the switch. Keep the branches eligible for repeated draws.
5. Reopen each package. Check every original export, allowing only the
   exact additions to the actor list and sequence membership. Confirm
   the two bindings, actions, times, movement keys, material and animation
   references. Check the added actors against the actual list of tactical
   units in the game. Look at current log fields, scoped to the persistent
   map by its full name. The entrance stream has actors with the same
   short names.

## Paired movement check

Two short-cycle builds used an animation rate of 0.62 and corresponding
track speed of 315.246 units per game second. The second differed from
the first only in the two physics tags and the new name indices those
tags required. Both ran in the marked lab with a normal tactical HUD
and a six-soldier squad.

| Check | Default physics | Explicit interpolating physics |
|---|---:|---:|
| Timed samples in the initial observation | 30 | 31 |
| Samples with the track in the clear part of a path | 16 | 15 |
| Actor found within two units of that point | 0 | 15 |
| Traversal directions measured | 0 | 2 |

`PHYS_None` allowed the action position, random switch and animation
node clock to advance. Both the actor and the particle origin remained
at their underground rest point. World movement needs a separate check.

With `PHYS_Interpolating` on **both actors**, the largest position error
on the clear samples was below 0.002 units. Heading error was below
0.021 degrees. The ten intervals with both ends in view were consistent
with the stated rate after allowing for whole gait cycles. This calculation
uses the rate to resolve cycle ambiguity. The rate is read separately.
Native frames showed planted feet while the head moved and different
limb positions with the body travelling head first.

A tactical save made while the actor was moving loaded with both
patches, six soldiers and no additional hostile. Scenery moved again,
with the clocks consistent with a fresh start. A soldier walked to cover
and the next XCOM turn began. The HUD showed the selected soldier and
the available commands.

## Slower gait and particles

A separate rate-0.5 build scaled world travel to 254.23 units per game
second. At a tactical time dilation of 1.333333 this gives a 1.15-second
stride and 12.4 or 16.0 seconds in the open, depending on the path. Two
observations on one bend were 4.04 game seconds apart. Their straight-line
distance gave 250.64 units per second. Including the intervening bend
gave 254.23. At the same camera angle, the creature took about 3.2
seconds to cross the visible portion of the frame, up from about 2.6.

A moving emitter did not establish a visible trail. A local copy of the
chamber's first emitter registered as active, unsuppressed and recently
rendered. No separate rising particles were legible in a 326-frame
recording. Larger sprites, fixed bounds and disabling idle suspension
failed to resolve it. One transient component property produced a load
warning and was removed. A material originally used with mesh particles
produced repeated warnings that its sprite usage flag was missing.
A candidate material must be checked against the emitter type. A true
sprite material cleared the warnings but still left no visible trail
across 360 frames. The dark ocean floor and orange shell highlights
could be separated in the native captures. No cause for the missing
particles was established.

## Tiny moving meshes

A subsequent version removed the emitter and used three transparent
models with small, opaque glints. Each is an `InterpActor` with a
movement track and a linear `InterpTrackFloatProp` on `DrawScale`.
All four bindings belong to the same action. The origin follows the
skeleton's path only until a bubble leaves the shoulder. The bubble
keeps a small amount of forward motion, drifts sideways, rises and
shrinks. At a scale of 0.009 it resets below the terrain. The three
actors can then produce the next group.

In the short-cycle test, the three scales read 0.965, 0.520 and 0.241
at action time 18.253. The centres were at heights −1996, −2024 and
−2090 while the skeletal actor was at −2168. At 34.153 all three were
back at −2950 and 0.009. Across twelve paired reads, world position
and scale agreed with the keyed curves within 0.001 units and 0.000002
respectively. The gait followed its curved track at 254.23 units per
game second over both measured intervals.

A fixed close camera captured 360 frames at 1280 × 720 with normal fog.
In frame 198 two faint, broken circles followed the actor. From frames
198 to 216 the higher one's top edge moved from approximately (716,339)
to (732,268) and the lower one's from (812,378) to (833,302). A third
small glint persisted as the body left the frame. The measured coordinates
are the upper-left corners of the bright regions against the still
background. All faded. At the normal overhead distance individual
bubbles were difficult to distinguish.

A save during the pass reloaded. Six soldiers were still controllable.
A lab-only enemy of the same species then appeared on the deck. Its
health bar, hostile marker and 75% standard attack card belonged to
a tactical unit. The operator cancelled the preview. Meanwhile the
background actor changed position, heading and animation phase.

## The separate asset package matters

The first three-model test joined the output of two different bakes.
Both bakes had a forced export package named `XComMapEdGeo`, with
unrelated per-package object indices. Importing the smaller group under
the existing top-level package preserved eight indices already in use.
The bubbles looked correct, but the log contained 24 duplicate
`NetIndex` errors across load, unload and reload.

The corrected test gave the additional art its own top-level package
name during the private import. It kept that source's index count.
The check reopened the output and verified the top-level package and
all its nested objects. Each positive index was unique within that
package and below its declared count.
This test concerns the private join of two completed bakes. Ordinary
editor imports were outside the experiment.

With a 160-game-second cycle on the corrected build, both measured
open positions followed the path within 0.001 units. Their intervening
distance gave 254.23 units per game second in the opposite direction.
All four courses have identical position, angle and size values in
the paired short- and long-wait builds. The start times and final
pauses differ. A second 360-frame close view showed the rising glints.
The first load, unload and reload produced no index errors for the
additional art. The engine still logged unrelated duplicate entries
and attempts to make physics shapes for non-colliding scenery.

A save during a crossing loaded with a different movement branch.
The same six soldiers remained. All 50 moving scenery meshes on
interpolation actors changed position after loading. In a separate
coexistence check, a real enemy placed by a diagnostic command
took a one-tile move and attacked a soldier. The next squad turn
accepted input. The scenery continued to follow its own action and
gait clock. No outcome of that fight was used to judge balance.

## Limits

These measurements apply to the supplied clip and the three actor
classes, on one game version. They do not establish a general skeletal
import workflow, statistical properties of the random switch, or an
ability to control a playable unit with background animation. The lab
captures use a temporary low time dilation during frame acquisition.
Tactical observations use the ordinary LWR time setting.
