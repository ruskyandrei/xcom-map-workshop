### What a made wall carries of its donor's brick chunks, read from built packages

Before stage M3b changes what a made wall's trims and fragments are, the question its plan put first: does a made wall
keep its donor's `XComFracDecoComponent` (the instanced brick chunks a broken wall shows, F-231), so that a changed
outline or fragment count would leave it pointing at chunks that no longer fit? Read from the baked and quick builds
of EXP-200's trial (19 made walls), their two donors in the install and the classes in the install's script package:
no. The chunks and debris piles are components of the map's level volume that name their wall; the wall names none.
A made wall's actor keeps its donor's chunk and pile meshes and switches, and the `FragmentColumns` the Build writes
from its own mesh; no component on the level volume names a made wall. So nothing about a wall's trims or fragments
can go stale against chunks. Whether the game makes chunks at run time for a wall with no component is not known;
the trial for EXP-203 looks at a made brick wall's broken edge.

- The finding: F-851 in the [findings register](../../research/findings-register.md), under its new section for
  stage M3b.
- Agents: no change of behaviour, so nothing for an agent to find; the register is where a later stage that writes
  chunks for made walls starts.

Checked: read-only scripts over the built packages and the install (kept out of the repository); nothing played.
