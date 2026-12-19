### Bake preview: the server bakes one model alone on the blank stage

The editor's server can now make a Bake preview of a model: the Build's own relight run on that model, standing
alone on the game's blank stage (asset library plan 9.3, stage L3b, decision D18). It runs only when the page asks,
and the result is kept by its inputs. It is reused only when every input matches.

- **[`bake_preview.py`](../../tools/viewer/bake_preview.py)** (`BakePreviews`) runs the jobs, one at a time, on the
  shared build slot. A job does five things:
  - It captures its inputs whole and keys them: the saved model (its revision and content digest, which must be the
    ones the page read), the page's unsaved edits over it, the stage's sun, sky and test light, the model's turn, and a
    digest of the tools that make it.
  - It captures the draft into its own folder, `<builds>/.bake-previews/<id>/`, as a Build captures an asset
    (`asset_pins.capture` with its new `edit`). The library is never read again and never written.
  - It makes a project on the blank stage with the prefab test's own preparation (`prefab_stage.prepare`). The project
    has no sky domes and shows its ground. The stage's sun is set by the project's time of day.
  - It builds that project baked (`BuildRunner.start_pinned` with its new `assets` and `origin` `bake`). The map is
    never published or installed, and it never replaces a project's Build.
  - It reads the light with the one reader (`build_light.read`) and checks the model's light layout
    (`model_light.made`) against the manifest's `modelLight`. It reads the built tiles round the model from the built
    grid. All of this is kept as `<cache>/assets/<draft digest>/bake-<code>-<key>/`, and the job's folder is deleted.
- **Routes**: `GET /assets/bakes.json?asset=<id>` gives what is running and the expected time (from the last run,
  else from the model's size). `POST /assets/bakes` starts a job or returns the kept preview; with `look` it only
  looks. `GET /assets/bakes/<job>.json` gives a job's state, and `POST /assets/bakes/<job>/cancel` cancels it. A model
  saved again since the page read it is refused (`asset-changed`), and so is a request while the slot is busy
  (`build-slot`, `bake-busy`).
- **Changes in other files:**
  - The blank stage's one baked directional light is now the sun a time of day sets, as a New map's starter light is
    ([`sun_curve.py`](../../tools/viewer/sun_curve.py) `sun_light(stage=)`, used by
    [`light_edits.py`](../../tools/editor/light_edits.py) for the stage maps).
  - [`model_light.py`](../../tools/viewer/model_light.py) takes `?density=`, so the Lightmap view can show a density
    that is not saved yet.
  - `asset_writes.merged_record` is public now, so a draft is merged as a save would merge it.
- **Checked by** [`test_bake_preview.py`](../../tools/viewer/tests/test_bake_preview.py): the stage's checks, each
  input changing the key, the draft's unsaved edits, the snapshot being a prefab, the files a `/cache-assets/` address
  may name, a job run to ready and reused, a cancelled job, one job at a time and the shared slot, a model saved again,
  and the routes. A new case in `test_model_light.py` covers the density query; `builds`, `prefab_tests`,
  `asset_pins`, `asset_writes` and the editor's `sun` tests still pass.
  - Tried offline on a scratch cache: a 12-triangle box baked in about 10 s. A second ask returned the kept preview.
- **For agents:** the routes are the editor's, behind the asset view's Bake preview button, which comes in the next
  change. `mapmaker shots asset <id> --baked` will drive it. No `mapmaker` command reads these routes directly.
