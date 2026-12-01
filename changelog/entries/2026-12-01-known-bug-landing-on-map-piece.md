### A landing zone moved onto one of the map's own pieces is registered as unwarned (KB-53, F-291)

Found in a game check of a project on a cleared URB_OfficePaper_EWI that keeps the map's car park and moves the map's
landing into it: three of the six soldiers started on a saloon's roof and in the bed of the map's own pickup, and the
compile report had no `landing-blocked`. The check in [mission_edits.py](../../tools/editor/mission_edits.py)
(`landing_zones`) tests the soldier points against the project's copies only, never the map's own pieces that the
project leaves standing. Nothing is fixed: the bug is entered in [KNOWN-BUGS.md](../../KNOWN-BUGS.md) as KB-53 and in
the [findings register](../../research/findings-register.md) as F-291, with where the six soldiers stand about a
zone's place and the fix to make.

Checked: the soldiers' places read from the game (`getall XGUnit Location`) against the pieces' boxes of the played
project; the same project with those bays cleared reads all six points free. Not played again yet. Repo suite.
