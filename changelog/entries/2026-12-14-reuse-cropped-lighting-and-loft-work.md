### Reuse repeated texture crops and loft measurements

[Lighting copies](../../tools/bake/lightmap_textures.py) can reuse the mip pixels of a small repeated crop while
still receiving independent exports. [Loft checks](../../tools/bake/made_shell_loft.py) measure a curve's
deviation once for both tolerances. [Shape assembly](../../tools/bake/frac_walls.py) uses the
[checked shell](../../tools/bake/made_shell.py) and the [package writer](../../tools/upk/package_grow.py)
indexes exact names by first appearance.

Checked 229 selected bake and 18 package tests, including [independent crop exports](../../tools/bake/tests/test_lighting_size.py).
The changed shape code invalidates older derived shape entries on first use. No game test. Agents and the editor
use the existing quick and baked build commands. There is no new option to discover.
