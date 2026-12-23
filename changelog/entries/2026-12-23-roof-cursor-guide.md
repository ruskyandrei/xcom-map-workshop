### Check mouse picking on walkable roofs

The [map-making guide](../../tools/mapmaking/skill/references/buildings.md#walkable-roofs-the-mouse-skips)
now separates rooftop path checks from cursor selection. A source actor can allow walking while
excluding mouse hits. Agents can trace the slab through `mapmaker inspect <key> --target <target> --json`
and check the actor's roles with `mapmaker scene pieces <map> <mesh> --each --json`. The guide covers the flags change
and a two-storey battle check. No editor control or command changed.

Checked the two inspection commands against a generated building and its source, read the
saved roof flags in the game package and ran the skill text and repository checks. A movement
link alone still cannot prove which surface a click will select.
