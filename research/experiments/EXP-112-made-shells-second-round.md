# EXP-112: the made shells plan's second round in the game (E1, E3, E7 again; E5, E5b, E6)

Date: 4 December 2026. Status: **played**. Played unattended by the game-test skill in the LWR 2.x lab copy (`--game
lab`), on two baked prefab test builds and the game's own small scout map. Out folders: `<lab>\hidden-runs\exp112-s3b`
(first map), `<lab>\hidden-runs\exp112-s5` (second map) and `<lab>\hidden-runs\exp112-ref` (the game's own dome).

| | |
|---|---|
| E1b (the join) | a ledge, the same kind as the game's own dome shows (F-312 answered) |
| E1c (shading along the path) | passed |
| E1d (the sheet's underside) | passed |
| E3a, E3b (the deck, the bare top) | passed |
| E3c to E3e (inside the tall vault) | failed: the inside has no floor (F-313) |
| E7 (the banded ring) | passed |
| E5 (a see-through field) | sight, walking, a shot and cover passed; looks unclear |
| E5b (a made wall with a door) | passed |
| E6 (a glowing band) | passed |

Findings: F-313; F-312 answered.

## The question

Round one (EXP-111) left these open:
- E1: a lip where the made roof meets the side shell, and flat facets along its path.
- E3: a vault too low to enter.
- E7: moiré on the ring.

The fixes since then:
- path points smooth by their turn (F-309);
- the roof as an open sheet drawn on both sides;
- a vault with legs 96 and its crown at 200;
- a banded ring.

Stage S5 added see-through skins, openings with reveals and glowing bands, which only the game can judge.

## The maps

Prefab tests on a test server's scratch store, built from private generators (not in the repository), each on the
blank stage.

**First map: S3b.** A copy of the small scout's side shell with:
- the made roof as an open sheet;
- the E2 probe;
- the S0 vault (crown 224);
- the E3 L vault (legs 96, crown 200, 12 tiles with a mitred corner) with a deck plate at 200 to 208 over its first
  leg's open end;
- the E7 ring (radius 700, three meshes, its half-round profile in 300 banded stretches).

**Second map: S5.**
- Two field plates in frames, both with the small scout's field material, seeThrough 'field': A with collision
  'shell', B with 'none'.
- A copy of the game's field.
- A made wall with a door opening, its reveals lined.
- An L wall with a glowing band, and a drum with a glowing ring.
- A copy of the game's wall with a lit strip.

**Reference: LSmallScout_River**, the game's own map. Its side shell (`XComDestructibleActor_15`) and dome
(`XComLevelActor_90`) stand where the first map's shell copy and made roof stand, offset by (832, -480, -11.5). Each
E1 view was taken again at the same offset.

## What was seen

**E1b, the join.**
- The sheet's lower edge still stands off the shell's skin along the whole join, with a dark strip under it. In
  round one's framings, it is the same place and about the same size. Over the turn it reaches past the shell's
  outline as a free flap. No sky shows through.
- The game's own dome does the same in the same views. It laps over the skin with a lip and an edge proud of it, with
  a dark strip under it, and its plates' rims reach past the shell's outline over the turn. Its rim is a little
  thicker and rounded.
- A crease runs along both the made sheet and the game's dome, parallel to the edge.
- The join is the game's own kind.

**E1c, E1d.** The band shades smoothly along the path. The highlight is a soft spot where round one lit one whole facet
among dark ones. Its tone is close to the shell's, a little darker. The underside is drawn from inside, near black.
The texture still runs in long streaks along the band, coarser than the shell's swirls beside it.

**E3.**
- A soldier was put on the deck and stood there (z 275). The bare vault top over the inside row is offered by the
  cursor at storey 2 (z 199, no path); the top over its middle is not.
- The inside could not be entered:
  - the cursor at the bottom stop picked the deck over the open end;
  - past the deck, the ground inside was given no path, and no move was made into it;
  - a soldier put on an inside tile by the console was moved out past the wall, in both legs.
- So E3d (round the corner) and E3e (cover inside) could not be done.
- Offline, the built map's stored tiles leave those 24 tiles without a floor. The Build's own emulation of the
  standing-room step agrees: the arch's collision pieces next to the walls fill the tile over each at its middle
  (F-313). The S0 vault on the same map keeps its floors.

**E7.**
- The ring is drawn whole, even all round.
- At the closing point and at 120 and 240 degrees, no seam, crack or step in light shows.
- Round one's moiré is gone. The band shows the hull's panel-and-light trim at a normal size.

**E5.**
- Both fields are drawn from both sides and seen through: a soldier and a Sectoid show behind them. They carry the
  field's streaks and colour family, with a blue glow at one post.
- A shot through each hits at 100 % with no cover shield, and goes through (hit, 10 damage).
- A soldier walks through both. The path line crosses field A's lintel square on: its collision 'shell' stops no one,
  since its walking flag is off.
- No tile in front of or behind the fields reads cover from the field. One tile beside A's west post reads 50,
  which is the post's.
- Looks:
  - The made fields are much brighter and whiter than the copy of the game's field beside them, which draws faint.
  - On its own map the game's field draws bright blue, with its hexagon cells.
  - So the faint copy says little. Whether the made field draws as the game's field in use does is still to see, in
    the small scout's own doorway (the Claw's bow, stage S8).
- The cursor test could not be done: the tool aims straight down, never through a field at a slant.

**E5b.**
- A soldier walks through the door.
- Ordered to the tile behind the wall beside it, he goes along the wall to the door and round.
- Cover reads 50 beside the wall on both sides, none in the doorway.
- The jambs' reveals close the wall's thickness from both sides with no slit.

**E6.**
- The L wall's band and the drum's ring glow the same orange as the game wall's strip, round the mitred corner
  unbroken.
- The glow comes in dashes with dark gaps, as the game wall's own strip does.
- The made band is wider, its bloom stronger.

## What follows

- F-312 is answered: nothing to fix at the join.
- F-313: check F5 now asks the game's standing-room rule of a built map. The E3 vault is made again with its
  collision clear of the standing box, and E3c to E3e are played again.
- E5's looks are judged again in the Claw's bow, beside the game's field in use.
