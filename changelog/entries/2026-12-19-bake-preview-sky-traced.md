### Why a Bake preview is darker and warmer than the game: traced, not yet fixed

KB-125's cause is traced offline (F-895 in the [findings register](../../research/findings-register.md)): the Build
bakes a placed model's light with its map's sky, the Lightmass environment colour of the map's WorldInfo that the
relight's bounce brings back on every ray leaving the scene (a pale blue on URB_TruckStop_EWI), while a Bake preview
is baked on the blank stage, which saves none. Set against EXP-197's numbers, the game's shaded-side light added to
the preview's faces brings four of five within 7 per cent of the game, and its blue takes the preview's warmth toward
the game's.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-125 stays, its cause reworded and F-895 named.
- F-641 points to F-895.

Not fixed in this change: the fix is an As in map preview baked with the open map's sky, which needs the preview's
Build to carry an environment down to its relight, and a game run to check it against EXP-197's pictures.

Agent use: none changes; `mapmaker shots asset <id>` and the asset view's Bake preview behave as before.
