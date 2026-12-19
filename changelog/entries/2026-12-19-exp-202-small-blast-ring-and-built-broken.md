### EXP-202: the small blast's ring, a model and its wreck from one file, and placements built broken

Stage B3's trial (one baked URB_CommercialStreet map by day, built by the Build from a scratch library: a model three
tiles across with the small blast, soldiers and trash cans just inside and just outside its ring; a crate and its
wreck imported from one file; the same crate built broken; a model that leaves nothing built broken) played in one
hidden run on the LWR v3 lab copy with saving:
[EXP-202](../../research/experiments/EXP-202-small-blast-ring-a-pair-and-placements-built-broken.md), findings F-770
to F-778 in the [register](../../research/findings-register.md).

- The small blast's ring the editor draws is the game's reach: a soldier 27.9 inside it hurt, one 28.1 outside not, a
  can 40 inside broken, one 40 outside whole (F-770).
- A placement built broken is its wreck alone from the start: a plain actor no blast touches, lit by its own bake, its
  forecast floors and two low cover tiles in the game and the save, unchanged after a load; the one whose model leaves
  nothing leaves its place open (F-771 to F-774).
- A pair's wreck swaps in at once where its file put it, its stump at the file's corner, with the built-broken wreck's
  cover; beside it the swapped wreck draws near black (expected). On it the cursor finds no floor and one slab tile
  took no move: [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-140 (F-776).
- Updated: F-729, F-767, F-768 and the register's "Open now".
- [game-test skill](../../.claude/skills/game-test/SKILL.md): the cursor's height is no floor test over a swapped wreck;
  a `shot` in the blast's own console line is written before the camera moves (F-776, F-777).

Checked: the run's report, shots and logs, read in the lab folder (nothing from the run committed);
`run_tests.py repo`. Gaps: the small blast's burst and sound at this size, KB-140's cause and reach, a built-broken
wreck under an offset, a model built broken in a prefab, the quick build, plain Enemy Within. No editor command or
agent behaviour changed: this records a game check and research notes; an agent finds the results through the
register, the known bug list and the skill's new lines.
