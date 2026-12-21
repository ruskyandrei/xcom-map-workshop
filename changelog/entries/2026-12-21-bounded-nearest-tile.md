### Skip tiles that cannot improve an unreachable-area diagnostic

[The shared search](../../tools/shapes/build_tiles.py) bounds the targets of a room,
route or storey with six coordinates. A reached tile can be skipped when even that
box is too far away to improve the answer. The exact distance and first tile on
ties are unchanged. Small target groups and one-shot iterators keep the original
scan. Scattered targets can still require the full comparison.

The [agent guide](../../tools/mapmaking/skill/SKILL.md) still points to
[`mapmaker check build`](../../tools/mapmaking/build_checks.py) and
[`mapmaker check play`](../../tools/mapmaking/play_checks_map.py). Both checks gave
identical findings and coverage across seven cases on a scratch Bar build. With
links across the largest storey's boundary removed in memory, the build check made
six searches and the room plus two-way route made three. Landing alone made none.
Medians of five warm checks after loading the package were as follows.

| Check | Search time before and after | Total check time before and after |
| --- | --- | --- |
| Build, original links | 10.7 to 1.9 ms | 104.3 to 90.3 ms |
| Build, sealed storey | 65.3 to 3.6 ms | 165.9 to 111.6 ms |
| Play, sealed room and return route | 112.3 to 9.0 ms | 124.3 to 20.6 ms |

The [regression tests](../../tools/mapmaking/tests/test_build_checks.py) cover order,
holes, vertical distances, single-pass targets and work avoided. A separate comparison
matched 5,012 inputs including 2,317 ties. The targeted checks passed 93 map-making
and 41 tile-rule tests. One pre-release workspace and quick-build check was skipped.
