### A ladder or pipe sized taller is climbed all the way

A soldier climbing a ladder or drain pipe made taller with the Size tool played the unsized climb and then stood at
the top: the rest of the climb was skipped ([F-325](../../research/findings-register.md)). The game moves a climbing
unit by the climb's animations alone (get-on, a number of half loops, get-off), then sets it at the top. The number
of half loops is a setting of each ladder, `LoopAnimations`, and a copy kept its donor's.

Changed:
- **The Build writes a sized ladder's loops for its new height** ([native_copy.py](../../tools/bake/native_copy.py)
  `ladder_loops`, written in `clone_assembly`, read back by `check_sizes`, `loopAnimations` in the copy's section).
  - Every ladder of the game has its nominal height / 64 - 3 loops, a half loop being one storey. The copy's nominal
    height is its donor's times the Z multiplier.
  - Of the whole storeys either side of that, the Build takes the one nearer the copy's climb, from its foot tile to
    its top tile as the compiler's ends give them (`ladder_climb`, passed through `clone_assembly`'s members). With no
    climb it takes the nearer one. The count is never below no loops.
  - On the reported map, the 256 pipe sized 2.13 as tall is 8.5 storeys by its height and climbs 8 to its roof: it
    gets 5 loops, where the nearer storey alone gave 6 and a climb about a storey past the roof.
  - A donor with no loops under 192 tall (the game's 128 drain pipes and the APC's ladder) counts its height's whole
    storeys.
  - A size that keeps the count, or no Z size, writes nothing.
- Documents:
  - section 19 of [research/editor-contracts.md](../../research/editor-contracts.md);
  - a dated note in [research/native/ladder-links.md](../../research/native/ladder-links.md);
  - the guide's Size section ([guide.html](../../tools/release/guide/guide.html)).

Checked:
- [test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py):
  - the rule on a stand-in package (the reported pipes with and without their climbs, a climb far off, the bar's
    ladder at 0.8, 1.15, 1.5 and upside down, the short pipes, the kept counts);
  - the bar's ladder copied 0.8 as tall reads 3 loops where its donor has 4, the other sized copies save none;
  - copied 1.15 as tall in a baked build, it reads 5.
- The bake suite's native copy, tile link and ladder tests, and the repo suite.
- The reported project built quick with the fix: its three sized pipes read 3, 3 and 5 loops.
- In the game, played by hand ([EXP-121](../../research/experiments/EXP-121-sized-pipes.md)): each of the three
  pipes played its climb to the top. The unattended hidden runs never got past the battle's intro on either lab
  copy, with a build without the fix as well (T-53, open).

Gaps:
- The climb still ends set at its end, up to about half a storey up or down, as the game's own climbs do where a roof
  is not a whole number of storeys up.
- The game picks the get-off by a check of its own (`DoClimbOverCheck`). Over a parapet a ladder climbs higher than
  its roof, so a copy sized to a parapet roof may stop up to a storey short.
