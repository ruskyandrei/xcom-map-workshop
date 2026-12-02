### Long War v3's flank checks and tall sight-blockers registered (F-293)

From a report of stutter on every move order on a generated farm map (a crash site, LWR v3 beta 21): the game's log
read, the mission reproduced from its save in the LWR v3 lab copy, the game thread sampled, and the built map measured
in eight variants. The time goes into Long War v3's flank sync, which repeats line-check sight tests for every enemy
pair when the squad has a squadsight soldier; the map's 44 tall hay bales, scattered in open fields, more than doubled
that cost by blocking long sight lines. Giving the bales the engine's simple box collision for line checks changed
nothing, so the editor has nothing to switch.

Written up in the [findings register](../../research/findings-register.md) as F-293, in a new section (Performance in
the game), with the census of the game's meshes that line checks meet by their triangles (33 of 5,299). No known-bug
entry: the editor and its builds do nothing wrong. Nothing in the tools changed.

Checked: LWR's own timing lines in the game's logs of 23 missions; the variants each loaded from the same save and
played with the same moves, in thirteen sessions in all. Repo suite.
