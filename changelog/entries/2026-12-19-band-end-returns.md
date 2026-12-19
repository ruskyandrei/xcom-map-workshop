### A band's end returns take the band's mapping

On a made wall whose band (or face surface) names a material with a mapping of its own, a dado fitted once for one, the
16-unit end returns at the wall's two ends were in the band's slot but kept their look's mapping, so at a corner the
pattern stood a few units off the face's (up to 11; the game showed the diamonds lower). The Build now maps them with
the zone that holds their slot ([frac_wall.py](../../tools/bake/frac_wall.py) `mapped_end`, called by
`mapped_faces`): along by how far in from the face a point is, past the end, so the picture goes on round the corner,
and up over the zone's own heights, its foot at the band's foot. An end's other slots, and every end of a wall with no
zone mapped, keep their look's. One rule: the page draws the server's mesh, so the editor shows what the Build makes.

KB-149 is fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-803 and F-811 in the
[findings register](../../research/findings-register.md) say how. Not yet seen in the game.

Checked with the bake suite's `test_made_zones` (`test_a_bands_end_returns_go_with_it`: every end vertex in the band's
slot on the face's v rule, its u meeting the face's at the corner, the ends' other slots and an unmapped wall's ends as
before) and its wall tests.

Agent use: nothing an agent calls changed; a Build, `mapmaker shots` and the editor show the ends mapped.
