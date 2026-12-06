### Shape checks: F5 leaves out a tile that lies inside a wall or a solid

F5 lists the tiles under a made piece whose floor the game takes because the piece's collision fills the tile over it
at its middle (F-313's standing box), as must be none where the piece's drawing stands 150 or more over them (a vault's
chord coming lower than its arch). It counted the tiles whose middle lies inside a thick wall or a solid as well: the
ray up from such a tile meets the wall's own top 178 or more over it, so a curved hull's walls (a tile middle falls in
their thickness every few tiles along them) and the solid tips beyond its sealed halls read as traps, 8 tiles each,
and a tile one unit off a plumb inner face as one more. Such a tile loses its floor by the standing-room step's first
rule, the tile itself filled whole, not by the box over it.

- `lost_floors` leaves out a tile whose own flags say it is filled whole (occupied, not partly, and no ramp)
  ([belong.py](../../tools/shapes/belong.py)). A tile under a slab in its standing box, itself clear, is still found.
- Checked: `test_belong.LostFloors.test_a_tile_inside_a_wall_is_no_lost_floor` (it fails with the change taken out);
  the crescent UFO's hull: F5's must-be-none findings went from 3 (all tiles inside its walls and tips) to none; the
  shapes suite.
- Found building the crescent UFO's hull (its plan's stage U1).
