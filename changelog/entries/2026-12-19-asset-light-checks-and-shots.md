### The asset view's light and looks checked in a browser, and `mapmaker shots asset`

- **`mapmaker shots asset <id>`** ([`asset_pictures.py`](../../tools/mapmaking/asset_pictures.py), plan 22.2) takes one
  of the workspace's models in the editor's asset view, in a headless page on the workspace's test server. It writes
  these pictures to `study/asset-<id>/<moment>/`, with `shots.json` and a contact sheet:
  - the Game look from the battle camera, at the game's own zoom and near;
  - the Source look;
  - the Collision, Tiles and Lightmap views.

  Its options:
  - `--baked` adds two pictures lit by a Bake preview. A kept preview is taken as it is; otherwise one is baked and
    waited for (`--timeout`). A failed bake ends the command with `bake-failed`, a late one with `bake-late`.
  - `--light map` takes the live pictures under the light of the map the page opens (`--map`; by default the blank
    stage).
  - `--turn` picks one of the battle camera's eight turns.

  The skill's [models.md](../../tools/mapmaking/skill/references/models.md) says when to use it. The `shots` group's
  help names it, and [`test_asset_pictures.py`](../../tools/mapmaking/tests/test_asset_pictures.py) checks its command
  line and the map it picks.
- The asset view gains `forPicture(on)`, which puts away the move gizmo and the stage light's markers and gizmos for a
  picture, and `gameCamera({turn, zoom})`, where zoom `'fit'` is the nearest the game's zoom goes with the model in
  sight.
- **Fixes found by the checks:**
  - The Lightmap view now takes a Bake preview's light off the parts while it draws them and puts it back after.
    Before, the preview's light was put on the parts the view had swapped.
  - Opening another model while a Bake preview runs now forgets the job as well as cancelling it. Before, the page
    went on following it and showed "Baking" on the next model.
  - Choosing the Source look before the file is read now says the Source look's line once the file arrives.
- **Browser checks** ([`browser_assets.py`](../../tools/viewer/tests/browser_assets.py) `check_asset_light`;
  `browser_smoke.py --only asset-light`, and the `asset-light` run of `--all`) open the fixture model and check:
  - the Source look drawn from its file;
  - Compare's divider dragged;
  - the Game camera's field across, distance and turn;
  - the Lightmap view at the saved density and at 0.8;
  - the sun turned by each ring and the test light moved by its gizmo. With Snap off the values are not rounded; with
    Snap on the heading moves in 15° steps.

  Where an install is set, a Bake preview is also checked:
  - run to its end, lighting the model, with the Tiles view reading its build's tiles;
  - made stale by a size handle's drag and current again on undo;
  - cancelled while it builds (the server's job says `cancelled`);
  - left behind by opening another model, which cancels it so that it lights nothing.
- **Checked:** `--all --runs assets,asset-light` on test ports with a scratch cache passed: 1 and 1 ran, nothing
  skipped. A workspace made for the check (scratch cache, the blank stage prepared, a generated crate imported) ran
  `mapmaker shots asset test-crate --baked`. It took eight pictures, the preview baking in 12 s. The pictures were
  looked at and are not committed.
- **For agents:** the command is the agent's way in (`mapmaker shots --help`, the skill). Its answer lists each
  picture, and `data.bakePreview` gives the preview's key, state and tiles.
