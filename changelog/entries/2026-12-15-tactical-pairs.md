### Predict directional cover, sight and native flanks

[Pair queries](../../tools/bake/tile_pair.py) use the existing tile walk, both units' stored sides and
[separate flank geometry](../../tools/bake/tile_flank.py). Use [mapmaker tactical pair](../../tools/mapmaking/tactical_commands.py)
or optional pairs assertions in [check play](../../tools/mapmaking/play_checks_map.py). See the [corner example](../../tools/mapmaking/skill/references/cover-audit.md).
Checked synthetic boundaries and 84 ordered sight cases on each of two quick builds, with 34 clear
bridge and 28 clear channel cases. Native flank predictions do not establish LWR's cached flanker list.
Diagonal peek masks and special units remain unresolved.
