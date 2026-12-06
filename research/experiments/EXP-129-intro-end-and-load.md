# EXP-129: the landing intro's end and a loaded save on a built map (the Skyranger place plan, Part A)

Date: 6 December 2026. Status: **played** on the LWR v3 lab copy (beta 22), three hidden runs. Plan:
`private/plans/todo/skyranger-place-plan.md`, Part A's three looks. The offline reads that came before are in
[skyranger-place-reads.md](../skyranger-place-reads.md); the findings are F-344 to F-349.

## The question

A built map streams its own copy of the landing intro, `CIN_DropshipIntros_<variant>`. Does the copy's level leave at
the intro's end as the game's own does, and what comes back after a loaded save? The plan's default (S10: the
Skyranger hidden after the landing) rests on the answer.

## What was built

The user's atrium mall project (a cleared URB_OfficePaper_EWI, its own landing zone; a copy of its project file in
`<lab>\scratch\skyranger-main\projects`), built twice into that scratch store, full builds:
- **Build A**: the intro copy as every build before this plan made it (its "Unload!" and its load hide still name
  `CIN_DropshipIntros`): the build's intro stage was run again with `--no-level-names` and the manifest's hash set to
  the copy written.
- **Build B**: the intro copy with both actions naming the copy (`intro_copy.name_levels`, the plan's S6).

Each was installed in the lab's test slot (`lab_install.py install ... --game lab3`).

## The runs

Each run: `hidden_game.py --game lab3 --map <map> --squad tools/viewer/tests/squad_default_lwr.txt`, a wait for
`m_bTacticalIntroDone` in the log, then console readbacks (`getall SkeletalMeshActor Location`, `... Tag`,
`getall LevelStreaming PackageName`, `bIsVisible`, `LoadedLevel`) and a camera shot at the ship's place. Looks 2 and 3
then saved (F10), loaded the quicksave from the load list and read and shot again.

**Look 1, the game's own map** (URB_OfficePaper_EWI as it ships): the log streams `CIN_DropshipIntros`, and at the
intro's end `ActivateLevel CIN_DropshipIntros 0 0 1`. After it no `CinematicDropship` actor is left and the
streaming list has no entry for the intro. The shot at the place the flight lands shows the street, no ship.
**Passed.**

**Look 2, build A** (the copy's end naming the game's intro): the log streams `CIN_DropshipIntros_Atrium_mall`; the
intro ends (`m_bTacticalIntroDone`) with no `ActivateLevel` line. After it the copy's `SkeletalMeshActor_2`
(`CinematicDropship`) stands at (485.3, 5117.5, 0), its level loaded and visible, and the shot shows the Skyranger
parked on the street by the building's front. After the save and load: the load line names the copy among its
streams with `?LoadingSave`, but no `AddStreamingMap` of it follows (only the unit levels); no actor of the copy is
left and the shot shows the empty street. **The ship stays after the intro; it does not come back after the load**
(the plan expected it to come back; read 3 had already said it would not: F-345).

**Look 3, build B** (the copy's end naming the copy): at the intro's end `ActivateLevel CIN_DropshipIntros_Atrium_mall
0 0 1`; no `CinematicDropship` actor is left and the copy's entry is gone from the streaming list; the shot at
(485, 5117) shows a pavement and a bus shelter, no ship. After the save and load, the same. **Passed.**

## What went wrong on the way

- The first start of look 2 played Commercial Alley's streams: the test slot's display name (Commercial Alley Redux)
  has a line in the lab copy's Billy's Fix Pack V2 map pack, which replaces the slot's record (as EXP-121's second
  start). Its folder under `LWRMapPacks` was moved aside for looks 2 and 3 and put back after.
- The load list opened on another tab (an old Ironman save's); one `Q` turned to the quicksave's.

## Pictures

In `private/shots/exp129/`: `a1_intro_place` (look 1's place, no ship), `a2_after_intro_485_5117` (build A: the
ship parked), `a2_after_load_*` and `a3_*` (no ship), and the load list and its confirm box for each load.

## What it gives the plan

- The copy's end must name the copy (S6); with it the built map behaves as the game's own (F-344).
- Nothing comes back after a load on any map (F-345): a Skyranger kept on the map (S10) under Long War, which removes
  the grounded one, is the intro's ship, and goes at a load. The plan lists this as not in it.
- The level visibility write (the load hide) is harmless and reaches nothing in the game.
