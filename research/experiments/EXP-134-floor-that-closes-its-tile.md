# EXP-134: A Floor that closes its tile, and Floor off on it

8 December 2026. One hidden run on the LWR v3 lab copy (`--game lab3`, `--no-aliens`), of a quick Build of
[exp134_project.py](../../tools/editor/examples/exp134_project.py)'s project. Finding
[F-363](../findings-register.md).

## What was built

URB_PierA with three copies of its mooring hook (`XComLevelActor_261`, `DeckBargeHook`: 128 long, 31 wide, 40 high,
saved with `bCanStepUpOn` off and `bPathColliding` on from its class), on open pier at the original's height and
turn, each with Blocks walking and Blocks sight off:

| Copy | Middle | Tile | Floor request |
| --- | --- | --- | --- |
| A | (-337, -145) | the middle of (10, 30) | none (what the editor saved before the fix) |
| B | (-337, -625) | the middle of (10, 25) | off |
| C | (-193, -433) | the line between (11, 27) and (12, 27) | none |

Offline: the compile warned `flags-closes-tile` for A alone. In the built map A and C keep `bPathColliding` on with
`bCanStepUpOn` off, and B saves `bPathColliding` off; all three have walking and sight off.

## What the game did

A soldier on the pier's floor reads z 67.15.

1. **A closes its tile.** With the cursor on A's tile the game's cursor line read `PathActionEmpty: True`, and a move
   ordered onto it from the tile beside it was refused: the soldier did not move.
2. **B's tile is open, and the hook is stood on.** The cursor line read the floor's height with a path. The soldier
   walked onto the tile (five tiles) and read z 109.68: 42.5 over the pier, on the hook's top. A picture straight
   down showed him on the hook's body.
3. **C leaves both its tiles open.** One soldier walked onto (11, 27) and a second onto (12, 27); both read 67.15.

## What it means

- The reading of the floor line holds: a piece with `bPathColliding` on and `bCanStepUpOn` off takes the floor from
  the tile whose middle is under it, with Blocks walking off too, and only there.
- Floor off (`bPathColliding` off) gives the tile its floor back. The unit that enters stands on the piece all the
  same where the piece is low: it still collides. Whether a taller piece is walked through was not tried here
  (EXP-61's statue, every flag off, was).
- A piece on a tile line closes nothing, as the map's own hooks stand.

The run's pictures and log stay in the lab folder; none is kept in the repository.
