### Protect original ladder descents after broad tile rebuilds

The [native writer](../../tools/bake/native_copy.py) checks [final queue order](../../tools/bake/ladder_rebuild.py)
using the [ladder endpoints](../../tools/bake/tile_links.py). It can advance a top already queued
with its foot. The trial must preserve the world data, the queued set and unrelated order.

[Agent guidance](../../tools/mapmaking/skill/references/buildings.md) covers
`mapmaker check build <key> --only ladders start`. Ran the [writer tests](../../tools/bake/tests/test_native_copy.py),
compiler flags, skill texts and independent build checks. Updated the Bar assembly check to account
for one verified extra volume. All six edited Wildfire packages retained 19 predicted descents.
[KB-105](../../KNOWN-BUGS.md) stays open for top-only queues and battle verification.
See [F-1041](../../research/findings-register.md#toolchain) for separate stored-link risks.
