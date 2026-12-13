### Two map-pack reports traced to the Build: a bomb mission with no landing, an intro map's aliens in the air (KB-72, KB-73)

Two players' reports on a community map pack built with 0.9.2, played on Long War Rebalance v3.00.00, were read
offline and played in six hidden sessions on the LWR v3 lab copy
([EXP-142](../../research/experiments/EXP-142-pack-landings-and-air-spawns.md)). Both are the editor's, not the new
Long War's (its landing mutator changed only for Hold the Line, its location search not at all). Nothing is fixed
yet; both go into [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

- **KB-72, F-383:** a Slaughterhouse variant that adds a data recovery and keeps its council bomb started the bomb's
  squad on one tile inside the slaughterhouse. The Build tags the map's own landing `deleteme` for the EXALT level
  to remove ([stream_edits.py](../../tools/editor/stream_edits.py) `donors`), and the bomb's level removes
  `deleteme` as it loads too, as do 19 more mission levels of the install. The finding lists them and a fix to make
  (a tag only the EXALT levels remove, `FogPod`).
- **KB-73, F-384:** on an intro variant (Act1_IntroLevel grown to 62 by 35 tiles) every alien, Meld canister, the
  bomb and its nodes started in the air. The Build's start tiles ([start_tiles.py](../../tools/bake/start_tiles.py))
  wrote 24,692 of its 26,040 tiles occupied with no floor: the tile model
  ([tile_world.py](../../tools/bake/tile_world.py)) counts the map's sky dome, which keeps Blocks walking on, as a
  piece filling the whole map. Long War places pods, Meld and the bomb before the battle's rebuild, finds no floor
  and falls back to the middle of each area. The stock map and a project that only grows it place everything on
  floors.

Checked: the hidden sessions' logs and shots (EXP-142), the built maps' tile flags read offline, a quick Build of the
intro project on main (the same 24,692 tiles), and the install's mission levels read for their removals. The repo
suite.
