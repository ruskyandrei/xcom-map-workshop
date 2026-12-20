### A model that breaks into a wreck is a floor, so its wreck's top is one after the break

On a wreck swapped in by a break the game's cursor read the ground and a move onto one of its tiles ended beside it,
where the same wreck built broken was walked on everywhere (KB-140, F-776). Traced offline: the game keeps a prop's
flags when it swaps its mesh, and the breaking actor saved `bPathColliding` off, a structure's Floor; the built-broken
wreck is a plain model made with its Floor on. Without `bPathColliding` the tile build's floor line passes the wreck by,
so each tile under it kept the ground's floor, the cursor read the ground and the cover sweep from that floor met the
wreck's stump. The Build's own tile emulation on the trial's wreck with the Floor off gives exactly the extra bits the
game's save held on three of its tiles, and none with it on. The game's own props that leave a wreck to stand on save
`bPathColliding` from the start (F-892: a planter and air conditioners among 705 swapping props of three maps).

- [piece_flags.py](../../tools/viewer/piece_flags.py): `MODEL_WRECK` and `model_leaves_wreck`; `model_roles` gives a
  model that collides and whose record breaks into a wreck a floor over a structure's roles, the asset's flags over it.
  The page's contract carries it (`modelWreck`), [piece_flags.js](../../tools/viewer/web/piece_flags.js) `modelRoles`
  reads it, and the asset view's Flags ([asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js) `rolesOf`,
  `flagsWith`) from the model's JSON's `roleDefaults.wreck` ([asset_page.py](../../tools/viewer/asset_page.py)).
- So the compiler's request for such a model carries Floor on, and the Build writes `bPathColliding` on its actor,
  which the retype to a prop keeps; its whole model's top is a floor too, as the game's props' are.
- [model_tiles.py](../../tools/bake/model_tiles.py) `wreck_roles` no longer forces a floor: a wreck stands with its
  whole model's roles, so a placement's or asset's Floor off makes neither the swapped wreck nor the one built broken a
  floor, as the game would build them.
- The contracts ([editor-contracts.md](../../research/editor-contracts.md), section 26.7's Floor and the request's
  roles), [ARCHITECTURE.md](../../ARCHITECTURE.md)'s row for model_tiles and the map-making skill's page on models
  say it; F-715 and F-722 are read again in the [findings register](../../research/findings-register.md).

KB-140 is fixed offline and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); stage D1's trial plays it in the game.

Checked with the editor suite's `test_compiler_model_breaks` (a model that breaks into a wreck and its wreck built
broken both Floor on; leaving nothing, or Floor off on the asset, neither: failed before the fix), the bake suite's
`test_model_breaks` (the built actor saves `bPathColliding` on and keeps it through the retype), the viewer suite's
`test_piece_flags` (the rule and the parity cases, written again) and `test_asset_page`, the node tests
`piece_flags_test.mjs` and `asset_view_test.mjs`, and the map maker's `test_breaking_models`.

Agent use: `mapmaker asset show <id>` now gives `data.roles`, the roles a placement takes before its own flags, Floor
on for a model that breaks into a wreck; the skill's page on models says why and how a placement's `flags` turns it
off. Gap: not seen in the game yet.
