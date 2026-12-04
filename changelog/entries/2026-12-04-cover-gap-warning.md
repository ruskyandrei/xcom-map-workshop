### The Build warns of a sized piece that leaves a gap in its cover

In the size tool plan's Z0 game run, a pod and a dumpster sized 1.5 each way gave no cover on any side. A soldier could
not stand on the tiles beside them, and one on the next tile, right against the piece, had no cover. Smaller sizes and
mirrors gave the cover their height gives.

The game's tile rebuild, as research/native/cover-build.md measured it and the page's cover blocks already model it
(cover.js `coverTiles`), explains it:
- a tile is filled when a piece reaches at least 4 units into its middle (40 across, 28 in from its edge), so 32
  units in;
- a tile finds cover with sweeps from its middle that meet a piece within 88 units.

So a face that ends more than 32 and less than 56 units into a tile fills that tile, and is too far from the next
tile's middle to give it cover. Both 1.5 copies end 40 to 52 units into the tiles round them.

The compiler now warns of it (`cover-gap`): a sized piece that collides and gives cover (its flags or the project's),
whose box ends in that band on a side at the height cover is looked for at, names the sides and how far in, and says
what keeps cover there. A mirror changes no extent and says nothing. ([compiler.py](../../tools/editor/compiler.py)
`cover_gaps`, `COVER_GAP`, `cover_gap_warning`, called from `override` and `add`; the contract's section 19 in
[research/editor-contracts.md](../../research/editor-contracts.md).)

Checked: [test_compiler_sizes.py](../../tools/editor/tests/test_compiler_sizes.py) `CoverGap`:
- a piece twice as long warns on both ends, original and copy;
- 1.5 (24 units in), a mirror, a piece too low, and a piece that gives no cover say nothing;
- the rule's numbers.

On the Z0 project's boxes it names exactly the two copies the game left without cover. Editor suite.

Gaps: the page does not show it before a Build; the Build report does.
