# EXP-105: props built already broken, and a car's parts apart, in the game

Date: 28 November 2026. Status: **played: passed** ([F-260](../findings-register.md), F-261, F-262, F-256 and F-257
verified; three observations of the game's own recorded as F-258, F-259 and F-263, accepted). Played unattended in
the LWR 2.x lab copy by the game-test skill, named with `--game lab`. The broken props and car parts plan's game runs:
D5 (its section 2.5, S21) and P4 (its section 3.4, S22), one run for each map.

## The questions

S21, props built damaged or destroyed by the Build (the state's mesh, materials and collision written on the piece,
its events emptied):

1. Each map loads, and the log has no `Accessed None` from an edited piece.
2. A skylight section built damaged looks broken, and a unit dropped onto it falls through.
3. A window built damaged is run through without a second shatter, and a grenade then removes it.
4. A van built destroyed: the wreck stands, a soldier walks into the back, and its roof cuts away over them.
5. A prop built destroyed beside the same prop destroyed in play: the same cover, and the same tiles in a save.
6. A sedan built destroyed does not blast or burn when hit.
7. Quicksave and load: every piece as built.
8. The broken pieces' lighting, beside item 5's pair.

S22, a car's parts apart (a part deleted or moved on its own, the rest of the car built as one assembly):

1. A flat-bed with one side cover deleted: a soldier beside the gap has the cover the truck gives there now.
2. A sedan moved without its deleted driver's door: a grenade sets it alight, it blows at the turn's change as a
   whole car does, and the log has no `Accessed None`, `CachedFrag` or `REBUILD PATHING` lines.
3. A moving van with two walls and its rear door deleted: a soldier walks in, the roof cuts away, and the walls left
   break.
4. A side cover moved off its truck stands alone, gives cover, and is gone when destroyed.
5. Quicksave and load: as before the save.

## The maps

Built baked by the branch `broken-props-car-parts` against the lab copy, staged with
`lab_install.py install <build> --game lab`. Marked editor shots of each edit were made first (eight, kept with the
experiment's pictures in private/shots/EXP-105).

- **URB_Bar_BrokenProps** (URB_Bar as it is): the front window `XComDestructibleActor_103` built damaged; the
  delivery van built destroyed (the state on the whole van: its cab `_527`, its back walls `_104` and `_524`); the box
  stack `_12` built destroyed beside its whole twin `_238`; the sedan `_136` built destroyed; the yellow sedan `_55`
  moved two bays with its passenger door `_56` and glass `XComFracLevelActor_42`, its driver's door `_71` deleted; the
  moving van's two walls and rear door (`_180`, `_190`, `_195`) deleted. The compiler built the moved sedan as one
  assembly over the members present, with no warning.
- **EWI_ExaltHQ_BrokenProps** (EWI_ExaltHQAssault as it is): of the two straight sections of the roof's skylight,
  `_100` built damaged, `_108` beside it whole.
- **CarPartsFarm** (CSmallScout_Farm as it is): the flat-bed truck's left side cover `_91` deleted, its right one
  `_92` moved four tiles east and down to the ground.

## Runs

**Run A, URB_Bar_BrokenProps** (`--saving`; in two sessions, the first ended by the run's own time limit partway
through S22's item 3):

- S21 1: the map and its patch levels loaded; no `CachedFrag`, no `REBUILD PATHING`, and the `Accessed None` lines
  name only the Long War mutator, the AI and the units' idle animations. Passed.
- S21 3: from the start the window is an empty frame among the front's lit, mullioned windows. A soldier went through
  it diagonally (one tile); the log shows only the game's window-crossing hit, and the frame looked the same after.
  An HE grenade then blew out the wall round it, and the window was gone (health 0). Passed.
- S21 4: the delivery van is a wreck from the start. A soldier walked from behind it onto the cargo floor; with the
  cursor on the cargo tile beside him, the view straight down shows him and the ribbed floor with nothing over him:
  the roof cut away. Passed.
- S21 5: the stack built destroyed is a low pile of burnt boards beside its whole twin; after an HE grenade on the
  twin, both are alike. Soldiers on the tile south of each read no cover (`m_bInCover` false, value 0, no cover flags),
  in both sessions. The quicksave's tiles (`tools/lab/save_tiles.py`): the two stacks' tiles read the same flags (floor
  and occupied), and the two tiles south of them the same. Passed.
- S21 6: the sedan built destroyed, a rusted shell with no glass, took an HE grenade (health 500 to 111), did not burn,
  and gave no blast at the turn's change. Passed.
- S22 2: the moved sedan stands in its new bay without its driver's door, its passenger door open on the far side. An
  HE grenade set it and the red car beside it burning; at the turn's change the log shows two 1000-damage car blasts,
  the glass cleared, and both were black wrecks; no error lines. Played twice, once each session, the same. Passed.
- S22 3: the van stands with its roof, its back open with no rear door. A soldier walked in two tiles deep onto the
  cargo floor. An HE grenade broke the cargo box's wall `_188` and the one beside it (health 0); the side walls and
  roof came down, the frame posts, front wall and cab stayed. With the soldier inside and the cursor on a cargo tile
  beside him, the roof stays drawn and he shows as an outline under it. A soldier put in an unedited moving van on the
  same map shows exactly the same, while the delivery van cuts its roof away (F-258). The van's building volume is
  in the battle. Walk-in and walls passed; the roof does what an unedited moving van's does.
- S21 8: the built-destroyed box pile and the one destroyed in play, side by side by the railing, are the same brown,
  shaded alike by the railing's shadow; they cannot be told apart. The van wreck's body is lit like the police car and
  the street beside it; nothing black, glowing or shadowed wrongly. Passed.
- S21 7 and S22 5: health and collision of every edited piece read the same before the quicksave and after its load,
  and the shots after the load show each as built and as left (the window an empty frame, the van wrecks, the piles,
  the burnt cars). Passed. After the load an unedited red car burnt in play burns again: the load replays each blown
  car's blast (F-259), the moved sedan's as the unedited car's.
- Read back: a prop built destroyed keeps its full health (the box pile 20 of 20, the van's cab 500 of 500), where one
  destroyed in play reads 0 (F-263); nothing else was seen to come of it.

**Run B, EWI_ExaltHQ_BrokenProps:**

- S21 1: loaded, with no line naming either skylight section. Passed.
- S21 2, the look: the battle's meshes read back the broken skylight mesh on `_100` and the whole one on `_108`; with
  the cursor's storey raised, one section has its sloping panes gone on both sides (the room's chair, curtains and
  checked floor seen straight through, no sheen), its flat top kept, and the other has its glass. Passed.
- S21 2, the drop: on the roof's storeys the cursor cannot be put on any skylight tile, of either section; it slides
  to the roof tile north of it. Read offline: in the original map's tiles every skylight section's tiles at roof height
  are occupied with no floor, whole or broken, and the damaged state keeps its collision, as the game's own damaged
  swap does (its destroyed look is gone, which the editor offers as Delete). So no unit can stand on a skylight, whole
  or built damaged, and none can be dropped onto one; the hall's floor under it reads as floor. Answered: built
  damaged changes the skylight's look only.

**Run C, CarPartsFarm** (`--saving`):

- Loaded, with no line naming a truck part. The truck stands with its sandbags on the bed and no side cover on either
  side; the moved cover stands alone on the ground between the tractors.
- S22 4: a soldier crouched by the moved cover is in low cover toward it; after an HE grenade it is gone (health 0)
  and his cover with it. Passed.
- S22 1: the one tile beside the gap a soldier can stand on, at (-913, -241), has high cover toward the truck, from a
  sandbag pile on the bed in that row (beside the rest of the gap the ground holds two pallets, on tiles no soldier
  can stand on, as in the original map). Read offline from the quicksave, against the original map's baked tiles: the
  tiles the cover stood in at the bed's height are open (not occupied, no blocking), the bed's tiles beside it lost
  their sight and path blocking toward the gap, and the rest of the truck's tiles are as the original map has them;
  the moved cover's old ground tile became floor. The cover a soldier has there is the truck's as it now stands.
  Passed.
- S22 5: health and shots the same before the quicksave and after its load. Passed.

## What it settles

- A prop built damaged or destroyed loads, looks broken from the start, stays inert where the state empties its
  events (no second shatter, no blast or fire from a wreck), and is lit as the game lights it broken (F-260, F-261).
- A prop built destroyed gives the battle the same tiles and cover as one destroyed in play, and a save keeps it as
  built (F-262).
- A car built without a part burns and blows as a car; a deleted part leaves the battle's tiles; a part moved off
  stands as a prop of its own; a moving van without walls keeps its building (F-256, F-257).
- A skylight built damaged keeps its collision, as in play; nothing stands on a skylight either way.
