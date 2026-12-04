# EXP-118: a building mirrored whole, and fracturing walls sized (the size tool plan's stages M and Z3)

Date: 4 December 2026. Status: **played: passed** ([F-318](../findings-register.md), [F-320](../findings-register.md),
[F-321](../findings-register.md); decision S5). Played unattended in the LWR 2.x lab copy by the game-test skill, named
with `--game lab`, aliens on; out folder `<lab>\hidden-runs\size-m`.

## The question

The Mirror command mirrors each kind its own way:
- pieces by one axis of their size;
- doors and physics assets by place and facing;
- a ladder by place and facing, turned to face the mirrored wall;
- fracturing pieces like pieces (their columns carried as boxes);
- a building's floor boxes across the tile line or tile middle nearest the pivot.

Offline the page, the compiler and the Build's read-back say what was meant. What only the game can say: does a whole
building mirrored that way stand, open, climb, cut away, break and give cover as the game's own? And for S5: does a
fracturing wall sized (its columns stretched with it) draw, cover and break, or should sizing those be left to the
editor's made walls?

## The map

A project made on a test server by the page's own commands (the generator kept in a scratch folder, not committed),
built baked, map `URB_Bar_MMirror`:
- **URB_Bar's bar picked whole**, as a user picks a building outside the Buildings view: the 357 pieces standing in
  its floor boxes (273 destructibles, 36 level pieces, 17 fracturing and 18 decorative fracturing pieces, 7 doors,
  4 physics assets, the 2 ladders beside it) and its 8 floor boxes. Mirrored by the boxes' panel's Mirror X about
  x = -432, a tile middle through the bar's middle. Two of the bar's three fracturing signs stand a few units outside
  the floor boxes; the script's pick, which goes by the boxes, left them out and they stayed as they were.
- **Two copies of the bar's low fracturing wall** (`XComFracLevelActor_0`, 576 long, 66 high) in the car park, one
  1.5 times as long, one 1.5 times as high.

The compile: no errors. The two sized walls are warned off the grid (sized); the mirrored fracturing pieces are not
(the pose rule takes the size: F-321).

## Run 1 (4 December 2026)

1. **The bar seen whole: passed.** Its south face, roof and north wall meet as a building: shop windows, doors, signs,
   awnings, lamps, the parapet and the roof's air units, nothing floating, doubled or black. The sign left out of the
   pick reads the right way round; the mirrored ones read backwards, as a mirror image does.
2. **Walk in through a door: passed.** A soldier walked five tiles straight in through the east door's opening (the
   door `_4`, moved by place and facing), which stood open. From above with him inside, the roof and upper storey
   were cut away and the ground floor shown: the mirrored floor boxes hold.
3. **Climb a mirrored ladder: passed.** The ladder moved from the west wall to (816, 336), turned to face the east
   wall (yaw 32768). A soldier ordered from its foot to the roof storey climbed it and stood on the roof (F-320).
4. **A mirrored fracturing wall breaks where it is hit: passed.** A grenade on the low wall `_0` broke it and the
   tiled wall behind it at the blast, and the rest of `_0` stood. A soldier was ordered through the gap, and the
   wall's own tile was open floor afterwards.
5. **Cover beside a mirrored wall: passed.** Beside the low wall `_24`: low cover (30), as the map's low walls give.
6. **Physics assets: passed.** All four rest at their mirrored places, one 1.5 tiles from a blast left where it lay.
   The decals under each original corpse stayed at the old places, faint figures on the floor (KB-3: a moved piece
   leaves its separate decals). The originals are still objects of the package, listed by `getall`, but out of the
   level's actor list, so never spawned.
7. **The two sized fracturing walls (S5):**
   - a. **Seen at their sizes: passed.** One clearly longer, one visibly higher, lit like the ground round them.
   - b. **Cover.**
     - The taller wall (about 99 high) gave high cover (50) on its west side.
     - The longer wall gave none on its west side, and a soldier put on the next tile stood on its top. The wall, 80
       thick, stands across a tile line, 42 and 38 units into the tiles either side: the cover gap of F-318, met by
       where it stands.
   - c. **A grenade at the longer wall's middle** took out the middle of both walls (the taller one 3.4 tiles away),
     each gap centred on the blast. Stubs were left at both ends with clean faces like the wall's own end profile, in
     breaks about a tile long, and no loose rubble. A soldier was ordered across the gap, and both walls' tiles were
     open ground afterwards. The walls' baked shadows stayed on the ground, as for any broken wall.

## What came of it

- Mirror works on a whole building in the game: pieces, doors, ladders, physics assets, fracturing walls and floor
  boxes.
- **S5: sizing a fracturing wall or floor is kept.** Its columns stretch with it, and it draws, covers and breaks as
  a game wall does. It still builds with the off-grid warning, since what the map saves per tile is carried stretched.
- The cover gap's band starts at 32 units, not 28, and holds for a piece of any width (F-318, compiler `cover_gaps`).
