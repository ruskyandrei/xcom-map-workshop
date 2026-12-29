# EXP-260 · Alien Base Assault variants in LWR

29 December 2026 · Workshop 1.0.1 · LWR 3.00.02 · F-1073, F-1074

## What has to stay with the map

Read the two stock map packages, the entrance, the two base-specific
patches, the shared randomized-object patch and their map records. The
floor and actor survey used the same base and intro package digests as
the lab. These counts describe authored actors before runtime placement.

| Feature | AlienBase01 | AlienBase02 |
| --- | ---: | ---: |
| Grid in tiles and vertical levels | 63 × 168 × 12 | 151 × 51 × 15 |
| Cave shells and chasm pieces | 10 and 7 | 9 and 6 |
| Door leaves, narrow and wide | 3 and 3 | 0 and 4 |
| Pod markers, explicitly marked for command | 13, one | 12, none |
| Trigger volumes | 44 | 28 |
| Hologram touch events | 34 | 23 |
| Squad sight points | 8 | 9 |
| Collectibles | 34 | 34 |

The first map climbs from stasis through paired doors to the labs, then
narrows before the high command hall. Its entry and beacon floors are
at Z −384 and 0. The second starts at Z 0, opens through three wide
doors, narrows to one door and descends into the beacon pit at Z −384.
It has two short and two tall air lifts. Both have a six-soldier landing
without a drop-zone frame. Leave space behind the starts for larger squads.

- The common entrance switches on the exact map name. Its default has
  no connection. Retain the appropriate case in the copy and check the
  camera over the original landing. See [EXP-87](EXP-87-landing-intros-in-a-pack.md)
  and [the intro writer](../../tools/bake/intro_copy.py).
- Door leaves respond to touch. The level scripts also contain location
  triggers for abductees and holograms and sight points for discoveries.
  The true Hyperwave collectible is hidden and invincible, colocated
  with a separate animated model. Preserve the sight point, sound and
  flare with it. Both levels also have 15 stasis, 10 food, four surgery,
  three core and one entertainment collectible.
- The base patches contain geometry and rebuild volumes at specific
  coordinates. Check invisible cover and collision at moved doors and
  the beacon. A replacement floor alone cannot relocate them.
- Each victory event leads to the closing conversation. No separate
  scripted win action or reinforcement wave was found in these sequences.
  [EXP-102](EXP-102-clear-talk-and-exalt-abduction.md) verified that
  clearing the triggers also silences this conversation.

## Which record and which pods

Both current records are in rotation for mission type 8. The
[identity preview](../../tools/viewer/map_identity.py) rejected Independent
on a retained Alien base mission. A regular variant built its own entrance,
kept its family, `patch_alienbase1` and `patch_hide_randomized_objects`.
Its direct play record was out of rotation. For that same manifest the
[Additional plan](../../tools/viewer/installs.py) produced an in-rotation
record with a distinct package name and display name. The pack writer
and reader round-tripped one new record without errors. Combining it
with the two stock records offline gave three distinct choices across
two families. This does not measure selection frequency.

In the 3.00.02 scripts, `XGGeoscape.DetermineMap` selects a map when the
mission is added. Use a newly created mission for a campaign check.
`XGStrategyAI.DetermineAlienBaseSquad` supplies two commander-type entries.
`XGDeployAI.DeployMissionCommander` can consume distinct flagged markers
and fall back to a far remaining position. The second group's type does
not imply a second Sectoid Commander.

## Two mission checks

Keep the first base's combat rooms, beacon, landing, triggers and original
patches. Remove the outside cave, chasm and plant tubes. Put marker 32 at
(−2064, 14448, 1) and mark 31 for command at (−1296, 14448, 1). Give the
ordinary Sectoid test profile two extra commander-type entries, one with a
Sectoid Commander and one with two Sectoids. This exercises the otherwise
missing commander path ([F-110](../findings-register.md#starting-a-battle-without-a-campaign-exp-29)).
The setup approximates part of a campaign squad. The tests used quick builds
and the isolated hidden runner.

1. The renamed entrance finished, the log reported an assault on type 8
   and the squad received control on turn one. Both marked points were used.
   The commander's pawn started at (−2033, 14447, 58). The two ordinary
   Sectoids in the other group started at (−1265, 14447, 58) and
   (−1361, 14447, 58), rounded. Four regular pods also spawned. A soldier
   walked near insertion. A quicksave loaded with the same mission, soldier
   position, command groups and pawns. The intro did not loop. One
   `killaliens` left the commander alive under Distortion and the objective
   remained open.
2. Added a non-colliding shell around the base. Swapped only its material
   instance in a separate copy of the built package for a subdued instance
   of the game's shield master. Verified the parent, parameter values and
   unchanged remaining exports before staging. Both command groups again
   deployed at their marked positions and the same walk succeeded. A batch
   of twelve debug eliminations cleared all 13 hostiles, including the
   commander. The mission completed with zero soldier losses. The sound
   list included the Alien Base closing line and the conversation completed.
   The direct-launch save and debrief use a generic abduction caption.
   Identify the actual battle by the startup record, assault class, loaded
   entrance and mission-specific conclusion.

## Collision check and scenery

In the first build two diagonal overhead trim pieces were listed on both
floors of building 5. The original scene has both memberships on actors
640 and 643. Omitting them in the second build cleared those two errors.
The build check still gave 65 warnings, including other shared floor
memberships, unreachable destinations and incomplete startup links.
Predicted walking paths from (31, 6, 0) to (27, 157, 6) and (35, 157, 6)
and back were available. Only the short insertion move was played.

The compiler reported zero usable pod markers out of 13 and the loss of
all four Meld locations with the shell present. Removing just that
placement from a comparison project cleared both warnings. The check
uses the entire piece box even if the asset has collision None and every
placement flag is off. The two flagged points were demonstrably usable
in the second battle. Ordinary pods can be repositioned by LWR. No
conclusion about all 13 authored positions or live Meld follows.

With normal fog of war, the first sample showed bright blue energy panels
and very dark scenery over a black void. A second sample with a rocky
backdrop and emissive scenery made the silhouettes readable. A side view
still showed gaps. Two fixed-camera frames 2.8 seconds apart had identical
pixels across the central reef and fish while the squad area changed.
There was no visible evidence of an animated surface on the shell.

## A separate rim test

Use the regular importer for a non-colliding inward-facing sphere.
Its [glass material](../../tools/mapmaking/skill/references/models.md)
has fixed opacity. Keep it separate from the animated effects. Place
two nanobot mist strips, three wide alien vapour effects and two regular
alien vapour effects along the low-Y edge. Darken the ridge behind them.
The build included every requested placement after reducing the large
ridge's lightmap density.

In a fresh type 8 battle with normal fog of war, the edge showed small
moving blue wisps without the bright stripe. Two settled 1280 × 720
frames 2.8 seconds apart from the same camera had changes in 2,167
pixels of the 315 × 102 area at (500, 270) over the central effects.
The 560 × 154 area at (350, 63) over the fish stayed identical.
The oblique view still showed the end of the rocky backdrop. This
demonstrates local moving effects. A continuous ripple across a dome,
swimming fish and a fully dressed perimeter remain unverified.

## Limits

These checks cover modified stock rooms. A new floor plan still needs
route, cover, camera, patch, trigger, lighting and spawn checks. The tests
did not measure a normal firefight, a campaign draw, a campaign return,
rewards, first-base progression or plain Enemy Within. Each lab run
restored its pre-run files and ended before the next one.
