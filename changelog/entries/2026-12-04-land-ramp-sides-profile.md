### Made ground: a ramp's sides take any profile

[land.py](../../tools/shapes/land.py)'s `ramp_along(sides=...)` read only the names 'bank' and 'cliff'. A function of
the depth or a profile given as points was passed over, and the sides came out as the default cliff. S8 met this:
it gave steeper sides with a coarser step, so that its rough unit fits one mesh (the default cut 64,672 corners
and the record was refused). The sides now go through the same `_profile_of` as a plateau's edge.

Checked by [test_land.py](../../tools/shapes/tests/test_land.py): a steep function and a given profile reach less
far than the default and are recorded. Shapes suite run.
