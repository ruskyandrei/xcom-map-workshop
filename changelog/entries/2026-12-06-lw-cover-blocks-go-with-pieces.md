### Long War's hidden cover block goes with the map piece it stands in

Under Long War, a patch level the map streams backs some of its pieces with hidden cover blocks (`patch_bar` on the
Bar: a 2 by 2 block on each dumpster, five or four one-tile blocks in each moving van). Deleting such a piece left
its block behind: cover shields on an empty tile and sight stopped by nothing (KB-39, F-265; B17 of the Discord
list). The only way round was Clear map's **Long War's patch levels** row, which drops every other change of the
patch too. Now the Build takes a block out of the variant's copy of its patch level when every piece it stands in is
deleted or moved, as it already took out a moved or deleted ladder's hidden helper.

- [cover_helpers.py](../../tools/viewer/cover_helpers.py) finds the blocks: every hidden actor on a `CoverPatch` mesh
  in a Long War patch level that is no floor (`CoverPatch.Floor` and its kin are hidden floors; a Wall laid flat is
  one too), with the map's own pieces it stands in. A piece counts when it collides and gives cover by its flags
  (not the environment, the backdrop or a volume), its box covers a quarter or more of the block's footprint, and it
  rises through the block (half a storey shared, its top above the block's middle; a floor, road plate or roof deck
  under the block does not count). Read first on the 40 exported maps: fences, trash piles and road paint give no
  cover by their flags, so the Bar's dumpster blocks stand in their dumpsters alone and its van blocks in each van's
  cab and base; Liquor Store's 23 are hidden floors. A block that stands in no piece is left as it is. The export
  already had what this needs (each mesh's bounds; export 41's rebuild volumes), so the export version is unchanged.
- The compiler ([compiler.py](../../tools/editor/compiler.py) `hide_cover_helpers`, after the overrides) puts a block
  whose every piece is deleted or moved into `streamHides` (a moved piece's too: the piece then gives the cover its
  own collision gives, as its copies do), with a note (`cover-helper`), one for the blocks of each set of pieces. A
  block whose pieces are only partly gone stays, with a note naming what still holds it. Nothing with Long War's patch
  levels cleared: the records stream none of them. The Build's stream copy
  ([stream_copy.py](../../tools/bake/stream_copy.py)) empties their slots in the copy's level, as for a ladder's
  helper; the rest of the level (its ladders, the other blocks, its rebuild volumes, its script) stays.
- No rebuild volume of the Build's own is needed: each block lies inside one of its level's own rebuild volumes as
  the battle reads them (F-150), so the battle reworks its tiles at its start with the block or without it, and the
  base map's baked tiles never held the block.
- The piece panel marks a piece with a block: the chip **Long War cover block** (or **Long War cover blocks · 5**),
  whose tooltip says the cover, the tiles and the other pieces it stands in
  ([cover.js](../../tools/viewer/web/cover.js) `patchBlocksNote`, [selection.js](../../tools/viewer/web/selection.js);
  families.json's `coverHelpers`, [families.py](../../tools/viewer/families.py)).
- The guide's chips table, the kinds-of-thing table and Clear map's Long War's patch levels row say it
  ([guide.html](../../tools/release/guide/guide.html)).

KB-39 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md). Maps built before need building again.

Checked: viewer tests of the rule and of the Bar's export (its fifteen blocks matched to its two dumpsters and three
vans, none to the fences beside them, each inside a rebuild volume of patch_bar: [test_cover_helpers.py](../../tools/viewer/tests/test_cover_helpers.py));
compiler tests (a block with its one piece deleted, one half held, both pieces deleted or moved, a copy, the patch
row ticked: `test_long_wars_hidden_cover_block_goes_with_the_last_piece_it_stands_in`); a bake test that the copy of
the install's patch_bar lacks a dumpster's and a van's blocks and keeps its ladders, the other block and its rebuild
volumes; node test of the chip's words; browser check typed-pose (the chip on a dumpster, a van's cab, none on a
fence); editor, viewer, node, repo suites. In the game (EXP-132, the LWR v3 lab copy, a quick build of the Bar with a
dumpster and a van deleted): the variant streamed its copy of patch_bar; the deleted pieces' tiles were walked, gave
no cover and let a soldier see a sectoid across them; beside the kept dumpster high cover as before, and its block's
tile closed. A moved piece's block was not played.

Left out (the plan's D1, D2): a moved piece's block is taken out, not moved with it; a copy of a backed piece gets no
block; Long War's other hidden helpers (lights, scripts) are untouched; plain Enemy Within streams no patch levels.
