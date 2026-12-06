# EXP-113: does a made shape's collision count slow Long War v3's flank sync? (E7b)

Date: 4 December 2026. Status: **played**. Played unattended by the game-test skill in the LWR v3 lab copy (`--game
lab3`): nine sessions on three quick prefab test builds. Out folders: `<lab>\hidden-runs\exp113-e7b-<n>-v<variant>`,
the summary `<lab>\hidden-runs\exp113-e7b-summary.md`.

| | |
|---|---|
| E7b (1, 20 or 200 collision elements on one wall) | no difference found; this layout never reached F-293's costly checks |

Findings: none new. F-293 gains a note.

## The question

A made shell's collision is cut into convex pieces (section 6.3 of the plan). F-293 found that tall pieces standing
across long sight lines make Long War v3's flank sync slow with a squadsight soldier in the squad. It also found that
meeting a hay bale by one box in place of its triangles changed nothing. The plan warns of a shell's element count only
if E7 finds that the count costs. E7b asks it in the game.

## The maps

Three prefab tests on the blank stage, built from a private generator (not in the repository). They are identical
except for the wall's collision:

| variant | the wall's collision |
|---|---|
| 1 | 1 box |
| 20 | 20 slices |
| 200 | 200 blocks |

- On every map a made wall runs along y 960 from x -1536 to 384, 16 thick and 288 high (it blocks sight). A side shell
  stands in a far corner.
- The squad starts south of the wall: the default LWR squad, with the sniper given Squadsight (character upgrade 3,
  read back in the game: `aUpgrades[3]=1`).
- Eight Sectoids were dropped north of the wall on two rows, where no soldier saw them.

## The method

- Each session: 12 moves, each soldier two tiles out and back by `goto`.
- What was read: LWR's line `LWRMOVE ... move timed ... flank sync <U> units (<M> ms)` for every move.
- Nine sessions in the order 1, 20, 200, 20, 200, 1, 200, 1, 20, because sessions on the test PC land at one of two
  levels whatever the map (F-293).
- Three soldiers had a squadmate on the tile east of them, so they moved west and back instead.

## What was seen

- Every session timed all 12 moves, and none crashed. Moves were smooth: about 2.1 s, about 131 frames averaging 16 ms,
  worst frame 20 to 23 ms. One 80 ms frame in session 9 was not the flank sync (that move's sync took 1 ms).
- The flank sync cost per unit synced:

| variant | sessions | ms per unit | mean | spread |
|---|---|---|---|---|
| 1 box | 1, 6, 8 | 0.014, 0.016, 0.025 | 0.018 | 0.011 |
| 20 slices | 2, 4, 9 | 0.024, 0.010, 0.019 | 0.018 | 0.014 |
| 200 blocks | 3, 5, 7 | 0.019, 0.015, 0.025 | 0.020 | 0.010 |

- The variants' means lie within 0.002 of each other. The sessions of one variant spread by 0.010 to 0.014.
- A move logs 0 to 5 ms of flank sync in whole milliseconds, so the rounding is as large as anything to be measured.

## What it means

- **On this layout the count makes no difference.** 1, 20 and 200 elements cost the same.
- **The test is weak.** No session came near F-293's levels (about 0.90 or 1.23 ms per unit): all nine are about 50
  times lower.
  - The Sectoids stood behind the wall in the open, and LWR's turn-end lines say no soldier saw any of them.
  - F-293's costly line checks are asked about a target in cover that the squadsight shooter does not see. The
    Sectoids here were in no cover, so the costly checks were probably never asked.
- **What follows.**
  - The element count is not warned of (section 6.3: only if E7 finds a cost). It is still printed with every build of
    a shell.
  - A stronger test would put the aliens in cover beyond the wall and past its ends, with more units, as in F-293's
    save. That test is left for later (E7c in the progress ledger).
