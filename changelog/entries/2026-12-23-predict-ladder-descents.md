### Show the ladder descent when it replaces a drop

[Tactical Preview](../../tools/shapes/tactical_grid.py), the [map play check](../../tools/mapmaking/play_checks_map.py)
and [building play checks](../../tools/shapes/play_checks.py) now apply the existing
[ladder rule](../../tools/bake/tile_links.py) to the movement links already calculated for each tile.
It replaces the first drop at the ladder top and keeps independent drops. Previously, an extra
drop could win a tie and appear as the route down. Stored links and the package writer are unchanged.

The [map-making skill](../../tools/mapmaking/skill/SKILL.md) and `mapmaker tactical route --help`
describe `--basis predicted`. The [command regression](../../tools/mapmaking/tests/test_build_checks.py)
failed before the fix and now reports the climb while retaining the drop on the other side.
The default and explicit stored routes still read the original links. Targeted movement, ladder
and play checks passed, including the additional pre-release yard build and its play check.

An independent reviewer tried Inspect, the reach overlay and movement on the same built map
before and after the fix. Keyboard and pointer checks kept the same reachable tiles, route cost
and legible markers. The false link warning disappeared and the route used the ladder.
All ten duplicate drops disappeared and all twenty ladder directions remained. A separate
turn-one save from the original layout also had a climb down at each ladder. The
[checklist](../../tools/mapmaking/skill/references/checklist.md) now covers lane widths and
the skill explains how to compare ladder actions. The shared building check is covered by
the regression test. The UI comparison used a map, with no separate prefab session.
