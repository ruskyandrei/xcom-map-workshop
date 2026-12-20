# EXP-204 · A swapped wreck's top as a floor, and a model's cover on the game's own tiles

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving, one quicksave, no
load · [F-896 to F-899](../findings-register.md#stage-d1s-trial-played-exp-204); KB-140 and KB-135 stay out

The game run of the asset library's stage D1 trial: two defects the defects pass fixed offline, on one small map.

1. **KB-140's fix (F-776, F-892).** In [EXP-202](EXP-202-small-blast-ring-a-pair-and-placements-built-broken.md) the
   wreck a break swapped in took the cursor at the ground and one of its slab tiles took no move, where the same wreck
   built broken was walked on everywhere. The fix: a model that breaks into a wreck saves `bPathColliding` on.
2. **KB-135's fix (F-893).** The editor forecasts a model's tiles and cover on the game's own grid, a unit off its
   own. A block stands with its west side 1.5 units off the game's tile middle line: the forecast now gives the two
   tiles beside that end no cover.

## What was played

- **The map** `URB_CS_D1Trial` (baked, built by the Build from a scratch library and project, not rebuilt for the run):
  URB_CommercialStreet cleared, by day, one flat asphalt patch at z 0, tile middles at x = 47 + 96 i, y = 47 + 96 j.
  Specimen files made by script, no library's model: `crate` (an orange box 172.8 across, 64 high, 1 HP) with its
  `Crate_wreck` in the same file (a dark slab 16 high with a stump 51.8 across and 51.2 high at its +x +y corner), and
  `block` (a glowing cyan box 172.8 across, 64 high, that stays whole).

  | Case | Built actor | Box x, y | What it is |
  | --- | --- | --- | --- |
  | p1 | `XComDestructibleActor`, 1 HP, `bPathColliding` true | -470.9 to -298.1, 681.1 to 853.9 | the crate whole; its wreck swapped in at the break |
  | b1 | plain `XComLevelActor`, `bPathColliding` true | 105.1 to 277.9, 681.1 to 853.9 | the same crate built broken: the wreck alone |
  | g1 | plain `XComLevelActor`, Floor off | -1391.5 to -1218.7, 777.6 to 950.4 | the block; its west side 1.5 east of the game's tile middle line x -1393 |

- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3` (it replaced the slot's last
  trial); it streamed its own landing intro and no other level. lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside
  (a rename on the same drive) before and put back after: 50 files, the same total size, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_CS_D1Trial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step
  "wait 50" --step "key 0x91" --serve 1800`, about 2,400 s, ended by `send <out> quit`. One turn ended (for the last
  walk).
- **Aliens**: the pods were not at the east edge the notes moved them to (as in EXP-202). A teleport revealed one pod,
  and the pod by g1 scampered against p1's west and north sides; six Sectoids were killed by `ExplodeIt 80 50 0` on
  their tiles (world damage 0: p1 still 1 HP after). Five were left, none among the cases.
- **Readings**: the cursor's height by `aim`; floors by soldiers walked on (`goto`); cover by `XGUnit m_bInCover`,
  `m_iCurrentCoverValue` and `CurrentCoverPointFlags` on a soldier teleported onto each tile; tiles by `save_tiles.py`
  on the quicksave, against the built package.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| 1. It loads clean | passed | Its own intro streamed, no `patch_` or fast-rope level; no line about a model's mesh or material; the cooking notes only for the brick piles, the ground patch and a cutout box. p1 listed with 1 HP, no row for b1 or g1; `bPathColliding` True on p1 and b1, False on g1, as built. |
| 2. p1 whole, before the break | reading | The cursor on (-433, 719) read 128 (the crate's top, 64 over its 64). A soldier ordered there by `goto` "moved 9 tiles" and stood on it at z 131; a picture shows him standing on the orange crate's top (F-898). |
| 3. p1 broken, beside b1 | passed | Broken by `ExplodeIt 96 0 35` from (-529, 719): health 0, its mesh `Model_crate_wreck_<digest>_W1`. The cursor read 80, 80, 80 on p1's three slab tiles and 115 on its stump, as on b1's four (EXP-202: 64 on all of p1's). `goto` onto (-433, 815) (EXP-202's failing tile) and (-337, 719) stood at z 83, onto the stump (-337, 815) at 118, b1's (143, 815) at 83; (-433, 719) took a soldier at 83 on the next turn, walked on from the ground. (-241, 815) and (-337, 911): in cover, value 30, 0x804444 and 0x402222, b1's (335, 815) and (239, 911) exactly (F-896). |
| 4. g1 | passed | (-1393, 719) and (-1393, 1007), beside its west end: not in cover, value 0, flags 0, no shield in the pictures. The controls (-1297, 719) and (-1297, 1007): in cover, value 30, 0x21111 and 0x42222 (+Y and -Y), the half shield in the picture (F-897). |
| 5. Quicksave, the save's tiles | passed | `key F10`, then `save_tiles.py` on the save for the three boxes: p1's tiles flag for flag b1's on every level, column for column, with none of EXP-202's extra bits (0x4 on (-433, 815), 0x10 on (-337, 719), 0x14 on the stump's tile). g1's two west-end neighbours save the plain ground's flags, its two controls cover bits (F-896, F-897). |

A soldier left on the whole crate when it broke (he had no move left) came down with it onto the slab: z 131 before,
83 after, on (-433, 719).

## Seen in passing

- Long War's body placement moved two Sectoids killed beside the whole crate "to its body" at (-433, 815, 119), on
  the crate's top tile at its floor height, while their ragdolls lay on the ground beside it (F-898).
- After a `goto` the soldier stays the active one while he has a move left; the game goes on to the next only when he
  has none. A `TeleportToCursor` meant for the next soldier then moved the one who had just walked (his walk was read
  first) (F-899).
- Neutral-team units `XGUnit_0` and `XGUnit_1` moved about the map between readings, as in EXP-202.
- Every tile of all three boxes went from the bake's low bit 1 to 0 in the save, the cases and the plain ground alike:
  the save's own rebuild, not the cases'.

## What it means

- **A swapped wreck's top is now a floor as a built-broken one's** (KB-140's fix seen in the game): the cursor, a move
  onto every tile, the cover beside it and the save's tiles are b1's. F-776 is verified.
- **The whole model's top is a floor too**, as F-892 said it would be once `bPathColliding` is on: a soldier climbs onto
  the 64-high crate, and one standing there comes down onto the wreck when it breaks.
- **The block's cover is the forecast on the game's tiles** (KB-135's fix seen): the side 1.5 units off the game's
  middle line is passed by the sweep, as the forecast now says; the editor's old grid would have given both tiles low
  cover. F-893 is verified.

## Left open

- Plain Enemy Within and the quick build.
- A wreck under an offset, mirrored or of several cuts after the fix (the same actor flag; held by the compiler's and
  the Build's tests).
- A load of the quicksave (not asked; EXP-202 loaded the same kind of wreck).

The run's pictures, logs, save tile listing and report stay in the lab folder; none is kept in the repository.
