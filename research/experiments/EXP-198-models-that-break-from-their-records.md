# EXP-198 · Models that break, built from their records, played by day

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · three hidden runs with saving ·
[F-720](../findings-register.md#models-that-break-played-from-their-records-exp-198) to
[F-728](../findings-register.md#models-that-break-played-from-their-records-exp-198); KB-136

The game run of the asset library's stage B1 trial: placed models that break as their asset's record says, built by
the editor's own Build from a scratch library and two scratch projects (no hook), on URB_CommercialStreet cleared, in
its own daylight. EXP-194 played a hand-written proof at night; this run plays the real path and judges what that run
left: each effect preset's look, the two untried blast sizes, the wreck's light and standable top, a wreck's offset, a
mirrored wreck's cover and a second cut's collision. Stage B1's own findings (F-710 to F-717) and KB-135 are answered
in the "For stage B1's findings" section below; their register lines are updated when that stage is merged.

## What was played

- **The models**: every case is the specimen model (filled boxes, light density 0.2) under an id of its own whose
  record says how it breaks; its wreck is EXP-194's. A copy at light density 1.0 is two meshes; a further case is two
  concrete blocks 3 m apart made as three meshes, the first the left block's alone.
- **Map A** `URB_CS_B1Breaks` (baked): the wreck unlit (`light` none). Gone (1 HP), wreck (1 HP), a plain control, a
  wreck moved (96, -48, 0), turned 30 degrees and sized 0.85, a mirrored placement (-1.5, 1.5, 1.5), a group of two
  models and a game trash can, the two-mesh model, the two blocks, a wreck to stand on, an indestructible one.
- **Map B** `URB_CS_B1Effects` (baked, built with every preset tried and the wreck lit by one texel, `light` even):
  the dust, metal, sparks, splinters, glass and fire effects; the small, car and large blasts, each beside a trash can
  and a made wall; a small blast burning first (40 HP) and a car blast not burning first; the map's own sedan as the
  fire's reference.
- **Staged** one map at a time into lab3's test slot with `lab_install.py install <package> --game lab3`. lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before the first run and put back
  after the last: 50 files, the same checksums, both checked with a listing.
- **The runs**: `hidden_game.py --game lab3 --map <map> --saving --squad tools/viewer/tests/squad_default_lwr.txt
  --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`:
  session A (map A, about 3,370 s), session B (map B, about 2,640 s) and session B2 (map B again, about 1,790 s; session
  B's mission ended at turn 2, below), each ended by `send <out> quit`.
- **Blasts** as EXP-194: `aim <x> <y> --floor 0 "console ExplodeIt 192 1 35"` at a tile beside the case,
  `ExplodeIt 336 1 1000` for the heavy one; health by `getall XComDestructibleActor Health`; cover by `m_bInCover`,
  `m_iCurrentCoverValue` and `CurrentCoverPointFlags` on a soldier teleported onto the tile. Cover flags are read by the
  bits a1-wreck's tiles give from the geometry: bit 0 +Y, 1 -Y, 2 -X, 3 +X, and bit n+4 that side low.
- **Light**: pictures from one camera (`SetOverheadCameraParameters 40 1256 -45 | SetCameraYaw 0 | ViewLocation <case>`)
  with the fog lifted, and the mean of a patch of each (a few lines of Pillow in the out folder).
- **Aliens**: as in EXP-194 the pods stood among the cases, not at the edge the notes moved them to, and the squad
  landed at a different one of the map's landings each run (east on map A; round b3-small-burns, then in the middle
  south on map B). The pods among the cases were killed with `ExplodeIt 80..250 50 0` on their tiles (world damage 0:
  every case's health unchanged after); a Sectoid dropped far east (sessions A and B) or a far pod (B2) kept the
  mission going.

## How the effects were pictured

`aim`'s camera looks straight down on the active soldier with the cursor, the blast's tile, at the picture's top-left
corner. With the soldier on the case's far side the case lies between him and the corner; standing on the case's own
top (teleported with `--floor 1`) and blasting from 288 away, the camera is zoomed on it. The blast and the game's
picture went in one console line (`console ExplodeIt 192 1 35 | shot`), collected from the lab copy's
`Screenshots\PCConsole`: that is the blast's own frame; the next step's picture comes 5.5 s later. `slomo 0.25` and
`0.05` in the line changed nothing seen, and `key F9` (bound to `shot`) wrote no picture. Whether a break's effects and
sounds were started was read from the game afterwards: each `XComDestructibleActor_Action_PlayEffectCue` and
`..._PlaySoundCue` has `bActivated`, and the emitter pool keeps the template of an effect it spawned.

## Map A, URB_CS_B1Breaks (wreck unlit)

| Case | Result | Evidence |
| --- | --- | --- |
| Loads, drawn | passed | Every breaking case listed under its copy's name with its hit points; the plain control no destructible actor; no line about a case's mesh, material, texture or shader at the load or after; no convex cooking note for the breaking actors. |
| a1-gone (1 HP, nothing) | passed | 1 -> 0 at the first blast; gone, nothing floating; its baked shadow stays on the asphalt; a soldier walked 8 tiles onto its middle, no cover there. |
| a1-wreck (1 HP, wreck) | passed | 1 -> 0; the wreck in place, dark and flat. A soldier walked onto (-817,-1201) and stood on the wreck at z 109 (42 above the street), no cover; (-721,-1393) +Y high (50), (-721,-1201) on the wreck -Y high (50), (-625,-1201) -X low (30), (-913,-1009) +X low (30): all four as forecast. |
| a1-plain | passed | The heavy blast beside it: no destructible, unchanged in the picture. |
| a2-offset | passed | 1 -> 0; from one top camera centred on its whole's middle plus (96,-48), its wreck sits in the picture's middle as the unoffset wreck does in its own; its outline turned about 30 degrees against the unoffset one and about 0.84 its size. On (-1873,-145) a soldier stands on it at z 97; (-1681,-145) z 125, low cover (forecast +X low). |
| a2-mirrored | passed | 1 -> 0; the wreck half again as large, its slab on the mirrored side, closed. (-1009,-241): 50, +Y low and -Y high, as forecast; (-817,-241) +Y low as forecast; (-913,-241) +Y low and -Y high, one high side more than the forecast's +Y low; (-625,-49) on the wreck at z 115. (-1009,-145) not read: the cursor would not take it at floor 0 or 1. |
| a2-group | passed | The heavy blast at a's west tile: a, b and the can 90 -> 0 together (b 655 and the can about 500 from a blast of 336); a's wreck, b gone, the can's stump. |
| a3-cuts (two meshes) | passed | 90/90 -> 71/72 -> 27/45 -> 7/26 -> 0/0: each part loses alone, the second carried to half by the first's damaged state, both at 0 together; the wreck whole. |
| a3-second-cut (three meshes) | passed after the break; before it unclear | All three 1 -> 0 at one blast, both blocks gone; a soldier walked onto (-625,1103), the right block's middle, which its later meshes alone covered. Whether those meshes blocked before the break was not read; indirectly, the pod between the blocks scampered to the two tiles against the right block's east face. |
| a3-standable | passed | 1 -> 0; `goto 239 1007` stood the soldier on the wreck's body at z 109, no cover; (431,815) +Y high and (335,911) +X high, as forecast. |
| a3-indestructible | passed | 90 and TotalHealth 90 after the heavy blast; whole. |
| Save and load | passed | After the load every broken case 0, the indestructible 90; the wreck where it was and the plain one whole; (-721,-1201) and (-625,-1201) read as before the load. |

## Map B, URB_CS_B1Effects (wreck lit by one texel)

| Case | Result | Evidence |
| --- | --- | --- |
| b1-dust | break, sound passed; look seen in part | `StoneRubbleMedium02` 0.46 at 2.76 s. The blast's frame, twice: three or four grey-brown chunks over the case, no dust cloud; nothing at 5.5 s. The emitter pool held a `Masonry` component after. |
| b1-metal | break, sound passed; look seen in part | `MetalDebris03` 0.33 and 0.34. The blast's frame: a few small specks (session B), four pale grey chunks flying (B2); nothing at 5.5 s. |
| b1-sparks | break passed, both sounds passed; sparks NOT seen | Session B: `ElectricalSparks05` 0.33 and `MetalDebris02` 0.33 at 2.77 s (the spark's cue lasts 2.754 s: B2's reading at 2.77 s caught only the metal). No spark, chunk or flash in four pictures of session B or two of B2; the emitter pool held a `P_Sparks_Burst` component, so the system was spawned. |
| b1-splinters | break passed, look seen; sound NOT heard | Brown splinters and planks flying in the blast's frame, twice. No wave of the case at 2.7 s or 4 s, twice; its sound action ran (`bActivated` True; the cue lasts at most 3.86 s, reach 4,000). |
| b1-glass | break passed, look seen; sound NOT heard | A spray of pale shards in the blast's frame, twice. No wave at 2.7 s, twice; its sound action ran (the cue at most 3.52 s, reach 4,000). |
| b1-fire | passed | No fire in the blast's frame; at 5.5 s a big car fire over the wreck's middle, `FireCarTruck` 0.17-0.18. Burning on turn 1 and on turn 2 (262 s), and after a load (B2) the same single fire, its loop playing since the load. The sedan blown to its damaged state showed the same fire and loop (0.17) on its hood. |
| b2-small (radius 96) | look and sound passed; reach failed | Blasted from a tile 360 from the can: the generator's burst (dust puff, fragments, an orange flash) in the blast's frame, `PropaneExplosion01` 0.32, the model's own `RadialDamage` ("Damage Amount: 121"). The can (300 from its middle) and the made wall (262) untouched: a 96 radius at the middle of a model 316 by 404 reaches no tile outside its own footprint. |
| b2-car (two of 165) | passed | A white car fireball, then embers; `CarExplosion01` 0.45; the can 90 -> 0; the made wall gone whole, its baked shadow left. At 1 HP no burning first. |
| b2-large (three of 195) | passed | A fireball, then burning pieces; `CarExplosion05` 0.45; the can 90 -> 0; the made wall broken through for most of its length. |
| b3-small-burns (40 HP) | passed in play; FAILED after a load | 40 -> 20 (B), 40 -> 19 (B2) by one blast: the car's fire and smoke over the turret, `FireCarTruck` 0.17. At the next turn's start "Damage Amount: 1000", 2.25 s later its blast ("121"), the wreck, no fire left. After a load the wreck burns again: the damaged state's fire and loop restart on it (KB-136), and its blast replays before the battle is set up (`Accessed None 'm_kBattle'`), nobody hurt. |
| b3-car-quick (1 HP) | passed | The car's fireball at once, `CarExplosion03` 0.44, the wreck; no burning first. |

Every effect and sound action of the five debris cases read `bActivated` True after their breaks, those of the cases
not yet broken False.

## The wreck's light

From the one camera, fog lifted (mean L of a patch; ground in sun about 62 to 68):

| Picture | Whole model | Wreck top | Ground |
| --- | ---: | ---: | ---: |
| map A, unlit (`none`), a1-wreck after the load | | 33.8 (slab 34.6) | 63.4 |
| map A, unlit, a3-cuts | | 33.9 (slab 30.1) | 57 to 72 |
| map B, one texel (`even`), b3-car-quick | | 34.0 (slab 32.6) | 62 to 69 |
| map B, one texel, b1-dust (in a building's shadow) | 49.2 (before) | 34.5 | 71 to 76 |
| map A, the whole model, a1-wreck before / a3-indestructible | 65 to 79 | | 65 to 68 |

The two records draw the wreck the same in daylight, at about half the ground and half the whole model: lit, flat,
very dark, with almost no detail (its colour texture is a third as bright as the model's). **A wreck should get
`light` none by default**: 'even' adds a texel and changes nothing seen. Only b3-small-burns' wreck, after its burn and
blast, read brighter (42.5) with its panels visible; not chased.

## For stage B1's findings and KB-135

- **F-710** (a gone model's shadow is the game's own): a1-gone and the two blocks left their baked shadows, as said.
- **F-711** (the wreck unbaked): see the light above; 'none' is as good as 'even'.
- **F-712, F-713** (a lasting fire on the destroyed event, TimeBeforeDeath -1): the fire preset burned on across a turn
  and a load, one fire, as meant. But a model that burns first relights its damaged state's fire and loop on its wreck
  after a load (KB-136): the replay F-712 describes, on the damaged event.
- **F-714** (the debris presets' whole parameter sets): dust, metal, splinters and glass now show their pieces in the
  blast's frame (EXP-194 saw none); dust shows chunks but no dust cloud, metal a few chunks. Sparks still show none.
- **F-715** (the wreck's top a floor): every wreck tile read was as forecast (a1-wreck, a2-offset, a3-standable), soldiers
  standing on the wrecks at z 97 to 115. Its open question: a whole breaking model's top is a floor too: a soldier
  landed on b3-small-burns' base ledge at z 131 and two Sectoids stood on b1-sparks' top at z 106.
- **F-716** (a load replays a model's blast): b3-small-burns' blast replayed at the load (121, `m_kBattle`); nobody was
  in reach and nobody was hurt.
- **F-717** (the template alone, no impact definition): the templates alone draw a few pieces in the first frame; whether
  the impact definitions would add the dust and sparks is not told.
- **KB-135** (a mirrored wreck's high cover read none): not reproduced: on a2-mirrored the tile of that kind,
  (-1009,-241), read +Y low and -Y high exactly as forecast, and (-913,-241) one high side more than forecast. It is
  not EXP-194's map or tile, so it does not settle KB-135 as no defect.
- **F-625** (a second mesh's collision): see a3-second-cut; still not read directly.

## Seen in passing

- Map B's squad landed on and round b3-small-burns in session B; the pods stood among the cases in all three runs.
- Session B's mission ended at turn 2: its last alien took cover beside the burning sedan, and the sedan's blast at
  the turn's change killed it. Session B2 played what needed turns and a load.
- The car blast took a whole made wall down (only part of it with the large); EXP-194's took a tile's gap.
- `Accessed None 'EventInstigator'` in `XComDestructibleActor.ApplyDamageToMe` at every console blast on a case (the
  console blast has no instigator).

## What it means

- The Build's breaking models from their records behave as recorded: gone, wreck, offset, turn, scale, mirror, group,
  cuts, hit points, indestructible, save and load. The wreck's tiles are its forecast, its top a floor.
- Effects: fire can be offered; dust and metal show their pieces (not dust) and are heard; splinters and glass are seen
  and their sound actions run but no wave was caught; sparks are heard but not seen.
- Blasts: the car and the large blast are what they say; the small blast is seen and heard but reaches nothing beyond a
  model of this size. Burning first works in play and relights after a load (KB-136).

## Left open

- Sparks' look; the splinters' and glass' waves; the dust cloud (F-717's impact definitions).
- The small blast's reach on a model larger than two tiles.
- A second mesh's collision before the break (F-625).
- Whether the game's own cars relight their fire after a load once blown (the sedan was not loaded after its blast).
- Plain Enemy Within and the quick build were not played.

The runs' pictures and logs stay in the lab folder; none is kept in the repository.
