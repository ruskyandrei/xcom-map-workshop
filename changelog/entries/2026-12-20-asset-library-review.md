### Review of the asset library branch

Recorded 32 issues in [Known bugs](../../KNOWN-BUGS.md), KB-163 to KB-194. Each entry includes its evidence,
a source location and a workaround. The review covered `5fd5115a..6fee271a`. The editor and installed agent
interfaces are unchanged. Agents can inspect the same models with `mapmaker asset show <id>` and review offers
with `mapmaker asset import <id> --editor --proposal`. KB-166 explains what that preview can miss.

**Hold the merge.** Address these cases first and add regression tests for the observed outcomes.

| Priority | Cases | What a fix should prove |
| --- | --- | --- |
| High | KB-163 | [Tile forecasts](../../tools/bake/model_tiles.py) bound the work before allocating a grid, even for user-defined boxes. |
| High | KB-164, 165, 178 | [Import](../../tools/viewer/asset_exchange.py) preserves every dependency after Keep both or Replace, and stops if the reviewed target has changed. |
| High | KB-166, 183 | [Offers](../../tools/mapmaking/asset_transfers.py) show every change that affects play and retain a pending transfer until the outcome is known. |
| High | KB-167 | [Workspace geometry](../../tools/mapmaking/model_assets.py) uses one revision's record, bytes and digest together, including across a concurrent save. |
| High | KB-168 | [Material edits](../../tools/viewer/web/material_view_rules.js) save the bytes of a replacement picture and report an error if the upload is unavailable. |
| Medium | KB-169 to 174, 176 | Check collision per drawing node, cutaways, cursor floors, wreck materials, selected detail levels, zero cutoffs and slots with duplicate names in the compiled and written map. |
| Medium | KB-177, 179 to 181, 184 to 186 | Exercise interrupted saves, incomplete bundles, indirect users, simultaneous edits and transfers between libraries with independent revision numbers. |
| Medium | KB-187 to 191, 193, 194 | Verify open placements, saving and leaving, upload cleanup, opening before a map is ready and the weight shown in Build options. |
| Lower | KB-175, 182, 192 | Check imported material fidelity and names that collide with internal files or routes. |

**Checks.** The targeted viewer, mapmaking, editor and bake selections covered 1,068 Python tests and the Node
selection covered 24 files. The two initially skipped mapmaking tests passed with `--pre-release` on scratch servers.
The prefab stage's four skipped cases needed a current blank-map export and a scan of its sky donor. With only the
export, two cases reported missing sky pieces. With both inputs all four passed. The repository and release checks
also ran. Scratch libraries, compiler and package probes, and headless browser checks exposed the cases above.
No game was started. In-game effects inferred from the output still need play checks.

A trial merge with `main` at `dcb34b30` found conflicts in [app.js](../../tools/viewer/web/app.js) and
[flags_panel.js](../../tools/viewer/web/flags_panel.js). Keep both the floor listing callback and the model opener,
and preserve the collision warning alongside the model-specific defaults. Recheck the Flags panel after integration.
