### F-294 and KB-54 corrected: the made floor that broke is a masonry one, hit by a rocket from below

The report behind F-294 named the floor afterwards: a rocket fired up from the main office block's ground floor broke
the made floor over it. That floor is Core 512 SFloor B (masonry toughness, the keep-whole setting on), not the wood
second floor the first write-up blamed. So F-294 and KB-54 now say the cause is not known. A rocket does the same 35
world damage as a grenade (`XGTacticalGameCore.CalcEnvironmentalDamage`), and a grenade on top of such a floor broke
nothing in EXP-83. The fix to make is unchanged: made floors and roofs that hold in battle by default, with a game
check first; a plan (kept private) adds posts at made walls' joints, modelled on the game's column cores (about 60
units square, the column's full height, saved not destroyable).

Changed: [the findings register](../../research/findings-register.md) (F-294, its line under Open now) and
[KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-54: no workaround in the editor yet). Nothing in the tools changed.

Checked: the built map's two first-floor slabs (their setting and toughness), the decompiled environment-damage code,
EW's weapon config, and the core fragments of three column meshes (their size from their triangles). Repo suite.
