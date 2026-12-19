# EXP-202 · The small blast's ring, a model and its wreck from one file, and placements built broken

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving, one quicksave
loaded once ·
[F-770 to F-778](../findings-register.md#stage-b3-played-exp-202); KB-140

The game run of the asset library's stage B3 trial. Stage B3 added three things no game run had seen: the editor
draws a model's small blast as a ring from the Build's own middle and radius (F-729); a model and its wreck imported
from one file as a pair (F-768); and placements built already broken, one as its wreck alone and one whose model
leaves nothing (F-767). This run plays all three on one map.

## What was played

- **The map** `URB_CS_B3Trial` (baked, built by the Build from a scratch library and project): URB_CommercialStreet
  cleared, by day, one flat asphalt patch at z 0. Three specimen files made by script, no library's model: `small3`
  (a glowing cyan box 288 by 96, 64 high, 1 HP, the small blast, leaves nothing), `gone` (86.4 across, leaves nothing)
  and `crate` (an orange box 172.8 across, 64 high) with a top-level `Crate_wreck` beside it in the same file: a dark
  slab over the whole footprint, 16 high, with a stump 51.8 across and 51.2 high at its +x +y corner.
- **The cases**: s1, `small3` at (-1417, 79), its blast (radius 192, 3 damage) at its middle (-1273, 127), two soldier
  tiles and two copies of the map's trash can (90 HP) just inside and just outside the ring; p1, the pair, the crate
  whole at (-470.9, 681.1) (1 HP, its wreck swapped in on its destroyed event); b1, the crate built broken at
  (105.1, 681.1) (a plain `XComLevelActor` with the wreck's own mesh and its own lightmap); b2, `gone` built broken at
  (580.3, 676.3) (nothing built).
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3`; it streamed its own landing
  intro and no other levels. lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before
  and put back after: 50 files, the same checksums, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_CS_B3Trial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step
  "wait 50" --step "key 0x91" --serve 1800`, about 3,110 s, ended by `send <out> quit`.
- **Aliens**: the pods were not at the east edge the notes moved them to: three Sectoids stood west of s1, three north
  of b1, two north-west of p1 and two in the north-east. Revealed by teleports, the pod by b1 scampered and one
  Sectoid took cover on b1's forecast cover tile against its stump; the pod by s1 scampered onto s1 (one against its
  -x end, one against its -y side). Those six were killed by `ExplodeIt 60..120 50 0` on their tiles (world damage 0:
  the cans and both models unchanged); two dormant and two revealed far off kept the mission alive. No turn was ended.
- **Blasts**: the notes' console blast `ExplodeIt 96 0 35` from a tile beside each model (it hurts no unit and reaches
  none of the cases' soldiers or cans). Health by `getall XComDestructibleActor Health` and the soldiers' pawns;
  meshes by `getall StaticMeshComponent StaticMesh name=StaticMeshComponent_1157`; cover by `XGUnit m_bInCover`,
  `m_iCurrentCoverValue` and `CurrentCoverPointFlags`; floors by soldiers walked on and by `aim`'s cursor height;
  tiles by `save_tiles.py` on the quicksave.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| It loads clean | passed | The map's own intro streamed, no other level; no line about a model's mesh or material; the cooking notes only for the brick piles, the ground patch and a cutout box. s1 and p1 listed with 1 HP, the cans with 90; **no row for b1's `XComLevelActor_1130`**; b1's mesh `Model_crate_wreck_<digest>`, not the `_W1` a break swaps in. |
| b1 and b2 built broken | passed | b1 the slab with its stump from the start, no crate; the notes' blast beside it (`ExplodeIt 96 0 35` at (335, 719)) changed nothing and logged nothing. A soldier walked onto (143, 719) stood at z 83, on the slab. (335, 815): in cover, value 30, low toward -x; (239, 911): in cover, value 30, low toward -y: the forecast's two half shields. Lit with the map: its top brown at about the asphalt's brightness, its sides darker, the stump's shadow on the slab. b2's place empty in the pictures, a soldier walked onto (623, 719) at ground height (F-771, F-772, F-773, F-774). |
| s1, the small blast | passed; burst and sound not seen | Soldier A, 27.9 inside the ring: `Damage Taken (Delta): 3`, his pawn 6 to 3. Soldier B, 28.1 outside: nothing. Can in (40 inside) 90 to 0, can out (40 outside) 90. s1 1 to 0, its `DamageRadius` 192. The console's picture in the blast's line had not followed the camera, and 3 s on only the scorch was left; no listen was taken (F-770). |
| p1, the pair | passed for place, shape, cover; floors open | Broken from (-529, 719): its mesh `Model_crate_wreck_<digest>_W1`, drawn within a second where the crate stood, the stump at the same corner as b1's (read from the picture's axes, and from cover: (-241, 815) low toward -x, (-337, 911) low toward -y, b1's flags exactly). A soldier walked onto (-433, 719) stood at z 83. Beside b1 it is near black and flat. But the cursor reads the ground over all its tiles, and a move onto (-433, 815) ended on (-433, 911) (F-775, F-776, KB-140). |
| Quicksave, the save's tiles, one load | passed | p1's four tiles, occupied in the bake, saved as floors, the stump's floor and occupied, the crate's ring of cover cleared but for the two stump-side tiles; b1's the same tile for tile, and the level above the stump alike; b2's plain ground. Three of p1's slab tiles carry low bits b1's lack (F-776). After the load: both wrecks standing, b1 still not destructible, nothing at b2, no blast replayed. |

## For the findings it answers

- **F-729** (the small blast's reach): the ring the editor draws is the game's reach on a model three tiles across, to
  within 28 units either side for soldiers and 40 for cans (F-770).
- **F-767** (built broken): the placement is the wreck alone from the start, a plain actor no blast touches, with its
  forecast floors and cover, lit by its own bake, through a save and a load; the model that leaves nothing leaves its
  place open (F-771 to F-774).
- **F-768** (a pair from one file): the wreck swaps in where the file put it, the same shape and corner as the wreck
  built broken, with its cover; its floors read differently (F-775, F-776).

## Seen in passing

- Neutral-team units `XGUnit_0` and `XGUnit_1` (a Chryssalid's and a Sectoid's pawns, 99 health, in no squad) moved
  about the map between readings ((1103, 1007), then (527, 719), then (335, 623)) and logged `Accessed None 'm_kSquad'`
  in `AddVisibleEnemy`; they took no part in anything.
- The console blast on s1 logged `Accessed None 'EventInstigator'` in `ApplyDamageToMe` and `kDamageDealer` in Long
  War's `ModifyOnTakeDamage`: a console blast has no instigator; the damage applied all the same.
- The Load Game screen again opened on the profile's old ironman tab; `key Q` went to the quicksave's (F-765).
- A Sectoid revealed by b1 scampered to (239, 894.9), the forecast's low cover tile against b1's stump, before any
  check: the alien AI took the built-broken wreck's cover too (F-778).

## What it means

- The small blast's ring can be offered as drawn.
- A placement built broken can be offered: its shape, light, tiles and cover are the forecast's in the game and the
  save, and it stays so after a load; a model that leaves nothing is rightly not built.
- A pair from one file can be offered for where its wreck stands and the cover it gives. Its wreck after a break
  (like every swapped wreck, by the contracts) has no light of its own and draws near black beside one built broken.
- Whether a soldier can be ordered onto every tile of a swapped wreck is open (KB-140): one of p1's tiles took no move
  where b1's like tile did, the cursor found no floor on it, and its tile flags carry bits b1's do not.

## Left open

- KB-140: which part of the break's tile rebuild leaves the swapped wreck's tiles unlike the same wreck built broken;
  a move onto each of the four slab tiles, and the same on a wreck of EXP-198's, would show how far it reaches.
- The small blast's burst and its sound at this size (EXP-201 heard `PropaneExplosion03` on another).
- Plain Enemy Within, the quick build, a wreck with an offset built broken, a model built broken in a prefab.

The run's pictures, logs and report stay in the lab folder; none is kept in the repository.
