# EXP-201 · The break presets rebuilt, and a burnt car after a load

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving, one quicksave
loaded twice ·
[F-737 to F-739, F-762 to F-766](../findings-register.md#the-break-presets-rebuilt-played-exp-201); KB-136

The game run of the asset library's stage B1b trial. EXP-198 left five things short: the sparks' look, the dust cloud,
the splinters' and the glass' sounds, and the small blast's reach; and a model that burned before it blew burned again
after a load (KB-136). Stage B1b read the game's props for why (F-729 to F-735) and rebuilt the presets: the small
blast counted from the model's sides, the effects given the whole height and their reference props' impact
definitions. This run plays that trial and loads a map car that burned and blew beside a model that did.

## What was played

- **The map** `URB_CS_B1bTrial` (baked, built by the Build from a scratch library and project): URB_CommercialStreet
  cleared, by day, one flat asphalt patch. Every case is EXP-198's specimen (316 by 404, 145 high) under an id whose
  record says how it breaks: fire, sparks, rubble (dust as rebuilt), splinters twice, glass twice, the small blast,
  a car blast burning first (40 HP). Beside them: copies of the map's own props that play the same template with an
  impact definition of their own (a circuit panel, a planter, a park bench, an open sign), two trash cans by the small
  blast, and the map's own sedan (a taxi) with a can 129 from its west blast.
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3` (it streamed its own landing
  intro). lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before and put back
  after: 50 files, the same sizes and checksums, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_CS_B1bTrial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step
  "wait 50" --step "key 0x91" --serve 1800`, about 3,740 s, ended by `send <out> quit`.
- **Aliens**: the pods stood among the cases again and scampered onto them when seen (one Sectoid onto the small
  blast's model, others beside the rubble and splinters cases). Eight were killed by `ExplodeIt 150 50 0` on their tiles
  (world damage 0: every case's health unchanged); a pod of two kept far from the cars kept the mission alive.
  `console ToggleInvincibility` was on through the one alien turn.
- **Blasts** as EXP-198: `aim <tile> "console ExplodeIt 192 1 35"` beside a case, `ExplodeIt 192 1 1000` for a reference
  prop. Health by `getall XComDestructibleActor Health`; soldiers by the combat log's `Damage Taken` and their pawns'
  Health (LWR's hit points plus its second bar).

## How it was looked at and listened to

- `aim`'s camera looks straight down on the active soldier, the blast's tile at the picture's top-left corner; the
  soldier stood on each case's far side. After every `TeleportToCursor` he was reselected with `key TAB 6`: without it
  the camera stays where he was, the next `aim` runs away ("70 tiles away, too far to point at") and its pictures show
  the old place (the small blast's own pictures were lost so).
- The game's own pictures (`console shot`), three seconds apart in real time, from the lab copy's
  `Screenshots\PCConsole`.
- **`slomo` does not slow the game here**: `console slomo 0.05` leaves `WorldInfo.TimeDilation` at 1.333 (Long War's
  game speed). The notes' slowed pictures were therefore the blast's frame, then 3.7, 7.4 and about 40 s of game time
  later. `console set WorldInfo TimeDilation 0.05` does hold, and was used for the planter and for the rubble's second
  take: pictures then fall at about 0, 0.14 and 0.28 s of game time. Sounds play in real time either way.
- Sounds: `type ListWaves` in the blast's own `aim`, answered 2.1 s after the break (the break marked by the tile
  rebuild's log line), with the camera 1,256 above the soldier beside the case. `getall AudioComponent SoundCue` named
  no debris cue at all, not even the bench's while it played; `ListWaves` in the blast's own console line is too early
  (the break's sound starts after that frame).
- After one quicksave and load (below) the save was loaded once more to put every case back whole for the second
  takes. The Load Game screen opened both times on another tab (an old ironman campaign of the lab copy's profile);
  `key Q` went to the quicksave's.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| It loads clean | passed | Every case listed with its hit points (1; the burning one 40); the references, cans and sedan with theirs. No line about a case's mesh, material, effect or sound; the convex cooking notes only for the map's brick piles and the made ground. The specimens drawn whole and textured. |
| Sparks (e2) | passed for the look | The blast's own frame: about eight orange spark streaks with a glow and a dozen near-black machine chunks over the case (F-739). Nothing in the air 3.7 s on; no small fire seen. The circuit panel's own break was not seen: from the notes' tile it was not broken (223 from it, past the blast's 192), and the second take broke it from 127 with the panel outside the picture (F-766). |
| Rubble rebuilt (e3) | seen in part: dust thin | Notes' way (slomo not working): about twenty grey chunks and a few burning sparks in the blast's frame, no dust; five or six small fires round and on the case 3.7 s on. Second take, slowed for real: at 0.14 and 0.28 s about forty grey chunks, a dozen burning sparks and **two small dust puffs** at the case's foot. The planter, broken the same way: a brown dust cloud over its whole place with as many chunks (F-762). |
| Splinters (e4, e5) | look passed; sound unclear | Brown planks and bits in both blast frames. No wood wave at 2.1 s for e4 or e5, nor for e4 on the second take (the listen in the blast's own line came too early), while the bench, broken and listened to the same way, played `WoodDebrisMedium08` 0.31 at 2.11 s. Both sound actions ran (F-763). |
| Glass (e6, e7) | passed | A spray of pale shards in both blast frames. No glass wave in the first two listens; on the second take `BuildingWindowBreak14` 0.31 of e6 at 2.10 s. The open sign's own break played `MetalDebris02`, no glass wave (F-763). |
| Small blast (s1) | passed | Soldier A (222 from its middle, 28 inside its stated reach) took 3 (`Damage Taken (Alpha): 3`, his second bar 5 to 2); soldier B (293.5, 43.6 outside) nothing; the can inside (200) 90 to 0, the can outside (300) 90. The model's blast of 249.9 (`DamageRadius`), `PropaneExplosion03` heard. The console blast reached none of them (F-738). |
| Burns first, then a load | passed: KB-136 is the game's | k1 40 to 19, the car's fire on its turret and `FireCarTruck` 0.29; the taxi 500 to 377 (no fire) to 250, the same fire on its hood and loop 0.28. At XCOM's turn 2 both blew ("Damage Amount:1000" twice), their wrecks with no fire and no loop, the can by the taxi broken. After the quicksave's load: four blasts of 241 replayed with `Accessed None 'm_kBattle'` before the battle was set up, nobody in reach (the replays hit the wrecks themselves: -192, -263); **both wrecks on fire again**, a big fire with smoke on each, `FireCarTruck` 0.27 and 0.28 still playing about 90 s on; every effect and sound action read activated as before the save (F-737). |
| Fire (e1) | passed | 5.5 s on a big fire with embers over the wreck's middle; `FireCarTruck` 0.18 at 3.91 s. |

## For the findings it answers

- **F-726, F-729** (the small blast's reach): counted from the model's sides it reaches what it says, and no further.
- **F-714, F-724, F-730** (sparks unseen): seen, in the blast's own frame. Whether the streaks are `P_Sparks_Burst`'s
  sparks or the impact definition's burning sparks the picture cannot tell; both are orange, and the rubble case's
  definition drew a few of the same. F-730's reading that nothing of the sparks exists in the blast's frame does not
  hold for the picture the console's `shot` in that line writes.
- **F-717, F-733** (impact definitions): burning sparks with the chunks and small fires about 0.3 s on that live a few
  seconds, as the definitions say, seen on the rubble case.
- **F-732** (the whole height): the rubble's chunks fly over the case's whole top, the shards and planks over its
  top; nothing to compare from below.
- **F-734** (the dust cloud): a few puffs in the first 0.3 s, as read; far less than the planter's cloud.
- **F-731** (two sounds): glass's heard once in three listens, wood's not in three, at 2.1 s, where 3 of 9 wood waves
  and 5 of 14 glass waves still play.
- **F-716, F-727, F-735** (a load after a burn): the game's own car does what the model does.

## Seen in passing

- The trial notes' blast tiles for the circuit panel (223 from it), the planter (196) and the open sign (208) are past
  the console blast's 192: the panel was not broken from its tile, and the planter and the sign were broken from
  nearer tiles (99 and 111) instead.
- After the second load a scripted line of the game's (Dr. Vahlen) moved the camera between two of the rubble's
  pictures.
- `hidden_game.py send` whose printed log holds a character its console cannot encode stops with "'charmap' codec
  can't encode" when its output is captured to a pipe; the game goes on with the steps. With `PYTHONIOENCODING=utf-8`
  it does not.
- The console needed `key 0x91` again after each load.

## What it means

- The small blast can be offered as built.
- Sparks can be offered on its look (an orange burst of sparks with dark chunks); its sound was heard in EXP-198.
- Glass is seen and heard: it can be offered as built.
- Splinters is seen; its sound was not caught in five listens across two runs while the bench's was in one: that
  stays open, and is the only thing between splinters and being offered.
- The rebuilt dust draws a few puffs and many chunks, small fires after: dust still has no cloud like the game's
  planter's.
- A model that burned before it blew relights after a load exactly as the game's own car does: KB-136 is the game's
  behaviour and stays as it is.

## Left open

- The splinters' sound: a listen sooner than 2.1 s after the break (e5 is still whole in the map), or the wood cue's
  wave asked of the game some other way.
- The circuit panel's own sparks, pictured, to compare with ours.
- Whether the rebuilt dust should draw more (the planter's set is masonry `Large`; ours `Med`).
- Plain Enemy Within and the quick build were not played.

The run's pictures, logs and report stay in the lab folder; none is kept in the repository.
