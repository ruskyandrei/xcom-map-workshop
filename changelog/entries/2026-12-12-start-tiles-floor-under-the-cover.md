### The Build's start tiles keep the cover of tiles whose floor's box holds their centre (KB-71 fixed)

A Build that deleted `patch_policestation`'s low cover block over the flipped sedan wrote eight road tiles round the
sedan with no cover, where the battle gives it (KNOWN-BUGS.md KB-71, F-377). The sedan was never the cause. The
cover rule's step 6 looks for the floor under the cover location with a line from the tile's centre height down;
on URB_PoliceStation the road's collision is one box element 21 deep and the tile centres stand 17 under its top, so
the line starts inside the road. The tile build let a line pass through a box element it starts in (F-152's reading,
right for the floor search), found no floor and gave the tile no cover. The game meets the road at the line's start:
the bake has the cover there, its location at the tile's centre height.

- [tile_rule.py](../../tools/bake/tile_rule.py): step 6's line meets a box element it starts inside
  (`FLOOR_UNDER_BOX`); [tile_world.py](../../tools/bake/tile_world.py)'s `trace` and `_line` take `inside_box` for it.
  The floor search is as it was.
- Every user of the cover rule follows: the Build's start tiles near a change ([start_tiles.py](../../tools/bake/start_tiles.py)),
  the tiles written whole for diagonal marks (`diagonal_keep`, `mark_walls`), and the made shapes' play checks. On
  the city maps their tiles near a change kept the cover the bake gives (URB_LiquorStore, the Commercial Alley and
  Street maps, URB_PoliceStation most of all).
- KB-71 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); the finding is F-382, F-377's and F-152's lines and
  [cover-build.md](../../research/native/cover-build.md)'s step 6 say it.

Checked: [floor-under-check.py](../../research/evidence/floor-under-check.py) over every candidate tile of the LWR v3
lab copy's base maps, the bake's own flags and floors as the inputs (its record
[floor-under-check-2026-12-12.json](../../research/evidence/floor-under-check-2026-12-12.json)): 91 maps, 295,132
tiles; 915 more have the bake's straight cover flags bit for bit and 1,060 more its location too, and no tile that
had them lost them; six maps were not read (five passed the check's memory limit, Command1 has no level volume).
New tests: test_tile_rule.py `FloorUnderTheLocation` (2) and a line in `Sweeps` (1), test_start_tiles.py
`PoliceStationRoad` (the eight road tiles are not rewritten, as baked); they fail with the old rule (9 failures) and
pass with the new. The bake tests that reach the cover rule (test_tile_rule, test_start_tiles, test_native_copy,
test_hidden_ladders, test_made_shell_ground), the shapes suite and the repo suite.

Known gaps: the exe was not read, so why the floor search's line passes through such a box on most maps while this
one meets it is not known. No game run: the bake is the game's own answer for these tiles, and EXP-137 already
played the police station's road with its cover.
