### Shape checks: texture and light (made shells, stage S7, T1 to T5 and L1 to L4)

The agent's shape checks gain the made shells plan's texture and light checks, in
[texture_checks.py](../../tools/shapes/texture_checks.py), run from [check.py](../../tools/shapes/check.py) with the
others (`--only T1 ... L4`; `--bands` a band catalogue for T3, `--quick` to leave L3 out). Each looks at the made
pieces of the checked building or prefab and sets them against the game's own pieces in the same map:

- T1, texture stretch: each made triangle's texture repeats a unit along u and along v, and how much more one way
  than the other, against the same material on the game's pieces (their area-weighted middle).
- T2, density across a seam: texels a unit (repeats times the material's colour texture size, found as the page
  finds it) on either side of each place a made piece comes within 16 of another.
- T3, bands: a made triangle of a band sheet whose texture runs over a band line.
- T4, the texture running on: at each corner two made faces share (same material, near the same normal), the same
  texture place or whole repeats apart; jumps measured in world units on the face.
- T5, repetition: a made face more than 8 repeats long with nothing within 32 of it.
- L1, lightmap charts: a texel inside two charts or a corner outside the rectangle (must be none); a texel the game's
  filter reads at a quarter or more for two charts (light bleeds across).
- L2, lightmap texels a unit: against the game's pieces' middle 80 per cent, how evenly a piece's charts take them,
  and its share of the map's texels.
- L3, on a baked build: brightness on either side of a seam with a game piece, from the stored texels as the game
  reads them (EXP-17's colour times summed directional values).
- L4, sun inside: rays toward each enabled dominant light from room floors and from made faces that look into a
  room.

[geometry.py](../../tools/shapes/geometry.py)'s Scene keeps each triangle's drawn component, which L1 and L3 need.
[check.py](../../tools/shapes/check.py)'s `TriangleGrid` takes a region, so a sky dome's or a ground plate's huge
triangles fill only the cells near what is asked about. Without the region, the first run on a prefab test did not
finish in ten minutes; with it, each check takes under half a second.

Checked by new tests on made-up scenes ([test_texture_checks.py](../../tools/shapes/tests/test_texture_checks.py)):
known stretch, density and band crossings, a quarter-repeat jump and a whole-repeat one, a crease, a bare strip and
a rib breaking it, overlapping, too-close and well-spaced charts. Also run on the S3 specimens' baked prefab test.
There they found the ring's crushed texture: its profile's stretches without a band repeat every unit, which shows
in the game as moiré. They also found its lightmap squeezed to 1 by 64 texels (F-310), and texture jumps where the
closed ring meets itself. Shapes and repo suites run.

Known gaps:
- T3 waits for the band catalogue (stage S4).
- L3 reads a texel without filtering.
- L4 is geometric: it does not read the shadow maps.
