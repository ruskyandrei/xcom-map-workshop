### Share tile flags and ordered route checks

[Build](../../tools/mapmaking/build_checks.py) and [play](../../tools/mapmaking/play_checks_map.py)
now use [build_tiles](../../tools/shapes/build_tiles.py) to walk links and find the nearest
reached tile. The callers still choose their own links and direction.
[Link generation](../../tools/bake/tile_links.py) and [cover](../../tools/mapmaking/cover_checks.py)
take their floor bits from [tile_rule](../../tools/bake/tile_rule.py).
Play uses the existing full-occupancy and destination checks.

The move check matched the Build walk and Play distance function. The latter adds only
a docstring to the former Build version. [Regression cases](../../tools/mapmaking/tests/test_build_checks.py)
cover the 16 combinations of floor, ramp and occupancy, empty sets, ties and predecessor
order. The `mapmaker check build`, `check play` and `check cover` paths keep their
commands and reporting. Of 90 selected map-making tests, 89 passed and one pre-release
quick Build was skipped. All 41 selected bake tests passed. Command help opened and
the agent API listing was unchanged.
