### Traced the wait after the Quarry dropship intro

[EXP-157](../../research/experiments/EXP-157-quarry-intro-wait.md) compares the game logs,
the battle's camera and tile waits, and the rebuild queues in both Quarry variants.
The Quick Build reproduced the logged 80,645 tiles, including 42,065 beneath the terrain.
Recorded [F-400](../../research/findings-register.md) and [KB-91](../../KNOWN-BUGS.md).
Checked the timings against other maps and ran the repo suite. No reduced queue has been
timed in game. This investigation changes only the research and bug records, so the
installed editor, agent commands and skill are unchanged.
