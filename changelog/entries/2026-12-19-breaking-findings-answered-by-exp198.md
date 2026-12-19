### Stage B1's findings and KB-135 brought up to date with EXP-198's answers

The [findings register](../../research/findings-register.md) and [KNOWN-BUGS.md](../../KNOWN-BUGS.md) now say what the
second game run of models that break
([EXP-198](../../research/experiments/EXP-198-models-that-break-from-their-records.md), its section "For stage B1's
findings") answered of stage B1's offline findings:

- **F-710** (a gone model's shadow is the game's own): seen in the game, the gone cases left their baked shadows.
- **F-711** (the wreck unbaked): by day 'none' and 'even' draw the wreck the same, so 'none' is the default (F-723).
- **F-712** (a load replays a broken prop's actions): verified in the game, and on the damaged event too: a model that
  burned first relit its damaged fire after a load (KB-136, F-727).
- **F-713** (a lasting fire, `TimeBeforeDeath` -1): verified, the fire preset burned across a turn and a load (F-725).
- **F-714** (the debris presets' whole sets): fixed for dust, metal, splinters and glass, which showed their pieces;
  open for sparks, which showed none.
- **F-715** (the wreck's top a floor): verified (F-721), and a whole breaking model's top is a floor too (F-722).
- **F-716** (a load replays a model's blast): seen, nobody hurt.
- **F-717** (the impact definitions): still open; the templates alone draw a few pieces in the first frame.
- **KB-135** stays: EXP-198 did not reproduce it, but on another map and tile, which does not settle it.

The register's "Open now" list names F-714 and F-717 beside F-625.

Checked with the repo suite (links, ids, no folder of one computer). Agent use: none changes; the findings are the
evidence the map maker's help and `asset show` go by.
