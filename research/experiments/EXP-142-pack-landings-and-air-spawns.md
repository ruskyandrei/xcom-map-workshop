# EXP-142. Two map-pack reports on LWR v3.00.00: a council bomb with no landing, and an intro map's aliens in the air

13 December 2026 · LWR v3 lab copy (release v3.00.00) · six hidden sessions · F-383, F-384

## The question

Two players' reports on maps of a community map pack built with the editor 0.9.2, after LW Rebalance's release
v3.00.00 (which changed its landing mutator for Hold the Line only, and its drop-in mutator):

1. On a Slaughterhouse variant (`URB_Slaughte_Slaugh_6ae1`, a project on URB_SlaughterhouseA keeping its abduction
   and council bomb and adding a data recovery), the bomb mission started the squad on one tile inside the
   slaughterhouse, next to aliens, where no landing zone is.
2. On an intro map variant (`IntroLevelRedux`, a project on Act1_IntroLevel grown from 62 by 19 tiles to 62 by 35,
   with a council bomb added), aliens and Meld canisters started in the air.

Is it the editor's build or Long War, and where?

## Read offline first

- The Slaughterhouse variant's Build tagged the map's own landing (its frame, volume, player start, point and the
  six soldier points `XComSpawnPoint_20` to `_25`) `deleteme`, as it does for an added EXALT kind so that the donor's
  landing plays (F-328). The bomb's level, `URB_Slaughterhouse_Stream`, runs `SeqAct_RemoveActor` tag `deleteme` on
  `SeqEvent_LevelLoaded` too. So do 19 more mission levels of the install that are not EXALT's (every bomb, assault,
  rescue and extraction level that has a remove, the DLC levels, EWI_HQAssault_Stream, EWI_ChryssalidHive_Stream):
  each removes only `deleteme`, where every EXALT level removes `deleteme` and then `FogPod`.
- Long War's landing mutator (release v3.00.00, decompiled from a copy) runs for a council bomb while its bomb
  mutator is active, finds the landing's actors by archetype, and spawns new ones with the old ones' tag. Only
  Hold the Line's landing changed since beta 22.
- The intro variant's built map, read offline: no tile of it has the floor flag; 24,692 of its 26,040 tiles are
  stored occupied (`0x8000`) and seeded for the battle's rebuild. The stock map has 1,232 floor tiles.

## The runs

Staged into the lab copy's `LWRMapPacks`: the pack's Slaughterhouse files (the variant, its data recovery level and
the pack's intro copy) with an ini holding the bomb record alone, and the other pack's folder with the intro
variant. Each battle was started from a commands file made by `gamelaunch.play_text` with
`missions.play_setup(record, lwr=True)` (`?Meld=1` for the abduction; a bomb record gets no line), the default LWR
squad, and read by `getall`, the log and the game's own shots.

- **A: the Slaughterhouse variant's council bomb.** The log: `XComLZMutator: XComBombMutator is active, enabling LZ
  randomization`, `#1`, `Error! Can't find LZ objects!`; `XComSpawnMutator: Error! No player spawn points found!`,
  the bomb and pod mutators skipping to their defaults; `XGPlayer.LoadSquad` with `Accessed array 'arrSpawnPoints'
  out of bounds (0/0)` to `(5/0)`, each with `Accessed None 'kSpawn'`. All six soldiers stood at about (0, 0, 83),
  inside the slaughterhouse's ground floor, two Sectoids active a tile or two away; `getall XComSpawnPoint` listed
  only archetypes. The shot shows the unit flags piled on one tile in the dark room, the bomb's objectives and
  "Turns until bomb is fully charged: 4" on screen: the player's picture.
- **A1: the same variant's abduction record** (the first start, which took the abduction record: the pack's records
  replace the stock ones, and the stock abduction comes first). The landing mutator found all ten landing actors
  (`SoldierSpawns_DrpshipVol_Arc1 found: XComSpawnPoint_20` and the rest) and laid the squad out at line 0; the
  pod and Meld mutators found their spots on the first try.
- **B: the intro variant's abduction.** 712 `FindClosestValidLocation FAILED! Returning original location.` lines,
  then `Failed to find random location, using section center!` for all three Meld sections and all four pod
  sections. The 9 Sectoids stood at z 470, 598 and 1110 over floors of 64 to 86, at x -2322 and -4050 (the section
  centres, at the world's middle level, z 415), in the map's old part and its grown part alike; the canister at
  (-4370, 431, 415). The shots show Sectoid flags in a black void and the camera at the canister's height inside a
  roof.
- **C: the intro variant's council bomb.** 1,622 failures; the bomb and all eight power nodes at z 415 (the bomb at
  (-4370, -433)), the pods as in B. The shot shows the bomb hanging over a boiler. The squad stood on the map's own
  landing where the project moves it (its zone 1, at (334.9, 1007)), each soldier on a tile of his own: the landing
  mutator logged `Can't find LZ objects!` (the tutorial's landing has no frame, `SoldierSpawns_DrpshipVol_12Arc0`, so
  its count falls short) and left it there.
- **D: the stock Act1_IntroLevel**, with a test record of its own (the install comments its records out) and the
  same commands. No failure: the Meld mutator's four spots and the pods' at z 31, most on the first try.
- **E: a project that only grows Act1_IntroLevel to 62 by 35** (no edit, ground not laid), quick-built by the editor
  on main. No failure: every spot at z 31, all in the map's old part.

## What it shows

- Report 1 is the editor's: the variant's own landing is removed by the bomb's level as it loads, and the squad has
  no soldier point (F-383).
- Report 2 is the editor's: the Build's start tiles (F-157) wrote the tiles near the project's changes as occupied
  with no floor. Long War's pod, Meld and bomb mutators place everything before the battle's rebuild works those
  tiles out (the rebuild's queue of 24,693 tiles is logged after them), find no floor anywhere and fall back to the
  middle of each section, in the air (F-384). A quick Build of the same project on main writes the same tiles.
- Neither is a change of Long War v3.00.00: the landing mutator's bomb rule and the spawn mutator's search are as in
  beta 22.

The pictures stay in the run's out folder under `<lab>\hidden-runs`. The lab copy keeps the staged packs, the two
test records and the commands files.
