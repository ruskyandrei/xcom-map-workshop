### Carry baked shadows across the corners of starter grass

The [relighter](../../tools/bake/relight.py) used to fill hidden ground independently on each
plane. Fading a prop at a corner exposed an angular break in its shadow. [Starter joins](../../tools/bake/starter_joins.py)
combines real samples in linear light at touching edges of fresh, original grass, fills into
covered areas from the adjacent tops and refreshes the preview. It uses the existing verified
block positions and preserves the ordinary fill away from shared edges.

[Tests](../../tools/bake/tests/test_starter_joins.py) cover four neighbours, fractional offsets,
distinct scales, darkness, gaps and unaffected interior samples. The [release check](../../tools/release/tests/test_release.py)
includes the new module. Use the [ground reference](../../tools/mapmaking/skill/references/ground.md)
and [guide](../../tools/release/guide/guide.html) to check the shadow with a full build. The
same dumpster map retained its world data and all 2,427 destinations with
`mapmaker check build <key> --only start`. The largest measured jump inside the shadow
fell from 60 to under one at the original test point. The hidden game runner repeated the
overhead and oblique views. The shadow under the fading prop joined smoothly with no
duplicate visible on the sampled grass. See the [release draft](../../tools/release/notes/1.0.0.md)
and [architecture notes](../../ARCHITECTURE.md).
A separate reviewer checked the guide at four sizes down to 390 pixels wide, used the nearby
links by mouse and keyboard, and checked picture zoom and Escape. The change is confined to
intact, unassigned LWR starter grass.
