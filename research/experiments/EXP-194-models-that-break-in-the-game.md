# EXP-194 · Models that break, played in the game

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · two hidden runs with saving ·
[F-619](../findings-register.md#models-that-break-the-asset-library-plan-stage-b0) to
[F-629](../findings-register.md#models-that-break-the-asset-library-plan-stage-b0)

The game run of the asset library's stage B0 trial (built offline in F-616 to F-618). The editor is about to let a
placed model break in battle: with hit points or indestructible, leaving nothing or a second model as its wreck,
with an effect and a sound from the game's own and, as a separate choice, a car's blast. Nothing of it had been seen
in the game. This run decides whether and how it is built.

## What was built

- **The model**: a model of about 21,000 triangles in three parts (the one of EXP-190 to EXP-192), and **a wreck made
  from it**: its lower third collapsed and tilted, the corner at -X, +Y bitten off, a leaning slab at its +X, -Y corner,
  its colour darkened to a burnt brown (the wreck's colour texture averages a third of the model's brightness), no
  glow; 2,661 triangles, 0.74 m high but the slab's 1.45 m. A copy at light density 1.0 is built as two meshes.
- **Map A** `URB_Bar_B0Breaks` (baked, 24.4 MB): rows 1 to 3, thirteen cases. Hit points 1, 90 (the default), 300 and
  indestructible, each leaving nothing (row 1) and leaving the wreck (row 2; r2-custom1's swap record with no lightmap,
  r2-default's with the one-texel "even" light); a plain control (r3-plain); one at scale (-1.5, 1.5, 1.5) (r3-mirrored);
  a group of two models and a game trash can that break together (r3-group); the two-mesh copy (r3-cuts).
- **Map B** `URB_Bar_B0Blasts` (baked, 22.2 MB): rows 4 and 5. Effects on break (dust: `FX_Destructible_Templates.Masonry`
  and `StoneRubbleMediumCue`; sparks: `P_Sparks_Burst`, `Machine_Human`, `ElectricalSparkCue`, `DebrisMetalCue`; fire:
  `P_Fire_Fill`, `FireCarTruckCue`; metal: `FX_Destructible_Templates.Metal`, `DebrisMetalCue`), the car's blast
  (`P_Car_Explosion`, `CarExplosionCue`, two `RadialDamage` of radius 165 and damage 6) beside a trash can and a made
  wall, the same beside a soldier, "burns first" (40 hit points, a car's fire and `DamageOverTime` 1000 a turn later),
  two blasting models in one group, and the map's own sedan as the reference.
- **Staged** one map at a time into lab3's test slot with `lab_install.py install <package> --game lab3`. lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before the first run and put back
  after the last (both checked with a listing: 50 files, the same bytes).
- **The runs**: `hidden_game.py --game lab3 --map <map> --saving --squad tools/viewer/tests/squad_default_lwr.txt
  --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`;
  session A about 4,830 s, session B about 2,400 s, each ended by `send <out> quit`.
- **Blasts**: as EXP-178, `aim <x> <y> --floor 0 "console ExplodeIt 192 1 35"` on the case's blast tile, and
  `ExplodeIt 336 1 1000` for the heavy one; health by `getall XComDestructibleActor Health` / `TotalHealth` /
  `getall XComDestructibleActor_Toughness Health`; cover by `getall XGUnit m_bInCover`, `m_iCurrentCoverValue`,
  `CurrentCoverPointFlags` on a soldier teleported onto the tile; sounds by `console ListWaves` in the blast's own steps
  and `listen`; tiles also from the quicksave with `save_tiles.py`.
- **Aliens**: the pods were not at the maps' edges, as the trial's notes expected, but among the cases (on map A one
  Sectoid stood on top of r2-default and another on r1-default, at z 111). They were killed with
  `ExplodeIt 32..170 50 0` on their tiles, which broke nothing (every case's health unchanged after); one pod was kept
  a map to keep the mission going.

## Map A, URB_Bar_B0Breaks

| Case | Result | Evidence |
| --- | --- | --- |
| Loads, drawn, solid | passed | Every case drawn and standing as the plain control; all twelve breaking actors listed as `XComDestructibleActor` with their own toughness (`XComLevelActor_475.XComDestructibleActor_Toughness_5` and so on) and the case's hit points; the log names them only in the usual convex cooking notes; no `Accessed None` from them, no `DefaultMaterial`, missing mesh or shader. A soldier beside a whole breaking model (map B's r5-blast-soldier) took high cover, 50, from it. |
| r1-custom1 (1, nothing) | passed | 1 -> 0 at the first blast; gone, nothing floating; a soldier walked 9 tiles onto its middle tile; no cover beside its old side. Its baked shadow stays on the ground (F-621). |
| r1-default (90, nothing) | passed | 90 -> 68 -> 45 -> 23 -> 3 -> 0 (broke at the 5th); walked through its footprint. |
| r1-custom300 (300, nothing) | passed | 300 -> 283 -> 263 -> 242 -> 150 -> 134; survived the five, gone after the heavy; walked through. |
| r1-indestructible | passed | 90 after five blasts and the heavy; stands. |
| r2-custom1 (1, wreck, no lightmap) | passed, light dark | The wreck in place, slab at +X, -Y (a soldier beside it read in a picture from above); dark and flat (below). Tiles: see F-623. |
| r2-default (90, wreck, "even" light) | passed, light dark | 90 -> 76 -> 45 -> 27 -> 13 -> 0; its wreck the same as r2-custom1's, the two lights not told apart. |
| r2-custom300 (300, wreck) | passed | 300 -> 284 -> 266 -> 250 -> 235 -> 150; kept 150 across the save and load; the wreck after the heavy (-314). Cover as forecast at (47,239) +X high and (239,239) -X high. |
| r2-indestructible | passed | 90 throughout, no wreck. |
| r3-plain | passed | Not a destructible actor; unchanged after the heavy blast. |
| r3-mirrored (1, wreck at -1.5, 1.5, 1.5) | passed | The wreck half again as large, its slab at -X, -Y where the unmirrored one's is at +X, -Y (the same camera from above): the mirror is drawn mirrored. Its slab's high cover at (-1297,911) not read (F-623). |
| r3-group | passed | The heavy blast at a's west tile: a, b and the can 90 -> 0 together; b and the can were 535 and 549 from the blast, outside its 336. a's wreck, b gone, the can's own wreck. |
| r3-cuts (two meshes, 90 each) | passed | 71/73 -> 45/28 -> 30/10 -> 0/0: each part loses alone, the damaged state is carried to the other (45, half), and when one reaches 0 the other goes with it; the wreck shows whole. |
| r3-cuts' second mesh solid before | unclear | See F-625. |
| Quicksave and load | passed | After the load: the broken stay broken (0), r2-custom300 keeps 150, the wreck where it was with soldiers still standing on it, r1-custom1 still gone. |
| Target and grenade | passed (second take on map B) | "No targets available." with a soldier four tiles from r2-default; his AP grenade (Long War's needle grenade) landed in its footprint and took nothing; on map B an HE grenade took r5-burns-first from 40 to 20 (world damage 35, as the console blast). |

The wrecks' light: from above in the same camera, the whole model reads a mean of 28 to 30 against the ground's 30 to
31; both wrecks read 16.5 to 16.9 (the slab 14.5 to 15.4), the ground's baked shadow beside them 23 to 25. From the
play camera's pitch the wreck's top reads 19 against the ground's 31. Neither black nor full bright, no flicker in any
picture, no shading across its faces; a soldier standing on it changed nothing at his feet. The two swap records (no
lightmap; one texel of the nearest lit piece) give the same figures within 0.3. For scale, the wreck's colour texture
is a third as bright as the model's, so a wreck lit as the whole would read about 10: it is lit, by the scene's
light without its baked detail.

## Map B, URB_Bar_B0Blasts

| Case | Result | Evidence |
| --- | --- | --- |
| r4-dust | break passed, sound passed, effect not seen | `StoneRubbleMedium04` 0.52 (owner the case) about 3.7 s after the break, gone by about 10 s; pictures from about 4 s on show only the wreck. |
| r4-sparks | break passed, one sound of two, effect not seen | `MetalDebris01` 0.41; the electrical spark's wave never listed; nothing in the pictures. |
| r4-fire | break passed, a brief flare | A few embers over the wreck at about 3 s, nothing at 15 s; `FireCarTruck` 0.30 then gone; after the load it loops again for good (0.45 from 600 a turn later): F-626. |
| r4-metal | break passed, sound passed, effect not seen | `MetalDebris04` 0.18 at about 2.8 s. |
| r5-blast-prop-wall | passed | The notes' north tile refused by the cursor; the blast from (-1969,815), 273 from the can and 343 from the wall: the model's car explosion and `CarExplosion02` 0.46; the can 90 -> 0; the made wall broken through in its middle; the wreck stays. |
| r5-blast-soldier | passed | The soldier on (-145,623), 136 from the +X blast's middle: "Damage Taken: 6" (5 off his second bar, 1 HP), panicked; the preset's full 6, not halved. `CarExplosion03` 0.18. |
| r5-burns-first | passed | The HE grenade took it to 20 (capped at half): a car's fire over its turret, `FireCarTruck` 0.30; at the next turn's change "Damage Amount: 1000", the explosion, 20 -> 0, the wreck; the same turn change and the same lines for the sedan. |
| r5-group | passed | Two car explosions at the same moment (`CarExplosion03` 0.46 and `CarExplosion01` 0.45, both 4.56 s in), two wrecks. a's blast reaches b's box too. |
| The sedan | reference | Two `ExplodeIt 192 1 200`: 500 -> 390 -> 250 (damaged), a flame on its hood and `FireCarTruck` 0.17; burnt black at the next turn's change. |
| Blast replayed on load | replayed, nobody hurt | At the load, before the battle is set up, all four `RadialDamage` actions of the two blown models run again ("Damage Amount: 241" each, `Accessed None 'm_kBattle'` beside them); the soldier on (-145,623) kept 5/6 and 0/5, no "Damage Taken"; the wrecks, the broken can and wall stay. Whether the flame plays again was not seen. |

Every model's blast also starts the game's ordinary fires round it (`FireBarn` from the grenade); the sounds play from
the actor that broke.

## Seen in passing

- The squad of map A landed at (1487..1775, 719..1103), not where the notes said; the pods stood among the cases.
- A Sectoid scampered onto the top of a whole model (z 111) and was killed there.
- The heavy blasts and grenades leave small burning spots on the ground round the cases.
- The last Sectoid on map B shot and killed the panicked soldier at the turn's end (the alien's shot, not a blast).

## What it means

- **The retype works**: the Build's `XComDestructibleActor` with no archetype and a toughness of its own loads, draws,
  collides and gives cover as the plain model, takes damage as a game prop (with the game's damaged state at three
  quarters, capping at half), never breaks when indestructible, and breaks at 0.
- **Leaving nothing** frees every tile; the model's baked shadow stays on the ground (KB-120).
- **The wreck** stands in the right place, size and orientation, mirrored when the placement is; its light, with no
  lightmap or with the flat texel, is the same: lit, dark and flat. `light` 'none' is as good as 'even' and simpler.
- **Tiles after a break** follow the wreck for its slab (high cover where forecast); the low wreck body becomes a floor
  soldiers stand on, where the forecast gives low cover (KB-122).
- **Save and load** keep broken, whole and health. **Groups and two-mesh models** break as one.
- **Effects**: the debris templates and sparks are too short for a hidden run's pictures (two to three seconds a step);
  their sounds play once. The fire preset (`P_Fire_Fill`) is a brief flare, and its looping sound restarts at a load and
  never stops (KB-121). **The car blast** is a car's: look, sound, damage to props, walls and soldiers (6, full), burns
  first and explodes at the next turn's change, two in a group both go off; **a load replays its damage**, but before the
  battle is set up, and nobody was hurt.

## Left open

- The look of the dust, sparks and metal debris effects (a picture within a second of the break).
- Whether a cut model's second mesh blocks (F-625): a model whose second mesh alone covers a tile's middle.
- Whether the car's flame plays again at a load, and whether a replayed blast can hurt a unit in some other state.
- The mirrored wreck's slab cover at (-1297,911) against the forecast's high cover.
- Plain Enemy Within and the quick build were not played.

The run's pictures and logs stay in the lab folder; none is kept in the repository.
