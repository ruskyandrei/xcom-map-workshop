### Give map and prefab generators one set of local piece records

[Map](../../tools/mapmaking/map_doc.py) and [prefab](../../tools/mapmaking/prefab_doc.py)
generators now use [piece_sources](../../tools/mapmaking/piece_sources.py) for rotated
boxes, cover heights, ground and slab payloads. Each document still assigns its own ids,
position and damage settings. A map still takes the ground shape first and a prefab
still allows turning a slab.

The move check matched both rotation helpers. The [shared cases](../../tools/mapmaking/tests/test_map_doc.py)
cover fractional coordinates and turns, independent holes, matching records and different id
rules. All 179 selected map-making tests passed, including generation, project edits and
skill examples. The installed interface through `mapmaker generate` stays the same.
The complete `mapmaker api --json` listing matched the earlier bytes.
