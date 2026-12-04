# EXP-116: the Small UFO Crescent in the game (stage U4, first build)

Date: 4 December 2026. Status: **paused partway** (the work was paused): session 1 played in full, session 2 stopped
after 6 of its 12 moves. Played unattended by the game-test skill:
- session 1 in the LWR 2.x lab copy (`--game lab`), out folder `<lab>\hidden-runs\exp116-crescent`;
- session 2 in the LWR v3 lab copy (`--game lab3`), out folder `<lab>\hidden-runs\exp116-crescent-lwr3`;
- summary `<lab>\hidden-runs\exp116-summary.md`, which holds the commands to resume session 2.

| | |
|---|---|
| In through the field | passed |
| The four doors (core room to the halls, halls to the pods) | passed |
| The seals before the tips | passed (no path beyond) |
| Cutaway | **failed**: the roof and crest never draw; the tips' tops never hide (F-315) |
| Cover by the hologram table and the curved walls | passed (30, 50, 50) |
| Cover beside the power core | **failed**: none (F-316) |
| Light inside | lit, the core green; the rooms' colours washed out by the open roof |
| Aliens inside | targetable through a door; their moves not seen (dropped Sectoids belong to no pod) |
| Looks from outside | passed: smooth hull, no seams seen, the field a glowing panel |
| Long War v3's flank sync (6 of 12 moves) | 0.018 ms a unit, worst frame 23 ms: as a plain stage |

Findings: F-315, F-316.

## The question

The crescent plan's U4: does the Small UFO Crescent, a small UFO made wholly of made shapes (private plan; generator
not in the repository), play in the game? Its layout:
- an energy field in the court wall leads into a core room under the crest, holding the game's power core;
- two halls lead off through the game's alien doors to a nav pod each, sealed beyond;
- the roof, crest and tip tops hide with the cursor inside (floor split at 186);
- lights inside, and cover blocks along the curved walls.

## The map

A baked prefab test on the blank stage (pt_295e8daebdef). On it tile middles fall at 47 plus multiples of 96, the
ship's floor reads z 68 at the cursor, and a soldier stands at z 71. This was the first build: the hull widened and
the small scout's entrance put in after it are not in it.

## What was seen

### Session 1 (play)

1. **The field:** a soldier walked from the court through the field into the core room ("moved 4 tiles"). The field's
   own tile gave no cover.
2. **Doors:** each opened and was walked through.
   - Core room to the +x hall ("moved 5"), and on to the +x pod ("moved 4").
   - Core room to the -x hall ("moved 5"), and on to the -x pod ("moved 3").
3. **Seals:** from inside each pod, tiles beyond the seal put the cursor on the tip's top (z 251), and no path was
   offered ("Unable to find a valid path"). A tile at the +x seal's corner gave no path either.
4. **Cutaway:**
   - **The roof and the crest never drew**, wherever the cursor was: in the court, on the crest's top, and with the
     soldier and cursor wholly outside the ship. The halls and rooms were open to the sky in every shot.
   - The cursor stopped on the crest's top (z 361) and the tips' tops (z 251), so their collision is there.
   - **The tips' tops never hid**, even with the cursor on the core room's floor.
5. **Cover:**
   - beside the hologram table: 30;
   - beside the +x outer wall: 50;
   - beside the -x court wall: 50;
   - beside the power core: 0 on its south and west sides.
6. **Light:** lit, not dark. The core glows green. The rest reads an even pale green-grey with the floor's light rows.
   With no roof drawn, daylight falls in and washes out the rooms' own colours.
7. **Aliens:** a Sectoid dropped in the +x pod was targetable through the open pod door (100 % to hit). Over two alien
   turns both dropped Sectoids went on overwatch and did not move. The log warns that dropped units belong to no pod.
   Nothing went through a wall. Movement inside the ship was not seen.
8. **Looks from outside:**
   - The hull shades smoothly, with its ribbed band and the light trim along its top. No seams or gaps were seen.
   - The field is a glowing blue-violet panel.
   - The tips' tops show a mottled blue-green stain texture unlike the hull metal.

### Session 2 (Long War v3's flank sync, the squadsight squad)

- 8 Sectoids were dropped inside the ship, 6 of them in cover.
- 6 moves were made in the court: 597 units synced in 11 ms, 0.018 ms a unit, worst frame 23 ms, no frame of 50 ms or
  more. That is the plain stage's level (EXP-113), far from F-293's farm map (0.9 to 1.23).
- The squadsight sniper's own moves (7 to 12) were not made before the pause.

## What it means

- **The ship plays as a UFO:** its field, doors, seals, walls' cover and props work. Its weight is no burden to Long
  War v3's flank sync, as far as six moves tell.
- **Its roof and crest are missing in the game**, though the page draws them and their collision is built (F-315). It
  must be found and fixed before the crescent can be used. The tips' tops not hiding is likely the same cause, or the
  building's floor boxes stopping at the seals.
- **The power core gives no cover** as copied (F-316).
- **To finish on resuming:**
  - session 2's remaining six moves;
  - aliens placed as a real pod, to see them move inside;
  - all of it again on the widened build with the scout entrance.
