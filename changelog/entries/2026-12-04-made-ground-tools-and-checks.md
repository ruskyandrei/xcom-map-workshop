### Made ground: an agent's making tools, the kit's heights and land, checks P8 to P12, and what the specimens corrected

The made shells plan's stage S6, its second part: the tools an agent makes ground with, the game's ground read as
ground, the ground role's play checks, and four fixes found by building the S6 specimens (E10 to E13) in a quick
prefab test and checking them.

- **Making tools** ([land.py](../../tools/shapes/land.py)): `plateau(outline, levels, edge, align)` (a plate top on a
  whole level over the base, kept level as a level area, and a face of a cliff's or a bank's profile swept round it;
  `align='tiles'` moves the outline so foot and crest pass between tile middles and says how far, else the tiles
  whose middles the face takes are listed; moves that would fold the face are evened until they don't, and a face
  that passes through itself at a tight corner is said), `terraces`, `ramp_along(path, width, start, end, landings,
  radius)` (its floor level across, its grade set against the game's ramps, landings level, a turn rounded no more
  than its runs allow, said: grade outside 9.5 to 21 degrees, a width not whole tiles or outside 1.7 to 2.1, sloped
  tiles giving no cover, a sloped stretch longer than a move), `cliff` and `bank` (A7's one-level face: a lip of 3.5 in
  the first 16 units, the 10% to 90% drop in 15, half of it at 0.7 of that, a foot of 6), `mound`, `uneven`, `rough`
  (ROUGH: the game's plateau, mud and blocking pieces' faces; a top at the 96 grain alone), `paint` (a skin painted by
  slope from the layers the paint catalogue says its instance draws, or the fallback, said: a second skin for the
  faces in another colour), `meet` (the foot laid under the map's ground from `heights`, its last ring painted to the
  highest ground there), `dress` (A7's rocks, bushes and trees at foot, face and crest) and `record`.
- **The kit's ground** ([kit_land.py](../../tools/shapes/kit_land.py), beside kit.py and on its readers): `heights`
  (the map's ground under a box, by rays against its collision and its drawn triangles), `level_line` (where its
  levels lie, read from its bottom floors), `measure` and `land` (a piece read as ground: tops and their levels, faces'
  profiles, roughness at the 8, 32 and 96 grains, the longest straight crest and foot, slopes, collision against
  drawn top). A made plateau reads as A7's game pieces do: run 13.5, half the drop at 0.77; rough faces 0.5 and 3.5 at
  the 8 and 32 grains.
- **Checks P8 to P12** ([ground_checks.py](../../tools/shapes/ground_checks.py), run by
  [check.py](../../tools/shapes/check.py) with the rest): levels (also a floor of its own under a top, inside its
  solid), ways up by the game's typed links (a ground with no ramp reached by a climb is to judge, with one it is must
  be none), feet, slopes, and edges (the foot from the shape's numbers, so a rough face leaning out over its foot no
  longer reads as a ledge).
- **Fixes from the specimens:**
  - a ground shape's mesh bounds now take its collision in
    ([made_shell.py](../../tools/bake/made_shell.py) `_covering`): the game's occupancy step passes over a piece whose
    mesh bounds are flat and under 192 half-wide, so a top drawn alone over its solid (a top and its face as two
    records) filled no tile and the tiles under it read floors of their own (P8 found 16 under E11's two-level top);
  - a surface's land collision holds a block with any cell under 45 degrees to the standing limit, measured against
    the block's own top (its corners' upper hull), and makes a single cell too twisted for one piece as two along its
    drawn diagonal ([made_shell_surface.py](../../tools/bake/made_shell_surface.py)): E12's mound stood 9.5 off its
    collision on a 37-degree slope, now 2.7;
  - rough cuts each triangle across its longest edge ([made_shell_rough.py](../../tools/bake/made_shell_rough.py)
    `refine`): a top fanned into long thin triangles came to 9,248 triangles for 4 by 4 tiles, now 5,504 (and with
    the top's one grain, 96, a ninth of that);
  - a ramp's landing ending within a hundredth of the path's end no longer makes two points in one place.
- **Docs:** [ARCHITECTURE.md](../../ARCHITECTURE.md) row, [editor-contracts.md](../../research/editor-contracts.md) (the mesh bounds).

Checked: new tests in [test_land.py](../../tools/shapes/tests/test_land.py) and
[test_ground_checks.py](../../tools/shapes/tests/test_ground_checks.py) (made-up numbers, tiles and links), new bake
tests in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py) (the mesh bounds, a steep
mound's collision, a twisted cell, the triangle count); shapes, repo suites and the made shell bake tests. The S6
specimens built in a quick prefab test with P8 to P12 run on the build: no floor missing or inside a top, no ledge;
what stands is what the game check is to answer (one-level tops climbed onto as the game's are, F-301; E13's tops
12 and 24 deep standing 4.4 and 9.8 off their collision; E10's eight tile middles left on its face after aligning).

Known gaps: P10 and P11 read collision and drawn triangles, so their tests are the specimens' build, not unit tests;
what the game does with a face whose stepping-up is off (E11) is the predictor's guess until the game check; `dress`
gives places and names, not copies.
