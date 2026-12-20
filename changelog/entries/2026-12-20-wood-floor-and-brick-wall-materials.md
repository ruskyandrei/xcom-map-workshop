### Distinguish charred wood on made floors from broken stripes on made walls

Recorded KB-107 and KB-108 in [Known bugs](../../KNOWN-BUGS.md) and the
[rendering findings](../../research/findings-register.md#rendering). Agents can find both
checks in the shipped [building guide](../../tools/mapmaking/skill/references/buildings.md#wall-faces-and-materials).
Only guidance changed. Commands and rendering are unchanged.

Compared the [preview](../../tools/viewer/generated.py) and [Build paint transfer](../../tools/bake/frac_walls.py)
for two balcony looks, two slab sizes and two seeds. Checked [wall UVs](../../tools/bake/frac_wall.py)
against the exported brick shader and texture. Ran the repository and skill text checks.
The reported wood look is unknown. No battle check.
