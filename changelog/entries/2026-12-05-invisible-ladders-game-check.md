### Invisible ladders played (EXP-122): every one climbed, F-326 and F-327

Stage L5 of the invisible ladder plan. [exp122_project.py](../../tools/editor/examples/exp122_project.py) builds
eleven invisible ladders on URB_Bar: onto invisible floors at 1, 2, 3, 5 and 10 storeys on the street, and three up
the bar's wall to its roof behind its parapet. Two hidden runs in the LWR 2.x lab copy sent a soldier up each, and
each soldier ended on his ladder's top
([EXP-122](../../research/experiments/EXP-122-invisible-ladders.md)):
- all three animations, and heights from 1 to 10 storeys, one of them 300 high;
- a top a storey over the roof, a ladder at its tile's edge, and one turned an eighth;
- the one-storey ladder up and back down, and a climb again after a save and a load;
- a shot through one's column, which it did not stop.

Each wall climb counted as the bar's own ladder of that height, so each took its own column.

[findings-register.md](../../research/findings-register.md):
- **F-326 (new).** The invisible ladder: its recipe, its three animations, where the game's ladders stand, and what
  was played.
- **F-327 (new).** The one-storey climb that would have read its foot as its top, fixed by the 32 over the height.
- **F-325.** Its parapet gap is closed by the Build's parapet pass.

The game-test skill ([SKILL.md](../../.claude/skills/game-test/SKILL.md)) gains what the runs taught:
- a move goes by `goto`, or by a click inside `aim`'s own steps;
- slomo does not slow a move enough for pictures;
- "moved N tiles" grows with a climb's height, so a climb is compared with the map's own ladder of that height;
- a climb down is told from a drop only from more than 10 storeys;
- the cursor's storey count stops at the map's highest.

Not seen: the climbs' animations, the parapet get-off and the lift's beam, because every move was over before a hidden
run's first picture. A climb down could not be told from a drop. The LWR v3 run was left out.

Checked: the runs' reports against the game's log (each "moved" line) and their shots; the repo suite.
