### Shape checks: floors a made piece takes away, by the game's own rule

EXP-112's tall vault drew about 186 over its tiles' middles, yet the game gave its inside no floor (F-313). The
standing-room step takes a tile's floor when its collision fills the tile over it at the middle. The vault's chord
pieces did that next to its walls. The built map's stored tiles already said so, but check F5 looked only at tiles
that had a floor and found nothing.

- F5 now asks the game's rule of a built map ([belong.py](../../tools/shapes/belong.py) `lost_floors`, on
  `tile_build.find_floor`, `standing_room`'s box and the map's stored flags). A tile under a made piece that an
  engine line finds a floor on is reported when the map leaves it without one because that piece fills the tile over
  it. It must be none where the piece's drawing stands 150 or more over the tile.
- The finding's words name the box: 40 wide round the middle, 124 to 156 over the level's base.
- Checked: a test on a made-up grid and world (`test_belong.LostFloors`). Run on EXP-112's build, F5 now finds the
  vault's 24 tiles, and one tile under the E2 probe's hull that is drawn nowhere.
- Recorded in [the findings register](../../research/findings-register.md): F-313. F-312 is answered: the game's own
  dome laps over its side shell the same way.
