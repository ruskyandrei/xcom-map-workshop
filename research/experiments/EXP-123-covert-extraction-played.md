# EXP-123: a covert extraction played to the win (the EXALT missions plan, run R1)

Date: 5 December 2026. Status: **passed** on both Long Wars: URB_LiquorStore's covert extraction played to "Mission
Completed" on the LWR 2.x lab copy (2.06.03) and the LWR v3 beta 22 lab copy, with the hidden runs' intro hang (T-53)
not met. Hidden runs by the game-test skill, out folders `<lab>\hidden-runs\exalt-r1-lab` and `exalt-r1-lab3`.
Finding: F-338. Plan: `private/plans/todo/exalt-missions-plan.md`, section 10, run R1.

## The question

The editor listed covert extraction as untried (EXP-57 played up to its start). Before the plan's Parts B to F change
what such a mission stands on, R1 plays one of the game's own to its end, unedited, under the editor's Play in game:
the landing and Skyranger, the operative hacking two arrays, each array's reinforcements, the evac and the win; first
whether the hidden runs' intro hang (T-53) stands in the way.

## How it was played

Play in game from a test server (`--dry-play --install <the lab copy>`) of URB_LiquorStore's mission 1, the covert
extraction record (its copy put ahead of the map's own), with saving on and the editor's test squad (a MEC first, a
SHIV second); the staged play file to `hidden_game.py --game lab|lab3 --play-file ... --saving`. Cheats:
ToggleInvincibility and ToggleFOW; the operative and the soldiers put by TeleportToCursor (one `goto`); `killaliens 1`
to let the late waves come (2.x at turn 13, v3 at turns 5 and 10).

## What was seen (both copies, but where said)

1. **No hang.** The intro was done 18 to 20 seconds in and the mission started 2 seconds later (T-53 not met).
2. **The landing.** Long War's landing mutator logged itself disabled for the covert extraction; the squad landed at
   the map's own single landing on the parking lot's street side, the grounded Skyranger in the road by the bus
   shelter (turn 1 and turn 16), the evac the map's dropship volume `XComBuildingVolume_12`, the operative on a roof.
   The level has no landing of its own.
3. **The hack.** The operative's bar shows no hack, even beside an array: the hack is a click on the array, made by
   the console's mouse button with the camera aimed (the game-test skill's method). Each logged "Hack in progress" and
   used his turn; the result came at the next XCOM turn. 2.x: arrays 1 (Data Acquired), 3 (No Data Found), 2 (Data
   Acquired); v3: 1 (Data Acquired), 3 (No Data Found), 4 (Data Acquired). Three of the four arrays were switched on
   (2.x: 1, 2, 3; v3: 1, 3, 4). Two acquired opened "Escort the operative to the EVAC zone".
4. **The reinforcements.** The waves come by the script's turns and a roll on the aliens left, not at the hack: on 2.x
   set 3 at the end of turn 9 (two EXALT heavies five or six tiles west of array 3), set 2 held back at turn 12 with
   14 aliens active, and with the aliens killed all four sets at the end of turn 15, each at its own points 5 to 7
   tiles from its array; on v3 set 4 at turn 6, sets 3 and 4 at turn 9, all four at turn 15. The switched-off
   array's set came too.
5. **The end.** The operative into the evac zone left the battlefield; the soldiers in, End Turn asked "Mission
   complete. Do you wish to extract?", and Extract Units ended the battle: Mission Completed, 16 turns, rated
   Excellent, on both copies.

Not judged: a stray Sectoid at (0, 0, 0) and a Chryssalid that wandered were in the unit list on both copies; they
did not touch the mission. The 2.x shot of the Skyranger at turn 16 shows only part of its hull; the v3 one is clear.

## What it changes

Covert extraction is "works" in the editor's mission table (missions.py `KINDS`, run EXP-123). F-338 holds what the
game does; the game-test skill holds the click for a hack and the late waves.
