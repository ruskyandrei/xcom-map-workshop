# EXP-111: the made shells plan's first specimens in the game (E1, E2, E3, E4, E7a)

Date: 4 December 2026. Status: **played**. Played unattended by the game-test skill in the LWR 2.x lab copy (`--game
lab`, no aliens), on two prefab test builds, both baked. Out folders: `<lab>\hidden-runs\s0-made-shells-3` (first
map) and `<lab>\hidden-runs\s3-made-shells` (second map). Results:

| | |
|---|---|
| E1 (the join) | drawn and textured; a lip at the join; flat facets along the path |
| E2 (collision against drawing) | passed |
| E3 (an L vault with a deck) | the deck passed; the inside was too low to enter |
| E4 (a vault in a hall of two floors) | passed |
| E7a (a shape made as three meshes) | passed |

Findings: F-307 to F-312.

## The question

The made shells plan (stage S0, then S3) builds new shapes from numbers as plain meshes on a copy of a game piece.
Offline, the record's check, the builder, the Build's read-back and the shape checks all say what was meant. Only the
game can show:

- E1: does a made roof carried on from the small scout's side shell draw, meet the shell with no step, shade
  smoothly and light like it?
- E2: which does the battle meet: what is drawn, or the collision pieces?
- E3: does a deck on a made vault give the cursor and soldiers a storey while the bare vault top gives none, and
  can the vault's inside be walked?
- E4: does a vault's arch, listed on a building's upper floor alone, hide with that floor while its legs stay?
- E7a: does a shape too large for one mesh, shared out between three, draw with no seam, and what does it cost to
  load?

## The maps

Prefab tests on a test server's scratch store, built from private generators (not in the repository), each on the
blank stage (CB2_MP_Blank, its ground hidden).

**First map: the S0 join.** A copy of the small scout's side shell (`SSWingStructRev`), with:
- a made roof along its rim, three skins, a closed band 12 thick;
- the probe: a drawn panel with no collision, and a box of collision with nothing drawn but a mark on the ground;
- a vault with crown 224.

**Second map: the S3 specimens.** The S0 pieces again, and:
- E3, a vault 12 tiles long with a mitred corner (legs 24, crown 128), with a deck plate (its floor on) over its
  first 4 tiles;
- E4, a vault 4 tiles long in two records, legs to 80 and arch from 80 to 184, inside a building of two floors
  (boxes 0 to 96 and 96 to 288), with its own cursor floors;
- E7, a ring of radius 700 with a half-round profile of 300 stretches, made as three meshes.

## What was seen

**Start.** A prefab test map never logs the intro's end (it has no dropship intro), so the runs wait for "Mission
Started" instead.

**E1, first map: failed as built.** Every made shape was hidden: its actor kept the hidden donor's flag (F-307,
fixed).

**E2, first map: passed.** The battle meets the collision pieces, not the drawn triangles (F-308):
- The panel with no collision was walked through with no cover, and an alien behind it was shot at 100 per cent.
- The box of collision was walked round and gave cover 50, and an alien behind it was not offered as a target.
- The vault was walked into by its open end, the path out went round by that end, and there was cover 50 inside.

**Second map.** Every made shape's actor read shown, and drew.

**E1a: passed.** The roof is drawn whole and textured on the shell's top. Its texture is coarser and streaked
along the band; the texture checks put its density across the band at about a third of the game's.

**E1b: failed.** Along the join the roof's lower edge stands out as a lip, its thickness showing, and over the turn
it overhangs. No gap was seen (F-312).

**E1c: failed.** The band is lit in hard facets along its path (F-309, fixed). Shadows could not be judged: the
stage draws no ground.

**E1d: passed.** The underside is drawn, near black like the shell's own inside.

**E2 again: passed.** The panel, drawn now, was still walked straight through.

**E3a: passed.** The deck's storey is offered at its top (136 over the ground), and a soldier stands on it.

**E3b: passed.** The bare vault top past the deck offers no floor. The one exception is a cursor place right beside
the deck's end, 120 up.

**E3c: failed.** The inside could not be entered: the arch stands about 116 over its tiles' middles, under the 150 a
soldier needs (F-311). Walking round the corner was not tried.

**E3d: passed.** The mitre is a hard crease, and each leg shades smoothly across the arch. The second leg's texture
looked drawn out into streaks: it was seen along its length, and both legs measure the same density.

**E4: passed.** With the wheel at its bottom stop, the arch was cut away over the hall and the legs stayed; at the
upper stop the arch was drawn. With the cursor outside the hall at the bottom stop, the arch stayed hidden. That is
the game's own rule, not a fault: with the mouse at the bottom stop, every building shows its first floor alone,
wherever the cursor is ([building-cutaway.md](../native/building-cutaway.md)). No soldier could stand inside, for
E3c's reason.

**E7a: passed.** The ring is drawn whole, with no seam, crack or step in light, in a wide shot and at six places 60
degrees apart. It shows a fine line pattern all round: its profile's stretches carry no band, so its texture
repeats every unit up the profile (the specimen's fault; the texture checks' T1 names it). Load time by the game's
own log clock, from bringing the world up to "Mission Started": 2.66 seconds on the first map, 2.64 on the second.

## What follows

- Made again and played again:
  - E1, once the roof is carried on from the shell's own edge (stage S4) and its path shades smoothly (F-309's fix);
  - E3, with a vault 150 clear inside;
  - E7, with its profile banded.
- The texture and light checks (stage S7) were run on the second map's build:
  - T1 and T5 found the crushed textures;
  - L2 found the squeezed lightmaps (F-310);
  - G4 measured E1's lip as a step of 7.
