# EXP-106: the Farm with its second landing taken out

Date: 28 November 2026. Status: **played: passed** ([F-264](../findings-register.md) verified). Played unattended in
the LWR v3 lab copy (LW Rebalance 3.00.00 beta 19) by the game-test skill, named with `--game lab3`.

## The question

A clear that keeps one landing zone left the map's other landings in the map (KB-38). The fix takes a landing that
no zone holds out of the map whole: its prefab instance and ten actors, its grounded Skyranger's prefab instance,
hull, emitter, sound and dust. It also empties the map's Kismet references to them. Does a map built that way still
load and play? Does the squad land at the zone kept? And do the landing taken out and its Skyranger's lights leave
nothing behind?

## The maps

LAbductor_FarmOutskirts has two landings of its own:
- `Group0`: soldier points from (1872, -528) to (2160, -144), its Skyranger hull at (3807, -607);
- `Group1`: soldier points from (1584, 1296) to (1968, 1584), frame at (1772, 1776), Skyranger hull and idle emitter
  at (2088, 3118), dust at (1791, 2063).

Three test projects on the map as it is, full Builds, each staged by Play in game (a test server with `--dry-play`)
and played as the map's Landed UFO mission:
- **A**: one zone at Group0's place, with a Long War line. Group1 is taken out.
- **B**: the same zone with no Long War line, so the game picks among the map's own landings. Group1 is taken out.
- **C**, the control: zones at both landings' places with no lines. Nothing is taken out.

## Runs

1. **A.** Turn 1, no crash. The six soldiers stood within 4 units of Group0's points. With the fog lifted, Group1's
   frame and Skyranger places showed grass, a bush and fallen branches. That is Long War's usual (it hides every
   grounded Skyranger, F-98), so it says nothing of the fix.
2. **C**, opened with `?SpawnGroup=Group1`. Turn 1, no crash. The soldiers stood exactly on Group1's six points, so
   the option picks the group (the log: `FindSpawnGroup: Looking for spawn points with tag: Group1`). A Skyranger
   with red and cyan lights stood at Group1's place.
3. **B**, opened with `?SpawnGroup=Group1`. Turn 1, no crash. The soldiers stood exactly on Group0's points: with
   Group1 gone, the game fell back to the group left. A Skyranger with its red lights still stood at Group1's place.
   It is not the map's: it is the dropship intro level's landed ship (`CIN_DropshipIntros_<variant>`,
   `SkeletalMeshActor_2`, at (2086, 3116)). The map's own level held only Group0's prefab instances, spawn points and
   player start. The option's number is also the intro's group (F-96), so the intro flew to group 1's place though
   the map has no group 1 now.
4. **B again**, opened as staged, with no option. Turn 1, no crash. The soldiers stood exactly on Group0's points.
   Group1's Skyranger place and dust place showed grass, a bush, branches and a rock ledge, with no ship, lights or
   smoke. The intro's ship stood at Group0's Skyranger place (3808, -607), its lights seen through a fir.

## What it settles

F-264's fix works in the game:
- the map loads and plays with a landing's prefab instances and actors taken out, the Kismet's references emptied;
- under Long War the squad lands at the zone's line;
- picking among the map's own landings, the game lands at the landing left, and nothing of the landing taken out
  shows, its Skyranger's lights and smoke among it.

Also learnt (F-96): `?SpawnGroup=Group<N>` picks that group when there is one, and falls back to another when there
is none. The intro still flies to group N's place either way, which only a forced option can cause.
