### Tested terrain painting in battle and measured the cost of dense ground

Recorded the [native road](../../research/experiments/EXP-215-native-ground-track.md),
[starter ground and shadow](../../research/experiments/EXP-216-starter-ground-colours.md),
[tiled pictures and normals](../../research/experiments/EXP-217-tiled-ground-layers.md),
[compressed page joins](../../research/experiments/EXP-218-baked-ground-pages.md),
[breakable floors after reload](../../research/experiments/EXP-219-wear-on-breakable-floors.md)
and [large-map comparisons](../../research/experiments/EXP-220-terrain-costs.md) in
[F-1006 through F-1014](../../research/findings-register.md). Updated the private implementation
plan to start with native strokes, compact geometry and separate tests for each receiver.

Added [KB-208 and KB-209](../../KNOWN-BUGS.md) for starter lighting and stored routes. Extended
KB-76 after both plain and painted 128 × 128 maps failed at nine levels and ran at eight.
Checked package readback, movement, lab battles, browser comparisons, ground and slab tests,
preview tests, document links, ledger and repository checks.

These were private trials on LWR. The controls, editing workflow, other material variants and plain
EW remain unverified. No installed code or agent discovery changed. The future editor and
[mapmaker](../../tools/mapmaking/mapmaker.py) will need the same saved-stroke and readback checks.
