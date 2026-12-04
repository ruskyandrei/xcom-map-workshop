# EXP-114: the made shells plan's third round in the game (E3 again; made ground E10 to E13; the S8 corner block)

Date: 4 December 2026. Status: **played**. Played unattended by the game-test skill in the LWR 2.x lab copy (`--game
lab`), on three baked prefab test builds, one hidden game at a time. Out folders: `<lab>\hidden-runs\exp114-s3b`,
`exp114-s6` (E13 in `exp114-s6-e13`) and `exp114-s8`, the summary `<lab>\hidden-runs\exp114-summary.md`.

| | |
|---|---|
| E3c (into the tall vault from its open end) | passed: F-313's fix holds |
| E3d (round the vault's mitred corner) | passed, from the move (the roof hides the path) |
| E3e (cover beside the vault's legs) | high cover (50) at both tiles |
| Vault corner look | smooth on the inside of the L; the outer roof changes tone along the mitre |
| E10 (a one-level rise, its winding ramp and landing) | passed: walked up, stood on, climbed on, cover, looks |
| E11 (one-level and two-level squares) | passed for soldiers; alien jumps unclear |
| E12 (paint against the game's pieces) | passed |
| E13 (rough tops, depths 3 to 24) | passed: every tile offered and flat, cover kept |
| S8 corner block: door, stair, upper floor, ladder, cutaway | passed |
| S8 corner block: cover | high cover at piers and parapet; none at the storefront glass (the game's own window) |
| S8 corner block: looks | passed: smooth arc, unbroken cornice, no lip; the made roof darker than the Bar's |

Findings: F-313 verified fixed in the game. None new.

## The question

Round two (EXP-112) found that soldiers could not stand inside the tall vault: its collision filled the game's
standing box over the tiles inside it (F-313). The vault was made again with legs 128 and its collision clear of that
box, and check F5 now asks the game's rule. Round three plays that vault again, the made ground of stage S6 (never yet
in the game), and the S8 corner block, a two-storey brick corner building made with the shape tools beside a copy of
the game's Bar.

## The maps

Three prefab tests on the blank stage, built from private generators (not in the repository), each baked:

| Map | What |
|---|---|
| S3b | The L vault (legs 128, crown 232) with a deck over its first leg; the rest as in EXP-112. |
| S6 | Made ground: a one-level rise with a curved outline, a rough face and a winding ramp with a landing (E10); four squares one and two levels high, made as one record or as two (E11); two plateaus and a mound beside the game's own pieces (E12); four rough tops of depths 3, 6, 12 and 24 (E13). |
| S8 | The corner block: a rounded street corner of radius 240, a cornice, a storefront, a stair, a ladder to the roof, the game's windows and door copied in, a copy of the Bar's corner beside it. |

On these stages the ground reads z 64 at the cursor, a soldier z 67, and tile middles fall at 48 plus multiples of 96.

## What was seen

### The vault (S3b)

- **E3c:** a soldier walked in from outside the open end, "moved 6 tiles", and stood inside the first leg at
  (239, 1103, 67). F-313's fix holds in the game.
- **The cursor under the deck:**
  - at an inner deck tile it reached the ground (z 64);
  - at the deck's last tile it took the deck's top (304).

  The specimen has no building, so nothing holds the cursor to a storey. This is the game's own pick of a floor, and
  the S3b map shows no fault in it.
- **E3d:** one move of 3 tiles took the soldier round the mitred corner into the second leg, to (433, 1391). A way
  round outside would be more than 20 tiles. The roof hides the drawn path from above. The move's range border, shot
  with the meshes hidden, follows the L's inside.
- **E3e:** high cover beside both legs' walls: value 50 at (432, 1296), flags 4, and at (240, 1008), flags 2.
- **Looks:**
  - The camera can't get inside, and the inside seen through the open ends is dark.
  - From outside, the inside of the L shades smoothly across the mitre.
  - The outer roof shows a change of tone along the mitre's line. That is what a mitre does; the fillet corners added
    since (made-shells branch) round such a corner instead.

### The made ground (S6)

- **E10:**
  - The ramp was walked from its foot to the landing ("moved 5 tiles", z 95), then from the landing to the top (z 131).
    The path ran up the ramp.
  - The top was stood on at its middle and its east and west edges.
  - A soldier climbed onto the one-level top from its north foot ("moved 2 tiles"), as F-301 says the game allows.
  - Cover:
    - beside the rock on the top: 30;
    - on the sloped ramp tile (-1681, 1103), standing at z 89.7: none (F-81).
  - Looks: rock on the face, grass on the top, an uneven border.
- **E11:**
  - Soldiers climbed both one-level squares (the one record and the top-and-face pair) to z 131.
  - Neither two-level square gave a path ("did not move").
  - The cursor on a two-level square gave only its top (192), never a floor at 128 inside.
  - Alien jumps: unclear. A dropped Thin Man only went on overwatch, and a dropped Chryssalid did not move in two
    alien turns.
- **E12:**
  - Grass on level ground and rock on steep faces, with an uneven border.
  - The River plateau's tops and faces drew in two colours, as its game piece's do.
  - The tones matched the game's pieces beside them.
- **E13:**
  - Every top tile was offered and flat: the soldier stood at z 131.15 on the depth 6, 12 and 24 tops, inner and
    edge, and on the depth 3 top's inner tile.
  - Cover 30 was kept at the feet.
  - No float over or sinking into the drawn top showed, though the depth 24 top is plainly hummocky.
  - The depth 3 top's edge and foot were not read: the aim failed four times.

### The corner block (S8)

- **Door:**
  - A soldier walked in by the door ("moved 1 tiles").
  - From inside, the paths to tiles outside on either side went out through the door, not through the walls.
- **Stair and upper floor:**
  - Up the stair to the landing (z 259), then along the upper floor to the curved corner's tile (-1105, -1009).
  - The tile right in the corner, (-1009, -1105), has no building floor at either storey: the cursor falls to the
    street. Offline check F5 listed it as to judge.
- **Ladder:** up to the roof (z 451), past the cornice.
- **Cutaway:**
  - with the cursor on storey one, only that storey's walls and floor showed;
  - with the cursor upstairs, the upper walls and lamps showed, and the roof and cornice were hidden.
- **Cover:**
  - high (50) at the parapet on the roof, and at the pier tile, inside and out;
  - none at the window tiles, inside or out. A soldier also walked out through the storefront glass in one move.

  The storefront's windows are the game's own window pieces, copied in, so this is what they do in the game.
- **Sight:** through a storefront pane, the shot view targeted a Sectoid dropped inside, at 100 % to hit. The game
  labelled it squadsight, with the fog lifted and with it back, so whether that is the soldier's own sight is not
  known.
- **Looks:**
  - The arc shades smoothly, without facets even close up.
  - The cornice runs round it unbroken, with no lip at the wall top.
  - The brick and storefront are close to the Bar copy's; the made brick is a little warmer.
  - The made roof draws as a dark grey-olive slab roof, darker than the Bar's light gravel but not black. The second
    pair of eyes' only flag on the block (a near-black roof) is a look to choose, not a fault.
  - The lamps at the roof line and over the front windows are lit.

## What it means

- **F-313 is fixed:** a made vault whose collision keeps out of the standing box can be entered and stood in, and
  check F5 asks the rule of every build.
- **Made ground plays as the game's ground does.**
  - A one-level top is climbed onto, a two-level one is not, and a ramp leads up.
  - Rough tops stay level underfoot, cover is kept, and paint by slope reads as the game's own pieces do.
- **A building made with the shape tools works in the game.** Its door, stair, ladder, cutaway and cover all behave,
  and it looks of a piece with the game's own.
- **Left open:**
  - whether a jumping alien takes a two-level made top (E11);
  - the depth 3 top's edge (E13);
  - the corner block's roof look against the Bar's.
- **The run itself:** a session's `--timeout` counts the whole run, so 3400 s was too short for a full map's checks
  (E13 was played again in a session of 7000 s).
