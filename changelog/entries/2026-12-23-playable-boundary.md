### Traced missing red map edges to the battle's tile rebuild

Recorded [EXP-244](../../research/experiments/EXP-244-playable-boundary.md),
[F-1058](../../research/findings-register.md#tiles-cover-and-placement)
and [KB-228](../../KNOWN-BUGS.md#open). Compared the stock and resized
farm packages, the LWR 3 startup queue and a turn-one lab save.
The rebuild removed the border marks from all 294 ground perimeter tiles.
The [tile comparison](../../tools/lab/save_tiles.py) confirmed the floor
remained beside the fence. Checked the records with the repo suite.

The build issue remains open. This is a diagnosis only, so the installed
editor, agent commands and skill guidance are unchanged.
