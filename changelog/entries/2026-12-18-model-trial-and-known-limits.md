### The two-placement model trial with filled boxes, and two known limits of a model's slots

The asset library's stage L1c, items 11 and 12. A private trial (offline, scratch folders only, no game) imported
the proof's real model under every collision mode and rebuilt the two-placement urban trial map with its import's
default, filled boxes of 24 units, quick and baked; the tiles the Build stored round each placement were read back
and compared with the map's own and with the forecast. Its numbers are in the findings register,
[F-533](../../research/findings-register.md) (with F-530 to F-532's); the built package is kept for a game run.

Two things an editor user sees and this stage leaves are in the known bug register
([KNOWN-BUGS.md](../../KNOWN-BUGS.md)): KB-107, a slot bound to a library material is built with the file's own
(the store checks the reference; the Build has no maker of a library material yet), and KB-108, a cut-out, glass or
double-sided slot is built solid and one-sided (its notes say so).

**For agents.** `mapmaker asset show <id>` gives each slot's notes (`slot-library`, `slot-opaque`, `slot-one-sided`)
and the collision's forecast; `mapmaker check project <key>`'s `models` part warns of a cover gap where a placement
stands.

**Checked** by the trial (above) and the `repo` suite's public check of the documents.

**Gaps.** The game's own tiles beside the two placements are not seen yet (a game run); the forecast sees flat ground
and none of the map's own pieces, so a placement over other pieces is judged in the build.
