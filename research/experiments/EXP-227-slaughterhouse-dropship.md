# EXP-227 · A Skyranger in the Slaughterhouse shop

21 December 2026 · LWR 3.00.00 and 3.00.01 · [F-1022](../findings-register.md#rendering)

A turn-one report shows the nose of a Skyranger through the wall between a cold
store and a butcher's counter. The ship reportedly disappeared later, after
some scenery broke. The room matches Slaughterhouse, down to the counter,
bottles over the refrigerators, baskets by the door and pickup outside.
The image identifies LWR 3.00.00. It does not establish the map file or pack.

## What was tested

Tested the v16 replacement for `URB_SlaughterhouseA` built with Workshop 0.11.1.
Checked all 116 packages and configuration files against the archive by CRC.
Played `URB_Slaughte_Slaugh_6ae1?Meld=1` directly with the
[hidden game tool](../../tools/lab/hidden_game.py) and only that pack installed
in the LWR v3 lab copy. The log must show the type 2 abduction, the pack's
shared dropship intro, `patch_slaughterhouse` and `patch_hide_randomized_objects`.
The [earlier missing spawns](EXP-142-pack-landings-and-air-spawns.md) were
on the bomb mission.

The shared intro stores the cinematic ship at the origin before the flight.
The map's fallback and alternate flights both use flight 07. Their anchors
are near (1654, −2967) and (314, −2869), well outside the room. Both the
visibility action and the unload action name the pack's own intro.

## Turn one

| Run | LWR | Squad | Evacuation centre (X, Y) | Intro unloaded (log seconds) |
| --- | --- | --- | --- | --- |
| A | 3.00.01 | Six soldiers | −1197, −2110 | 14.76 |
| B | 3.00.01 | Six soldiers | 143, −2208 | 14.59 |
| C | 3.00.00 | Six soldiers | −1197, −2110 | 14.45 |
| D | 3.00.00 | Six soldiers | 143, −2208 | 15.00 |
| E | 3.00.00 | SHIV first, five soldiers | −1197, −2110 | 14.99 |

A, C and E used the pack unchanged. For B and D the lab copy omitted only
the second landing line to exercise the other start. The evacuation volume
confirmed the actual start in each run.

The shop wall was clear in all five runs. Each log shows the shared intro
unloading (`ActivateLevel` with `0 0 1`) at `m_bTacticalIntroDone`.
On turn one the intro was absent from `LevelStreaming PackageName` and
`SkeletalMeshActor Tag` showed no cinematic ship. The map's separate
grounded Skyranger (`XComLevelActor_676`) was at (1653, −2967, 0).

In C, views with and without fog showed the same clear wall. A blast at
(−49, −433, 80) with radius 270 and world damage 1000 breached the wall
and broke the display counter. The ship's position and the list of streamed
levels stayed the same. The ship had never appeared in the room, so this
cannot establish what made it disappear in the reported battle.

In E the lead SHIV moved 18 tiles and stopped beside the baskets at
(239, −433), one tile short of the requested (239, −337). The wall and
counter were clear with fog on, and a second actor and stream check
still found no cinematic ship.

## Conclusion

The failed unload in [EXP-129](EXP-129-intro-end-and-load.md) left the
intro level and its ship present. That signature did not recur here.
These were direct starts with one pack. A campaign transition, a different
pack combination or a different build remains untested. The mission's
original launch log and the installed pack versions would narrow the next
check. A tactical reload alone can remove the relevant intro (F-345).
