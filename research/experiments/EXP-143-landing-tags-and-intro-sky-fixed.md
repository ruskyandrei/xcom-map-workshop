# EXP-143. The fixes for KB-72 and KB-73 played: a bomb's landing kept, an intro map's pods on floors

13 December 2026 · LWR v3 lab copy (release v3.00.00) · three hidden sessions · F-383, F-384

## The question

[EXP-142](EXP-142-pack-landings-and-air-spawns.md) traced two map-pack reports to the Build. Do the fixes play?

1. KB-72 (F-383): the Build now tags the map's own landings with a tag of the editor's own for each landing
   (`<group>_MapWorkshopLanding`), and the variant's copy of an added EXALT kind's level removes those tags as it
   loads, so the other mission levels, which remove `deleteme`, keep the map's landing.
2. KB-73 (F-384): the Build's tile model leaves the sky's backdrop out of the occupancy step, so the tiles round a
   change on Act1_IntroLevel keep their floors.

## Built

Quick Builds on the branch, of the two projects of the reports: the Slaughterhouse variant (`URB_Slaughte_Slaugh_6ae1`:
URB_SlaughterhouseA, its abduction and council bomb kept, a data recovery added) and the intro variant
(`IntroLevelRedux`: Act1_IntroLevel grown to 62 by 35 tiles, its abduction kept and a council bomb added).

- The Slaughterhouse map's landing (10 actors) is tagged `Group0_MapWorkshopLanding`. The variant's copy of
  `URB_PoliceStation_CNH` runs, as it loads, its own "Delete fogged bodies" (`deleteme`), then a new Remove Actor of
  `Group0_MapWorkshopLanding`, then its own `FogPod` removal (read back with `tools/upk/kismet_links.py`).
- The intro map stores 1,841 floor tiles of its 26,040 (the build of EXP-142 stored none). The tiles still stored
  occupied with no floor are under the project's own cover blocks (the editor's `XComMapEdCover` boxes, 2,784 units
  long and 768 tall, that fence the grown map) and its props.

## The runs

Staged into the lab copy's `LWRMapPacks` over the pack's files of EXP-142: the variant and its data recovery level
in the one pack (its intro copy kept), the intro variant in the other; one record of the map in the ini at a time,
as in EXP-142, and the same commands files.

- **A: the Slaughterhouse variant's council bomb. Passed.** The log names the bomb record (type 11). Long War's
  landing mutator, run as the bomb mutator is active, chose its line at (143, -2161), found the landing's actors and
  laid them out there; no `Can't find LZ objects`, no `No player spawn points found`, no `Accessed None 'kSpawn'`.
  The six soldiers stood on six tiles 2 to 5 tiles from the line, at z 67. The map's six soldier points keep the tag
  `Group0_MapWorkshopLanding` in this mission. The game's shot showed the squad apart on a night street crossing
  beside a box truck, the bomb's timer at 4 and two power nodes nearby.
- **A2: its data recovery. Passed.** The log names the data recovery record (type 6); the landing mutator is off for
  the kind. The squad stood on the data recovery level's own six points (by the zone at (143, -2161)), the operative
  at its start. `getall XComSpawnPoint` lists none of the map's own level and no tag `Group0_MapWorkshopLanding`:
  the copy removed the map's landing as it loaded. The shot showed the six soldiers apart with the encoder and
  transmitter counters. (One of the four pod spots of this mission fell back to its section's centre after its
  tries; a pod placement, not a landing's, and the same map's dome takes no part in it.)
- **B: the intro variant's abduction, with Meld. Passed.** No `FindClosestValidLocation FAILED` line (712 in
  EXP-142) and no section-centre fallback: the Meld mutator found its 3 spots and the pod mutator its 4, every one at
  z 31. The ten Sectoids stood at z 55 to 76 (461 to 1,110 in EXP-142), the Meld canister at z 18 on its point. The
  shot of the canister showed it on a warehouse floor between tanks and crates; the shots aimed at the pods showed
  the street and building walls round them, not the aliens (a camera put by `ViewLocation` has no cutaway), so their
  heights are the readbacks'. The map's abduction still logs Long War's `Can't find LZ objects` once and lands the
  squad on the map's own landing, as in EXP-142 (the map's landing has no frame actor for the mutator to find).

## What it shows

- The map's landing now goes only where an added EXALT kind's level removes it: the council bomb lands at Long
  War's line, the data recovery at its own landing (F-383 fixed).
- The intro map's tiles round the project's changes keep their floors, and Long War places pods and Meld on them
  (F-384 fixed).

The runs' logs and shots stay in the lab's out folder (`<lab>\hidden-runs\landing-tags-1213`). The lab copy keeps
the staged files: the Slaughterhouse pack's ini with the data recovery record alone, the intro pack's ini as the
pack ships it.
