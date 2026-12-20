### EXP-204: a swapped wreck's top as a floor, and a model's cover on the game's own tiles

Stage D1's trial (one baked URB_CommercialStreet map by day, built by the editor's Build: a crate that breaks into its
wreck beside the same wreck built broken, and a plain block whose west side stands 1.5 units off the game's tile
middle line) played in one hidden run on the LWR v3 lab copy with saving:
[EXP-204](../../research/experiments/EXP-204-a-swapped-wrecks-floor-and-cover-on-the-games-tiles.md), findings
F-896 to F-899 in the [register](../../research/findings-register.md).

- KB-140's fix seen in the game: the wreck a break swaps in takes the cursor on its top (80 on the slab, 115 on the
  stump), a soldier walked onto each of its four tiles, the same cover beside it, and the save's tiles are the
  built-broken wreck's flag for flag, without EXP-202's extra bits (F-896). F-776 is verified.
- KB-135's fix seen in the game: the two tiles beside the block's end that stands 1.5 units off the game's middle line
  give no cover, the two beside its side low cover, as the forecast on the game's tiles says (F-897). F-893 is
  verified.
- The whole breaking crate's top is a floor too: a soldier climbs onto it, and one standing on it comes down onto its
  wreck when it breaks (F-898, F-892's consequence).
- Updated: F-776, F-892, F-893 and the register's "Open now". [KNOWN-BUGS.md](../../KNOWN-BUGS.md) unchanged: KB-140
  and KB-135 stay out.
- [game-test skill](../../.claude/skills/game-test/SKILL.md): a soldier with a move left stays active after a `goto`,
  so a teleport meant for the next one moves him (F-899).

Checked: the run's report, shots, logs and the save's tile listing, read in the lab folder (nothing from the run
committed); `run_tests.py repo`. Gaps: plain Enemy Within, the quick build, a load of the save, a wreck under an
offset or mirrored after the fix. No editor command or agent behaviour changed: this records a game check and
research notes; an agent finds the results through the register and the skill's new line.
