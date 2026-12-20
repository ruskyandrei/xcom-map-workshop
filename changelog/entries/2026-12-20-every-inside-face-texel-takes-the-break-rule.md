### Every inside-face texel of a made wall takes the break's light, not only those the buried test counts

Stage D2 of the asset library plan, for KB-158 (a made wall's break showing black cut faces on the closing test map).
The cause, read offline in the build as played: [F-885](../../research/findings-register.md) and
[F-884](../../research/findings-register.md) in the findings register.

- **What was wrong (F-884).** F-831's rule (a fracturing piece's inside faces take the direct light that passes
  through the piece itself, no bounce) reached only the inside-face texels `bounce.buried_texels` counted buried. The
  others (one in ten on the closing test map's walls: at a wall's foot, where a ground or floor runs through it, and
  where another piece meets it) were traced to the sun with their own wall in the way, and read 0.
- **The fix.** [`relight.py`](../../tools/bake/relight.py) `prepare_component` gives every inside-face texel of a piece
  lit from nothing the rule's light (`assemble_component` puts it over the faces' result for those the buried test
  misses; the gather points are unchanged), and [`shadowmaps.py`](../../tools/bake/shadowmaps.py) `inside_samples`
  traces every inside-face sub-sample of the sun's shadow map through the piece. The record's `texels.insideFaces`
  counts every inside-face texel.
- **What is left of KB-158** ([KNOWN-BUGS.md](../../KNOWN-BUGS.md), its cause reworded): by the game's rule a cut face
  turned from the sun takes no light and one with another piece in the sun's way takes none either (a coping laid
  as a made wall of its own shades its wall's cut faces), and the New map has no height fog to lift them (F-887).
- **What changes for a project built before** (a baked build): a made wall's inside-face texels that the buried test
  missed, and the texels within four of them the dilation spreads to; its shadow map of a dominant sun round them.

Checked: [`test_inside_light.py`](../../tools/bake/tests/test_inside_light.py)
`test_an_inside_face_texel_the_buried_test_misses_takes_the_rule_too` (the Bar's open wall and a dark room's wall:
every missed texel's written light is the rule's, worked out in the test; every inside-face sub-sample is in the
shadow map's set; the test fails with the old gate), the other inside-light tests, `run_tests.py bake` (its
[`test_sun_bake.py`](../../tools/bake/tests/test_sun_bake.py) reads a turned sun's shadow maps against the inside
faces' rule now, every inside-face sub-sample traced through its piece as the pass traces it); the closing
test map rebuilt baked in its workspace and read texel by texel (the low wall's 16 missed texels now lit by the rule
where nothing else is in the way). Not seen in the game.

Agent use: no command changes. An agent sees the result in a baked build's relight record (`texels.insideFaces` of
each made wall, in the Build's work folder) and in the game. The map-making skill's
[light page](../../tools/mapmaking/skill/references/light-weather.md) now says the New map's fog is off (and how
`mapmaker settings show` tells it) and that a coping is a wall's own trims rather than a wall laid on it.
