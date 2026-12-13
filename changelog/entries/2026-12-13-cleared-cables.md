### Clear overhead wires with the poles

Clearing pieces on Trainyard could leave power lines hanging across a rebuilt map. [The Build](../../tools/bake/native_copy.py)
now clears the wires and their end points. Keeping outside scenery preserves wires that stay entirely outside
the play area. Clearing lights or effects alone leaves the wires in place.

[Tests](../../tools/bake/tests/test_clear_level.py) cover whole and partial clears and a wire crossing a strip
with its centre and both ends outside. [The game check](../../research/experiments/EXP-144-cleared-cables.md)
compares the actor lists and the view of the entrance before and after the fix.
