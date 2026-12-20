# Known bugs

Bugs in the editor or its builds that are known and not fixed yet: what a user sees, how to work round it, and where
the cause is written up. A bug is added here when it is found and left (a game check that fails, a report, a review),
and taken out, with a line in the change ledger, when its fix is merged.

Each entry: an id (`KB-<n>`, never reused), what happens, since when, a workaround if there is one, the cause in a
line, and its finding in the [findings register](research/findings-register.md) where the evidence is.

## Open

### KB-202 · The cutaway preview can list a placed model on its hint's floor in an edited building

- **What happens.** In one of the map's buildings that the project changes, the editor can draw a made shape or a
  placed model as hiding with the floor its map lists the record's `from` piece on, where the Build lists the model by
  its own box (KB-170's fix). On URB_Bar the deck XComLevelActor_4 is saved on floor 2 where the rule gives floor 1: by
  the page's code, a model on floor 1 whose `from` names it previews on floor 2 while the bar is changed.
- **Since.** The introduction of placed models on the asset library branch (December 2026).
- **Workaround.** Read the built lists with `mapmaker check build <key> --only floors`, or check the floor in a build.
- **Cause.** [`floor_listings.js`](tools/viewer/web/floor_listings.js#L62) — `projectListings` carries the saved
  listing of `originalOf(o)`, the record's `from` hint, for a made piece in a changed map building, as the Build did
  for models before KB-170 and still does for made shapes (KB-201).
- **Finding.** [F-940](research/findings-register.md). Read from the page's code against the Build's `buildings.edit`.

### KB-201 · A made shape can be listed with its building's floor by its donor

- **What happens.** A made shape in one of the map's buildings that the project changes can be listed on the floor its
  donor's map lists the donor on, not the one its own box stands in. A made shape whose collision mode is `none` and
  that is set to hide with its floor is listed by its donor's box: it can hide with a building it stands outside.
- **Since.** The introduction of made shapes (December 2026); placed models were fixed by KB-170's fix.
- **Workaround.** Check `mapmaker check build <key> --only floors` and move the shape's floor boxes, or give the shape
  collision.
- **Cause.** [`native_copy.py`](tools/bake/native_copy.py#L4127) — `edit_buildings` gives a shape's candidate its own
  box and collision but not `made`, so `buildings.edit` carries its donor's saved listing, and its `forced_pieces`
  give `list_forced` no box, so its donor's mesh at the shape's pose is used. Fixing it changes the bytes of projects
  with made shapes.
- **Finding.** [F-940](research/findings-register.md). On URB_Bar, a plate on XComLevelActor_4 at z 220 to 236 in the
  edited bar was listed on floor 2, not floor 1. A plate with no collision at x 1100 to 1164 was listed in
  XComBuildingVolume_8, whose floor starts at x 1444.

### KB-194 · Build options can omit materials and misprice destroyed placements

- **What happens.** A project with only picture materials on made pieces gets no forecast. A destroyed placement can
  be counted as intact, and unchanged placements can lose the estimate from the previous build's lighting.
- **Since.** The introduction of the asset weight forecast on the asset library branch (December 2026).
- **Workaround.** Use the completed build's measured sizes when checking a budget.
- **Cause.** [`app.js`](tools/viewer/web/app.js#L613) — The request keeps only models, takes scene IDs and drops
  placement state and source map. Even with state supplied, `material_weight.named` reads intact slots and can miss
  the wreck's materials.
- **Finding.** Branch review at `6fee271a`. Traced the request through `build_play.js` to
  `asset_weight.forecast_box` and `_last_light`. A document with only a named wall produces an empty request list.

### KB-193 · Opening a model before a map has loaded can leave an empty view

- **What happens.** When the editor starts on an unknown map, switching from Maps to Assets and opening a model
  closes the window but leaves the user at Choose a base map.
- **Since.** The introduction of the Open window's Assets side on the asset library branch (December 2026).
- **Workaround.** Open a map or start a new prefab before opening a model.
- **Cause.** [`model_wiring.js`](tools/viewer/web/model_wiring.js#L182) — The card can open before `app.js` sets the
  scene data. `realMesh` tries to use the missing mesh table.
- **Finding.** Branch review at `6fee271a`. Double-clicking the fixture model in a scratch browser produced a
  successful record read followed by an undefined `meshes` error and no asset view.

### KB-192 · Materials named Draft or Reading can be created but cannot be edited or deleted

- **What happens.** A material with ID `draft` or `reading` opens normally. Saving, renaming and deleting it through
  the editor fail.
- **Since.** The introduction of the material routes on the asset library branch (December 2026).
- **Workaround.** Use another name at creation. Duplicate an affected material under a distinct name to continue
  editing.
- **Cause.** [`material_writes.py`](tools/viewer/material_writes.py#L298) — `material_part` reserves both names for
  every write method even though the special routes use POST alone.
- **Finding.** Branch review at `6fee271a`. An actual draft saved as `draft` returned 404 on PUT. The route parser
  rejects both IDs for PUT and DELETE.

### KB-191 · A rejected batch of pictures can block subsequent uploads for six hours

- **What happens.** Dropping 24 pictures together can fail and leave all 24 upload slots occupied. A single picture
  then fails too, with no draft open to cancel.
- **Since.** The introduction of picture uploads on the asset library branch (December 2026).
- **Workaround.** Keep batches to 12 or fewer. If all slots are occupied by abandoned uploads, retry after the
  six-hour expiry.
- **Cause.** [`material_view.js`](tools/viewer/web/material_view.js#L106) — The reader accepts at most 12 pictures.
  The failure handler returns without releasing completed uploads, which occupy the server's separate 24-file
  allowance.
- **Finding.** Branch review at `6fee271a`. A scratch browser run left 24 staged pictures after the failed read. The
  next upload returned 409.

### KB-190 · Reloading the browser can silently discard a model edit

- **What happens.** A changed model above a clean document can be lost on reload or tab close without a prompt.
- **Since.** The introduction of the model view on the asset library branch (December 2026).
- **Workaround.** Save or close the model through its own menu before leaving the page.
- **Cause.** [`app.js`](tools/viewer/web/app.js#L1638) — The unload check reads map and prefab changes. The material
  view registers another check but the model view only asks when closed inside the editor.
- **Finding.** Branch review at `6fee271a`. Changed a model name over a clean prefab in a browser. The view reported
  unsaved changes and the unload handler allowed the page to close.

### KB-189 · Ctrl+S can skip a name still being typed

- **What happens.** Type a new name and press Ctrl+S before leaving the field. A draft material can be saved under
  its proposed name. An existing asset can report no changes. The views also intercept clipboard shortcuts inside
  text fields.
- **Since.** The introduction of model and material editing on the asset library branch (December 2026).
- **Workaround.** Press Enter or leave the field before saving. Use the text field's context menu for clipboard
  actions.
- **Cause.** [`material_view.js`](tools/viewer/web/material_view.js#L627) — The capture handler saves before
  `change` commits the active field. `asset_view.js` handles the same shortcuts in the same order.
- **Finding.** Branch review at `6fee271a`. A browser saved a draft as Draft after Renamed was entered. A focused
  edit alone on a saved material produced no save request in a separate check.

### KB-188 · Placed models can keep old durability and flag defaults after a save

- **What happens.** After enabling breaking or changing the model's flags, the mesh can update while the placement's
  Durability and Flags panels still describe the earlier revision.
- **Since.** The introduction of refreshing edited models on the asset library branch (December 2026).
- **Workaround.** Reopen the saved document before editing per-placement settings.
- **Cause.** [`model_wiring.js`](tools/viewer/web/model_wiring.js#L335) — `refreshAsset` updates the drawing but
  leaves the source's copied model properties and collision state unchanged.
- **Finding.** Branch review at `6fee271a`. An isolated browser check advanced the mesh to revision 2. The placement
  still had no hit points and walking on instead of 22 hit points and walking off.

### KB-187 · Deleting, restoring or reimporting a model can leave its old mesh on the map

- **What happens.** Deleting a placed model through its card can leave it drawn as intact until the document is
  reopened. Restoring or reimporting through a card can also leave the previous drawing in place.
- **Since.** The introduction of the Assets window on the asset library branch (December 2026).
- **Workaround.** Reload the saved project after changing a placed model from its library card.
- **Cause.** [`asset_library.js`](tools/viewer/web/asset_library.js#L264) — The delete and restore handlers refresh
  the listing. The reimport callback in `asset_view.js` refreshes placements only if that asset is open for editing.
- **Finding.** Branch review at `6fee271a`. Traced the card handlers through `map_menu.js` and `app.js` to the
  placement cache. The missing-model panel's separate Restore does refresh it.

### KB-186 · Checking a project's needs can stop on a newer picture material

- **What happens.** After a linked material is edited in the user's library, `mapmaker needs <key> --editor` can
  stop with `KeyError('fetch')`.
- **Since.** The introduction of comparing workspace and editor materials on the asset library branch (December
  2026).
- **Workaround.** Run the workspace check without the editor comparison and inspect the material in each library
  separately.
- **Cause.** [`project_needs.py`](tools/mapmaking/project_needs.py#L287) — The newer-asset path assumes every asset
  has a fetch command. `asset_transfers.py` provides it only for models.
- **Finding.** Branch review at `6fee271a`. Changing the surface of a linked material used on a wall reproduced the
  missing-key error.

### KB-185 · Updating an offered model can leave obsolete source files in its new revision

- **What happens.** An update from a glTF with separate files to a self-contained GLB can write a different model
  digest from the one approved. The transfer then fails verification after the write.
- **Since.** The introduction of offers of models made from several files on the asset library branch (December
  2026).
- **Workaround.** Offer the replacement under a fresh ID or reimport the new file in the editor.
- **Cause.** [`asset_offers.py`](tools/viewer/asset_offers.py#L290) — The full offer uses the ordinary edit path,
  which carries old files absent from the upload. Reimport and bundle replacement explicitly disable that
  carry-over.
- **Finding.** Branch review at `6fee271a`. Replacing a multi-file model with one GLB kept six obsolete source files
  at revision 2 and changed the resulting digest.

### KB-184 · An offered model can be refused after its dependencies were transferred successfully

- **What happens.** A workspace model can name revision 2 of a material or wreck whose identical content arrived in
  the user's library as revision 1. The model offer then fails. Reoffering the dependency reports it is already
  there.
- **Since.** The introduction of asset offers with dependencies on the asset library branch (December 2026).
- **Workaround.** Transfer the model and dependencies together in a bundle to an empty library, or bind the
  dependency in the destination.
- **Cause.** [`asset_transfers.py`](tools/mapmaking/asset_transfers.py#L717) — `send_offer` sends workspace
  revisions unchanged. The destination rejects a reference past its own revision in `_slot_materials` or
  `wreck_refusal`.
- **Finding.** Branch review at `6fee271a`. Two scratch stores reproduced the refusal with identical material
  content at revisions 2 and 1.

### KB-183 · A lost reply can discard recovery information for a completed offer

- **What happens.** After the editor receives an offer, losing both its reply and the first readback can make
  mapmaker say nothing was written and remove the pending transfer.
- **Since.** The introduction of asset offer recovery on the asset library branch (December 2026).
- **Workaround.** Check the destination library's actual record and revision before attempting another offer.
- **Cause.** [`asset_transfers.py`](tools/mapmaking/asset_transfers.py#L764) — A failed readback from `send_offer`
  escapes as `EditorError`. `carry_out_offer` treats that as failure before the write and closes the transfer.
- **Finding.** Branch review at `6fee271a`. A mock editor accepted the write, lost its reply and failed the next
  read. The transfer was no longer pending and the message said nothing had been written.

### KB-182 · Deleting an asset with a previous revision can fail after removing it

- **What happens.** The editor can report failure while the asset has disappeared from the live list. This is
  reproducible for a model whose ID is `previous`.
- **Since.** The introduction of the deleted asset store on the asset library branch (December 2026).
- **Workaround.** Restore it from Deleted. Avoid the ID `previous` for a new asset.
- **Cause.** [`asset_store.py`](tools/viewer/asset_store.py#L1119) — The current asset moves before its prior
  revision, with no rollback if the second move fails. For this ID the moves share a destination.
- **Finding.** Branch review at `6fee271a`. Saved two revisions, then deleted the model. The store returned 500 and
  listed the latest revision only under Deleted.

### KB-181 · Concurrent saves can make two models each other's wreck

- **What happens.** Two editors can save an invalid pair in which each model breaks into the other, even though
  either edit alone would prevent the second.
- **Since.** The introduction of model break validation on the asset library branch (December 2026).
- **Workaround.** Save one change at a time. Clear one model's break settings if both were saved.
- **Cause.** [`asset_store.py`](tools/viewer/asset_store.py#L665) — `save` checks the other models before taking the
  write lock. The revision check inside the lock covers only the model being saved.
- **Finding.** Branch review at `6fee271a`. Two saves synchronized just after validation both reached revision 2.
  Both records then failed `wreck_refusal` with `wreck-breaks`.

### KB-180 · Replace can claim no saved work uses a material that a prefab needs

- **What happens.** Replacing a material can change models in saved maps and prefabs despite a notice that no saved
  work uses it. A model used only as a wreck is also missed.
- **Since.** The introduction of bundle replacement warnings on the asset library branch (December 2026).
- **Workaround.** Inspect model slot and wreck bindings before choosing Replace, or keep both and verify the
  resulting references.
- **Cause.** [`asset_exchange.py`](tools/viewer/asset_exchange.py#L221) — `uses_of` counts only direct placements
  and named zones. It never follows the placements' slot or wreck references.
- **Finding.** Branch review at `6fee271a`. The count returned no uses for a prefab containing a model bound to the
  material. `replaceWords` turns the empty result into an assurance that nothing changes.

### KB-179 · A bundle with a missing slot material passes the preview but fails import

- **What happens.** The preview says the model will use its file's material until the missing library material
  arrives. Import then fails with `slot-material` and writes nothing.
- **Since.** The introduction of bundling models bound to picture materials on the asset library branch (December
  2026).
- **Workaround.** Restore the missing material before exporting, or reset that slot to the file's own material.
- **Cause.** [`asset_store.py`](tools/viewer/asset_store.py#L865) — `commit_many` requires the slot material to be
  present even when `asset_exchange.plan` explicitly describes a fallback.
- **Finding.** Branch review at `6fee271a`. Deleted a bound material, exported the model and imported it into an
  empty store. Preview accepted it and the write returned 422.

### KB-178 · Replace can overwrite a different asset from the one reviewed

- **What happens.** While a conflict dialog is open, deleting and recreating the target ID at the same revision can
  let Replace apply to the new asset without another review.
- **Since.** The introduction of bundle import checks on the asset library branch (December 2026).
- **Workaround.** Reopen the bundle after any other change to the library.
- **Cause.** [`asset_exchange.py`](tools/viewer/asset_exchange.py#L550) — `_seen_matches` compares only the state
  and revision. The content digest and reuse target are absent from the check.
- **Finding.** Branch review at `6fee271a`. A conflict reviewed against one revision-1 box still replaced a
  different revision-1 box after its ID was reused.

### KB-177 · A build after an interrupted save can capture a recoverable asset as missing

- **What happens.** If a save stops while the original folder is set aside, a build started before listing the
  library can omit the model. A partially completed bundle can also be visible to readers.
- **Since.** The introduction of asset snapshots on the asset library branch (December 2026).
- **Workaround.** Open the asset list to settle interrupted writes before rebuilding.
- **Cause.** [`asset_pins.py`](tools/viewer/asset_pins.py#L142) — Capture takes the store lock without settling
  interrupted writes first. Listing the store runs recovery, but `capture` and `load` do not.
- **Finding.** Branch review at `6fee271a`. Stopped a save at `old-aside`. A fresh store captured the model as
  missing. After recovery it captured both model and material.

### KB-176 · Editing one of two equally named slots can change the wrong one

- **What happens.** With distinct material slots named alike, a glow or picture edit can appear on both in the panel
  and save only on the last.
- **Since.** The introduction of model slot edits on the asset library branch (December 2026).
- **Workaround.** Give each material a unique name before export.
- **Cause.** [`asset_writes.py`](tools/viewer/asset_writes.py#L380) — `asset_view_rules.js` edits every slot
  matching the name. `_slot_glows` builds a dictionary by name, keeping just the last match.
- **Finding.** Branch review at `6fee271a`. Two slots named Metal with source indices 0 and 1 imported successfully.
  Saving a glow of 2 for Metal changed only source 1.

### KB-175 · A cutout can lose vertex transparency and a normal map can be too strong

- **What happens.** A model relying on vertex alpha for cutouts or on reduced normal strength can look different
  after import without a warning.
- **Since.** The introduction of model material conversion on the asset library branch (December 2026).
- **Workaround.** Bake the intended transparency into the colour picture and adjust the normal picture before
  export.
- **Cause.** [`material_make.py`](tools/bake/material_make.py#L202) — Opacity uses picture alpha and the colour
  factor only. The material reader in `model_file.py` also drops `normalTexture.scale`.
- **Finding.** Branch review at `6fee271a`. Changing all vertex alpha from one to zero kept full cutout coverage.
  Normal scales zero and one produced the same non-flat normal and cache key.

### KB-174 · A cutout with a zero threshold imports but cannot build

- **What happens.** A file with alpha mode MASK and `alphaCutoff` zero can pass import and compilation but fail in
  the model writer.
- **Since.** The introduction of cutout materials on the asset library branch (December 2026).
- **Workaround.** Export as opaque when every texel should be kept.
- **Cause.** [`model_writer.py`](tools/bake/model_writer.py#L107) — The reader and slot planner accept zero. The
  writer requires a positive threshold, and the opacity conversion also assumes one.
- **Finding.** Branch review at `6fee271a`. A box with a zero cutoff passed the import preview and slot planner,
  then failed `model_writer.check`.

### KB-173 · An unused detail level can make a model fail the check for back faces

- **What happens.** A model that enables backs only on a material used by a different detail level can fail with a
  request to compile again. Recompiling makes no difference.
- **Since.** The introduction of model detail selection on the asset library branch (December 2026).
- **Workaround.** Turn off backs on unused slots or export just the chosen level.
- **Cause.** [`model_writer.py`](tools/bake/model_writer.py#L183) — The writer compares the backs requested by every
  slot with the triangles retained for the chosen level.
- **Finding.** Branch review at `6fee271a`. Two levels used different slots. Selecting level 0 with backs enabled on
  level 1 alone made `Models.mesh` reject the geometry.

### KB-172 · Raised model platforms lose their cursor floors in the Build

- **What happens.** A raised, colliding model marked Floor can be counted as a cursor floor by the compiler but
  omitted by the package writer. Selecting that height may be difficult.
- **Since.** The introduction of models used as floors on the asset library branch (December 2026).
- **Workaround.** Use a made floor under the platform where a separate cursor level matters.
- **Cause.** [`made_cursors.py`](tools/bake/made_cursors.py#L410) — `build_slabs` checks `is_deck` only for shells
  and skips models before the model rule can run.
- **Finding.** Branch review at `6fee271a`. A floor-enabled platform at heights 260 to 276 gave one compiler floor
  and zero writer floors. The in-game cursor was not tested.

### KB-171 · A model can fail to build when only its wreck needs a cutout material

- **What happens.** An opaque model with a cutout wreck can fail on a map missing the cutout's master material, even
  when the wreck builds on its own.
- **Since.** The introduction of breakable models on the asset library branch (December 2026).
- **Workaround.** Use an opaque wreck or a map that already holds the required master.
- **Cause.** [`wall_faces.py`](tools/bake/wall_faces.py#L91) — `skin_donors` stages material bases from the intact
  model's slots alone. The writer also needs the slots under `build.breaks.wreck`.
- **Finding.** Branch review at `6fee271a`. On `LSupplyShip_RockyGorge`, staging left `PROP_DifOpc_Nrm` absent for a
  wreck-only slot. Including the slot on the intact model brought the master in.

### KB-170 · A model can remain visible when its building floor hides

- **What happens.** In an unchanged building a model can be omitted from the cutaway. In a new or edited building it
  can be judged by its donor's bounds and collision. An explicit `hidesWithFloor` on a model also has no effect.
- **Since.** The introduction of model placement on the asset library branch (December 2026).
- **Workaround.** Check affected floors in the game. Avoid relying on the tick to hide a model.
- **Cause.** [`native_copy.py`](tools/bake/native_copy.py#L4130) — Models skip the donor listing but
  `list_made_walls` filters them out. The new-building tables at lines 4163–4167 omit models too. `compiler.py`
  returns from the model path before registering the explicit flag at line 1843.
- **Finding.** Branch review at `6fee271a`. On the Bar, the floor rule listed an 80-unit box on floor 0. The writer
  listed the equivalent shell but omitted the model. A separate non-colliding model compiled identically with the
  tick on and off.

### KB-169 · Splitting a mesh into materials can remove its collision hull

- **What happens.** With Hulls selected, a cube with a separate material on each face can have no collision at all.
- **Since.** The introduction of per-part hulls on the asset library branch (December 2026).
- **Workaround.** Use filled boxes or explicit collision helpers and check the collision overlay.
- **Cause.** [`model_file.py`](tools/bake/model_file.py#L598) — Each drawing primitive gets a separate part.
  `model_collision.part_hulls` expects one part per node, so each face is too flat to make a hull.
- **Finding.** Branch review at `6fee271a`. One cube node with one material gave one solid. The same node with six
  material primitives gave six flat-part notices and zero solids.

### KB-168 · Replacing a material picture can silently keep the old file

- **What happens.** Replace or drop a picture on an open material and save. The panel can show the new file name
  while the saved material retains the original bytes. Adding a new role can fail because there is no saved file to
  keep.
- **Since.** The introduction of the material view on the asset library branch (December 2026).
- **Workaround.** Start a fresh material by dropping the complete set of pictures together, then rebind it.
- **Cause.** [`material_view_rules.js`](tools/viewer/web/material_view_rules.js#L74) — `withPicture` passes the
  reading's `key` to `pictureOf` without translating it to `upload`. The save request says to keep the existing
  picture.
- **Finding.** Branch review at `6fee271a`. A browser replaced a 128-pixel picture with a 64-pixel picture. The
  draft showed the new name with `kept` true. After saving, the server still reported width 128.

### KB-167 · A check overlapping a save can cache the wrong model size

- **What happens.** A later check or build can keep using the old mesh after an asset has been resized, even when
  the record shows the new size.
- **Since.** The introduction of workspace model geometry on the asset library branch (December 2026).
- **Workaround.** Avoid saving during checks. Use a fresh cache to verify the saved model if its dimensions
  disagree.
- **Cause.** [`model_assets.py`](tools/mapmaking/model_assets.py#L91) — `geometry` captures the files and digest
  again but passes the record from the first read to the geometry cache.
- **Finding.** Branch review at `6fee271a`. Read a box, double its size, then request geometry from the original
  reader. A fresh reader with the same cache measured 128 × 256 × 64. A clean cache measured 256 × 512 × 128.

### KB-166 · An asset proposal can show zero changes while changing how a model breaks

- **What happens.** A proposal can omit a change to hit points, blast or other break settings. The saved proposal
  also omits those settings, although applying it sends the full record.
- **Since.** The introduction of mapmaker asset offers on the asset library branch (December 2026).
- **Workaround.** Compare both asset records including their break settings or shine interpretation before approving
  a revision.
- **Cause.** [`asset_transfers.py`](tools/mapmaking/asset_transfers.py#L56) — `FIELDS` omits `breaks` in both the
  difference list and the proposal record. `MATERIAL_FIELDS` similarly omits `roughness` for a shine picture.
- **Finding.** Branch review at `6fee271a`. Adding `breaks` with 60 hit points changed the digest and produced an
  empty difference list. The proposal record had no `breaks` field.

### KB-165 · Replacing one model can change a second model in the incoming prefab

- **What happens.** A prefab brings two different models. If the first matches the existing copy of the second,
  replacing the second can make both placements display the second model.
- **Since.** The introduction of bundle conflict handling on the asset library branch (December 2026).
- **Workaround.** Choose Keep both when the proposed replacement is also a reuse target.
- **Cause.** [`asset_exchange.py`](tools/viewer/asset_exchange.py#L324) — The plan chooses reuse against the current
  library without reserving the target against replacement in the same import.
- **Finding.** Branch review at `6fee271a`. A two-model prefab imported successfully. Both placements named
  `second`, at revisions 1 and 2. The receiving library held only the second shape.

### KB-164 · Keep both can leave imported models and looks using the old pictures

- **What happens.** Two libraries hold different pictures at `sand`, revision 1. Their matching model slots or saved
  looks name that material. Keep both imports `sand-2` but leaves the incoming design using the destination's
  `sand`.
- **Since.** The introduction of bundles with picture materials on the asset library branch (December 2026).
- **Workaround.** Give the incoming material a distinct ID and bind it before exporting. Check the bindings after
  import.
- **Cause.** [`asset_exchange.py`](tools/viewer/asset_exchange.py#L312) — The model comparison uses the stored
  reference. `_judge_looks` also compares unresolved material conflicts. A result of `same` or `reuse` bypasses the
  later remap.
- **Finding.** Branch review at `6fee271a`. Separate model and look imports between scratch libraries both left
  `sand-2` unreferenced.

### KB-163 · A large collision box can exhaust memory during a tile forecast

- **What happens.** Inspecting a model, asking for its tiles or compiling a placement can stall the editor or
  exhaust memory.
- **Since.** The introduction of model collision forecasts on the asset library branch (December 2026).
- **Workaround.** Keep collision boxes close to the model and check their units before asking for tiles.
- **Cause.** [`model_tiles.py`](tools/bake/model_tiles.py#L94) — `forecast` builds a list of every tile across the
  full extents, then several arrays of that size. There is no volume limit.
- **Finding.** Branch review at `6fee271a`. A validated box with sides of 100,000 units gave 1,046 × 1,046 × 1,565
  tiles. The probe stopped before allocating the 1,712,291,540 entries.

### KB-158 · A made wall's break can show pure black cut faces

- **What happens.** On the closing test map a blast at the low sandstone wall (72 high, under a tree's crown) broke
  it through; the two pieces left keep their stone and coping outside, but both faces where the wall was cut draw
  pure black in the game, and stay black after a load. A taller plaster wall's larger cut face on the same map reads
  very dark olive, nearly black.
- **Since.** Seen on 20 December 2026 (EXP-205), on the asset library branch's baked build; EXP-200 had seen made
  walls' cut faces dark but textured where they turn from the sun.
- **Workaround.** None known: look at a made wall's break in the game before publishing a map that relies on it.
- **Cause.** Not read: either the tree's shadow over faces turned from the sun, or the bake leaving the low wall's
  inside faces with no light (its height is no storey's; F-831's relight).
- **Finding.** [F-881](research/findings-register.md).

### KB-157 · No mapmaker command forecasts what a map's own assets will weigh before its build

- **What happens.** The Build options window shows what the map's imported models and materials from pictures will
  add on disk and in memory before a build, but an agent has no `mapmaker` command for it: `mapmaker asset show <id>`
  forecasts one placement of one asset, and `mapmaker check size <key>` measures only a build already made.
- **Since.** The Build options window's weight box (the asset library plan's 10.8, December 2026, on the asset
  library branch).
- **Workaround.** Open the project in the editor and read the Build options window's weight box; or add up what
  `mapmaker asset show <id>` (`--type material` for a material from pictures) gives each asset the map places (a
  material counts once a map, a model once a scale, its light once a placement), then compare with
  `mapmaker check size <key>` after the build.
- **Cause.** The forecast of a whole document (`asset_weight.forecast_box`) is served to the page alone
  (`POST /assets/weight`); no `mapmaker` command calls it.
- **Finding.** None: met on the closing test map, whose forecast was read from the page's answer.

### KB-156 · A New map can have no background sound

- **What happens.** `mapmaker settings sound <key> <words>` on a New map answers that the map starts no background
  sound when it loads, so there is none to change, and the Map settings window offers none: the built map plays no
  bed, only placed sounds and the effects' own.
- **Since.** New map (0.11.0).
- **Workaround.** Where the bed matters, start from a game map whose level starts one (`mapmaker new <map>`), or place
  sounds of your own.
- **Cause.** The Build changes a bed by the level's own ambient sound actor, and the blank level a New map is built
  from has none.
- **Finding.** None: met on the closing test map.

### KB-155 · Ground laid over a New map's floor, or in its place, leaves the built map with no stored links

- **What happens.** After made ground is laid over a New map's floor as a floor (its Floor flag on, as the editor
  makes it), or after its floor plates are deleted and ground laid in their place, `mapmaker check build <key>`
  warns `start-cut-off` on nearly every tile (825 of 831 on a 26 by 34 map): the build stores no soldier link. Long
  War's spawn check walks the stored links before the battle remakes them, and gives up its route test when its
  tries fail. Not seen in the game.
- **Since.** New map (0.11.0); the Build links new floors only on maps whose pieces are cleared (13 December 2026).
- **Workaround.** Keep the New map's floor plates and lay the ground over them as a skin with its Floor flag off
  (`flags={'floor': False}` in a generator, the piece's Floor box in the editor), its top 2 or more over the plates'
  drawn top (2 units). The plates stay the floor, the build keeps their links, and `check build` cuts off no more
  tiles than the bare New map's own.
- **Cause.** A tile whose floor is now another piece keeps no link, and `start_tiles.apply` makes new floors links
  only when the pieces are cleared; a New map is never cleared.
- **Finding.** [F-872](research/findings-register.md).

### KB-154 · A made brick wall breaks clean, without the loose brick chunks and piles of the map's own brick walls

- **What happens.** When a made wall breaks in the game, its broken edge is bare and nothing lies at its foot, where a
  map's own brick wall broken by the same blast leaves heaps of loose brick chunks and rubble piles along its break.
- **Since.** Always, for every made wall (seen in EXP-203, 19 December 2026, on the asset library branch).
- **Workaround.** None in the editor. A made wall breaks, lights and gives cover as its look's; only the chunks are
  missing.
- **Cause.** The chunks are components of the map's level volume, kept from the map for its own walls; the Build
  writes none for a made wall, and the game makes none at run time for a wall that has none.
- **Finding.** [F-859](research/findings-register.md), [F-851](research/findings-register.md).

### KB-125 · The asset view's Bake preview draws a model darker and warmer than the game

- **What happens.** Under As in map, a model's Bake preview shows the right faces lit, but darker and browner than
  the game draws them on that map: on URB_TruckStop_EWI its faces turned to the sun read about 0.8 of the game's
  brightness, faces the sun strikes at a slant about 0.4 to 0.5, and the paint's red over blue 1.41 to 1.46 against
  the game's 1.24 to 1.29. Its shaded sides have no sky light, which the game's day map gives them.
- **Since.** 19 December 2026 (stage L3b, seen in EXP-197), on the asset library branch only.
- **Workaround.** Read the preview for which faces are lit and where shadows, trim and glow fall; expect the game
  lighter and greyer, most on faces lit at a slant and in shade.
- **Cause.** The Build bakes a placed model's light with its map's sky (the map's Lightmass environment colour: a
  pale blue on URB_TruckStop_EWI), which lights its shaded sides and cools every face; a Bake preview is baked on the
  blank stage, which has none. An As in map preview baked with the open map's sky would close most of it; not made.
- **Finding.** [F-641](research/findings-register.md), [F-895](research/findings-register.md).

### KB-136 · A model that burned before it blew burns again after a load, as the game's own cars do

- **What happens.** A model whose blast burns first (the car's, the large one) burns for a turn, then blows and leaves
  its wreck with no fire. After a save is loaded the wreck is on fire again, with the fire's crackle looping, for the
  rest of the battle; its blast's damage is also run again at the load (nobody was hurt). This is the game's own
  behaviour: its cars are built the same way and go through the same load, so a car that burned and blew relights
  too. It is left as the game has it.
- **Since.** 19 December 2026 (the asset library's stage B1 trial, EXP-198), on the asset library branch only.
- **Workaround.** Give it hit points low enough that one hit destroys it (at 1 HP it never burns first).
- **Cause.** The game's load replays every action a destructible prop had started, its damaged state's fire as well
  as its destroyed state's blast, and nothing of the game's stops the fire on a prop in its last state. Read from the
  game's script, and seen in EXP-201: the map's own taxi, burnt and blown beside such a model, relit after the same
  load with its loop and its blasts replayed, exactly as the model did.
- **Finding.** [F-727](research/findings-register.md), [F-735](research/findings-register.md),
  [F-737](research/findings-register.md).

### KB-124 · A build queue saved by an older editor stops at its first build after the upgrade

- **What happens.** After updating to an editor with the user's assets, a queue that was running stops before its
  next build, saying the settings changed since it started.
- **Since.** 18 December 2026 (stage L1b), on the asset library branch only.
- **Workaround.** Clear the queue and queue the projects again.
- **Cause.** The queue's saved context now holds the assets folder, which an older queue's lacks, so the two differ.
- **Finding.** [F-480](research/findings-register.md).

### KB-108 · A model's see-through (glass) surfaces are built solid until their base is judged in the game

- **What happens.** A model whose file has a see-through (blended) material is built with that slot solid on the
  control's base. The compile warns for each such slot and names the base it would be built on (`model-slot-opaque`
  naming `PROP_Glass`); `mapmaker asset show` gives each slot's kind as read and as built. Cut-outs, the glowing base
  and backs are built as their files ask since EXP-196 passed them.
- **Since.** 18 December 2026 (the asset library's stage L1c), on the asset library branch only; narrowed to glass on
  19 December 2026 (stage L4a's first item).
- **Workaround.** Give the pane an opaque material, or leave it out of the model.
- **Cause.** EXP-196 drew `PROP_Glass` see-through and tinted from its lit side and almost nothing from its shaded
  side: not yet judged a fault or the master's own look, so it is not offered (`material_bases.OFFERED`).
- **Finding.** [F-531](research/findings-register.md); the base: F-692, F-742.

### KB-106 · Two hostile Sectoids can start at the same point on Wildfire

- **What happens.** One direct skirmish on a variant of the crashed supply ship put two members
  of a pod on tile (50,42,3) at identical coordinates. The battle reached turn one.
- **Since.** Seen once on 19 December 2026 with Workshop 0.11.1 and LWR 3.00.01.
- **Workaround.** None verified. When checking startup, compare positions as well as unit counts.
- **Cause.** Unknown. The nearby stored tile data matched stock. A link to the editor or to the
  roof changes has not been established.
- **Finding.** [F-427](research/findings-register.md#tiles-cover-and-placement) and
  [EXP-180](research/experiments/EXP-180-wildfire-roof-sight.md#pod-placement-on-the-mirrored-build).

### KB-105 · Rebuilding a wide roof can cost an untouched ladder its way down

- **What happens.** After a change to roof sight and the addition of long cover blocks, Check build
  predicts a climb up but no climb down on ladders away from the changed roof. A drop may still work.
- **Since.** Seen on 19 December 2026 in Workshop 0.11.1. The first affected version is unknown.
- **Workaround.** Check every ladder on the built map. On the tested ship, centring the affected
  ladders on their existing tiles with Snap off put their tops first in the rebuild. Recheck the
  endpoints and the whole ladder list after each build. The rebuilt area can change again.
  Check startup access separately. The test build still lacks some links during the spawn check.
- **Cause.** The game can rebuild tiles beyond the boxes used to select original ladders for
  ordering. Rebuilding the foot before the top can lose the link down.
- **Finding.** [F-426](research/findings-register.md#tiles-cover-and-placement) and
  [EXP-180](research/experiments/EXP-180-wildfire-roof-sight.md). The missing link is a prediction.

### KB-76 · A battle on a tall grid can stop before the first turn

- **What happens.** On one 86 × 80 × 21 site both Scout missions closed during startup. The landed
  version reported that virtual memory had run out. The crash-site version reported a fatal error.
- **Since.** Seen on 13 December 2026 in direct Long War Rebalance battles. Earlier builds are untested.
- **Workaround.** Remove unused height levels. The landed version reached player control at 18, 19
  and 20 levels. Keep space above the highest walkable roof. Map grid and Build now warn from 21.
- **Cause.** The failure depends on the grid dimensions in this example. The engine limit is unknown.
- **Finding.** [F-394](research/findings-register.md), [EXP-150](research/experiments/EXP-150-quarry-heights.md)
  and [EXP-160](research/experiments/EXP-160-startup-grid.md).

### KB-1: A cover block grouped with a made wall keeps its cover when the wall is destroyed

- **What happens.** A made wall and an invisible cover block in one group (Break together), with no prop in the
  group: when the wall is blown up, the block stays. Units beside its tile still get high cover from an empty tile,
  and it still stops them walking there.
- **Since.** The version after 0.6.0. Before it, such a group stopped the Build ("a cover block and no breakable
  piece", review finding 36); now it builds and plays, with this left.
- **Workaround.** Keep the cover block out of the made wall's group, or add a breakable prop to the group standing
  by the wall part next to the block: when that part breaks, the prop goes and takes the block with it (a block that
  breaks with its group goes when a prop of the group is destroyed; the props of a group with a made wall went with
  their wall parts in the same game check). Or delete the block by hand where the wall is meant to go.
- **Cause.** A block that breaks with its group takes no damage of its own and goes only when a prop of its group is
  destroyed; a made wall passes its destruction on by damaging the pieces its parts list, which the block ignores.
  Letting the block take that damage would let ordinary shots break it too.
- **Finding.** [F-143](research/findings-register.md) (found in
  [EXP-88](research/experiments/EXP-88-review-fixes-in-game.md), check 1), which also names a fix to try: a hidden
  helper prop with no collision in the wall's group that takes the block with it.

### KB-3: A moved or deleted piece leaves its separate light and decals behind

- **What happens.** Some maps place a piece's light and decals as actors of their own around it. Moving or deleting
  the piece leaves them where it stood: URB_Bar's fog pod, moved, leaves its glow light and its three decals at the
  old place. Its smoke goes with it since 0.6.0.
- **Since.** Every version.
- **Workaround.** Move or delete the light yourself in the Lights view. The decals can't be picked in the editor and
  stay.
- **Cause.** The export carries with a piece only the effects placed with it; its lights are separate actors to the
  editor. It reads the decals (export 47: each with the piece it lies on, F-210), but the editor neither draws nor moves
  them, and the game keeps a decal as triangles stored on the surfaces it lay on.
- **Finding.** [F-50](research/findings-register.md) (EXP-11 run 2; the smoke's part fixed for export 30).

### KB-5: A made ground Block a storey high can be climbed onto from its side

- **What happens.** A ground **Block** 96 units high (one storey) does not stop units: a soldier ordered onto its
  top steps up from beside it, without using a ramp.
- **Since.** 0.6.0, which added made ground.
- **Workaround.** None known for certain. A block taller than a storey may stop units; not tried.
- **Cause.** Not found. Stepping up is not it (a 64-high block with stepping up off is not climbed, F-133), so the
  climb comes from another part of the game's path building.
- **Finding.** [F-129](research/findings-register.md) ([EXP-77](research/experiments/EXP-77-ground.md) run F).

### KB-6: A soldier on a map roof that breaks away under them stays at roof height

- **What happens.** On a map's roof set to **Breaks further in battle**, a soldier standing on a part that a blast
  breaks away stays in the air at roof height through the aliens' turn, and drops only when ordered to move.
- **Since.** 0.6.0, which added Breaks further in battle.
- **Workaround.** Order the soldier to move: they drop to the ground then.
- **Cause.** Not found. On a made floor the game drops the soldier at once (EXP-76 run E); a map roof's broken
  fragments don't.
- **Finding.** [T-47](research/findings-register.md) ([EXP-83](research/experiments/EXP-83-kept-roofs.md) run A).

### KB-22: A diagonal cover mark inside a patch level's rebuild volume gets no cover in the game

- **What happens.** A mark on a tile that one of the map's streamed patch levels reworks at the battle's start (for
  CSmallScout_Farm, `patch_farm`'s eight volumes: around tiles (42..48, 24..30), (59..65, 37..43) and six more) is
  written by the Build and then worked out again by the game, which never writes diagonal cover back: no cover there,
  in every mission. The Diagonal cover view puts a warning triangle on such a mark (picked: the area dashed, the
  reason in its panel) and the Build warns of it, but the mark still gives no cover there.
- **Since.** The branch that places diagonal cover by hand (23 November 2026); the map's own marks are not affected
  (their makers kept the patch volumes off them).
- **Workaround.** Move a mark with the warning triangle off the area its panel names (drawn dashed when it is
  picked). A cleared map is free of it: its build streams none of the map's patch levels. Since the Patches view edits
  them (the patch levels plan, Parts D and E; Shift+P, while the header's mission streams the level), the other way
  round works too: move that rework area off the mark, shrink it past the mark or delete it in the Patches view (its
  panel says which of the level's parts it holds and which of its script's changes choose by it), or switch its level
  off with its tick; the mark's warning goes with the area, and the mark keeps the cover the Build wrote (EXP-136, G5).
  Mind what else the area reworks: a hidden cover block it alone held no longer counts (the view and the Build warn).
- **Cause.** The Build's reading of the battle's rebuild (`native_copy.rebuild_order`) takes the base level's volumes
  only, not the streamed levels' (the export has had their places since export 41, which the warning and the view's
  areas read); with them added, the rule matches every tile EXP-95's save shows reworked bar one, a meld container's.
- **Finding.** [F-162](research/findings-register.md) (EXP-95's save read tile by tile); the way round,
  [F-371](research/findings-register.md) (EXP-136: an area moved off a mark, or sized down past it, leaves the mark its
  cover).

### KB-27: An LWR 3 campaign's UFO crash site can crash at its start; a built map with a large start-up rebuild makes it certain

- **What happens.** A campaign's Crashed Raider mission under LWR 3.00.00 beta 17 crashes the game a few seconds
  after the map comes up. With a drop-in pack's `RaiderDeepWoodsFixed` (a variant of `CLrgScout_DeepWoods`, builds of
  0.6.0 and 0.7.0) it crashed every time (4 of 4); with no pack, on the game's own `CLrgScout_DeepWoods`, the same
  save started the mission once and crashed the next time. A battle opened directly (Play in game, no campaign) never
  crashes: it makes no mission-start save.
- **Since.** Seen 25 November 2026. The race is LWR's; our builds make it far more likely.
- **Workaround.** With a pack map: take the pack's folder out of `CookedPCConsole` for that mission and put it back
  afterwards. On the game's own map it is a matter of timing: load the save and launch again (an Ironman campaign
  always makes the mission-start save; others make it only with Autosave on). A copy of LWR's `LWRebalance.u` whose
  `RebalanceMutator.UFOFogLiftStart` returns before starting its fog timer (the 19-byte `SetTimer` statement replaced
  by a return and no-ops of the same size) adds no fog viewers, so nothing races: a crash site played through to turn
  2 with it in a hidden run on the LWR v3 lab copy, and in the Ironman campaign the pack map's mission, which had
  crashed four times out of four, then started (26 November). The cost is that the UFO no longer shows through the
  fog.
- **Cause.** The campaign's mission-start save writes the world data's per-viewer sight maps on a worker thread, and
  LWR's UFO fog adds its viewers about 0.2 s after the save begins, which moves those maps under it. On the UFO
  missions that worked the save finished 0.03 to 0.10 s before the fog. A built map whose rebuild volumes make the
  battle's start-up rebuild big (11,771 to 14,216 tiles against the game map's 1,386 to 1,528) lost every time, but
  why is not settled: with the fog off, the same map's save took only 0.16 s. Reported to LWR's developers (a guard on `SaveInProgress()` before adding viewers);
  the Build's start rebuilds reach several times past what the changes need (plan written, not built).
- **LWR 3.00.00 beta 18** (26 November) changes `UFOFogLiftStart` (its timer is now 0.1 s) and adds
  `UFOFogSaveBusy` and `m_iUFOFogSaveWaits` to `LWRebalance.u`, by their names a wait for a save in progress; read
  from the package, not seen in a campaign yet. The fog-off copy above is beta 17's and does not apply to beta 18.
- **Finding.** [F-171](research/findings-register.md).

### KB-31: On URB_Bar given another time of day, the sun does not shade the soldiers

- **What happens.** A project on URB_Bar that sets the time of day (the Map settings window's Sun, moon and sky) builds
  with the map lit by the new sun, its baked shadows traced again when it turned (a Build with baking), but in the game
  soldiers are not darker in a building's shadow than in the sun, and in some sessions they take no light from the sun
  at all. On URB_CommercialStreet the same sun shades them as the game's own maps do.
- **Since.** The time of day's Build (the game-likeness plan's T-S2 and T-S4). The same is seen on Bar built without
  any bake with the moon's own direction, so it is how Bar's soldiers take its sun, not the Build's shadows.
- **Workaround.** None known; the map itself is lit right.
- **Cause.** Not settled: the data the Build writes for moving things (the light's map of the level, the lighting
  samples' marks) reads as the game's own maps' do. A follow-up plan reads the game's light environment code.
- **Finding.** [F-203](research/findings-register.md).

### KB-36: A battle on a cleared EXALT HQ, played without Enable saving, can stay in a save that never ends

- **What happens.** A report of a play of an abduction made on a cleared EXALT HQ: with Enable saving unticked, the
  game tried to save and never finished, and ran slowly.
- **Since.** Reported on 24 November 2026 (0.7.2); not reproduced.
- **Workaround.** Tick Enable saving in the play window.
- **Cause.** Not settled. Long War's save and reload of an EXALT battle as it starts goes by the battle's mission type,
  which an abduction is not, and Long War 3 beta 18 took it out; Long War's reset of a hung alien turn saves and loads
  on any map, and a battle with saving off never finishes that save. Which one the report met needs its game log.
- **Finding.** [F-247](research/findings-register.md).

### KB-41: In a quick Build, made ground and walls take one flat light from the nearest piece, deleted ones too, and no sun

- **What happens.** Built without Bake the lighting, a made ground patch (or a made wall or floor) shows in the game
  in one flat light, with no sunlight and no sun shadows on it, where the editor shows it lit by the sun and the sky.
  The light is that of whatever lit piece stands nearest the middle of its box, even one the project deletes: a large
  patch laid over LAbductor_FarmOutskirts, with the landed UFO deleted, took its light from a railing inside that UFO,
  lit by the UFO's green lights, and the whole patch came out olive green.
- **Since.** 0.6.0 (the even light of a made wall in a Build without baking, custom geometry plan M2).
- **Workaround.** Build with Bake the lighting ticked: each made piece then gets a lightmap and a sun shadow map of
  its own, which the relight fills.
- **Cause.** `frac_walls.even_light` takes one texel of the lightmap of the lit piece nearest the box's centre,
  skipping none of the pieces the project deletes (the Build hides them, so they are still in the map), and
  `piece_shadow` gives the made piece that piece's sun shadow map; a piece with none (anything inside the UFO) leaves
  the sun listed irrelevant, so the sun does not light the made piece at all.
- **Finding.** [F-267](research/findings-register.md).

### KB-46: Copies of some pieces each carry a whole lightmap sheet, and the built map grows by megabytes a copy

- **What happens.** A baked Build of a map with many copies of one piece can come out hundreds of megabytes large,
  with the Build's warning that the map holds that much of lightmaps. Met with a pine of LSmallScout_River: 168
  copies made 500 MB of a 583 MB map. The game loads all of it with the map and keeps it for the battle.
- **Since.** The smaller built maps plan (22 November 2026: a copy's lightmap the size of what it reads); before it
  every copy carried whole sheets.
- **Workaround.** Copy another instance of the same piece (another tree of the same kind in the map), and read the
  Build's "lightmaps inside the map" line again: most instances copy at a few kilobytes.
- **Cause.** A copy's lighting texture is one box over every rectangle its detail levels read of the source's
  lightmap sheet; where the map's bake put those rectangles in far corners of one sheet, the box is the whole sheet.
- **Finding.** [F-273](research/findings-register.md).

### KB-48: A deck or roof that two floors of a building both list never hides

- **What happens.** A piece that the floor it roofs lists as well as the floor above (a mezzanine's deck over a
  soldier under it, a container's roof, a UFO's hull in a building made from boxes) stays drawn while the cursor is
  on the lower floor. Some of the game's own buildings are saved so, and a pasted or copied building keeps it; a
  building made in the Buildings view lists a piece on every floor its box reaches down into. The Floors buttons
  show it: on floor 1 the piece is still drawn.
- **Since.** Buildings made in the Buildings view, and copies that keep their map's listing.
- **Workaround.** One of: delete the piece and lay a made floor or roof at its height (a made floor is listed on
  the upper floor alone); copy the piece from another place in its map where it hides rightly; keep the map's own
  building instead of making one over its pieces.
- **Cause.** The floor a piece hides with is the game editor's rule or what the map saved, and neither can be set
  for a piece.
- **Finding.** [F-276](research/findings-register.md).

### KB-50: A made outside wall that is cut away leaves a grey strip along the floor's edge

- **What happens.** In a made building, on an upper storey, a made outside wall that the game cuts away to show the
  cursor leaves a grey strip about half a tile wide on the floor along where it stood, crossed by thin dark
  streaks that shimmer as the camera moves. Walls with floor on both sides show nothing.
- **Since.** Seen on 30 November 2026 on builds with the floor volumes of F-281; whether builds before it had it is
  not known.
- **Workaround.** None known.
- **Cause.** Not known. It goes when the made walls are hidden and stays with every prop hidden; the wall's foot
  stands 8 under the floor's surface, half of it past the floor's edge.
- **Finding.** [F-281](research/findings-register.md).

### KB-51: The editor draws the ice cream shop's floor tiles black

- **What happens.** A piece or a made wall in one of the ice cream shop's inside wall looks draws its floor-tile
  face material flat black in the editor and in the look picker's pictures. The built map draws it as the game does.
- **Since.** Seen on 30 November 2026; the looks have drawn so since they were listed.
- **Workaround.** None in the editor; the Build is not affected.
- **Cause.** Not known: the texture the export wrote is grey; the editor's drawing of that blend material is the
  likely place.
- **Finding.** [F-283](research/findings-register.md).

### KB-52: The compile notes say pieces in a building you added stand in no building floor

- **What happens.** A project with a building of its own (drawn in the editor, or pasted with a prefab) and copied
  pieces inside it gets a compile note for each of those pieces whose original hides with a floor in its own map:
  "is in a building floor's cutaway; its copy stands in no building floor, so no cutaway hides it". The built map
  is right: the pieces are on the building's floors and hide with them.
- **Since.** Seen on 1 December 2026; so since buildings could be added.
- **Workaround.** None needed for the build. To know which floor lists a piece, read the built map
  (`python -B tools/bake/buildings.py <built map.upk>`).
- **Cause.** The compiler's note looks the copy up in the map's own buildings only; the Build lists it by the
  boxes of every building, the added ones too.
- **Finding.** [F-290](research/findings-register.md).

### KB-55: A bush copied under another copy is warned of as a floor without standing room

- **What happens.** The compile report warns that a copied bush, fern or rubble pile "has" another copy "less than
  150 units over" its tiles, so they "won't be walked on". This happens when a copy hangs over it within 150, for
  example a bush on a crest whose box reaches over a bush at the foot. The game's bushes and rubble give no floor and
  block no one, so nothing in the game changes.
- **Since.** The floor-headroom warning (F-71, November 2026).
- **Workaround.** Read it as a note for such pieces, or keep the higher piece's box off the lower one's tile middles.
- **Cause.** The compiler, and the page's added floors, take every copy 40 or less high as a floor unless a flag
  edit turns its floor off. They never read the donor's own flags, which give these pieces no floor.
- **Finding.** [F-314](research/findings-register.md).

### KB-56: Break by a made wall's doorway or window can take a piece out of its reach and leave one in it

- **What happens.** Break on a made wall near one of its gaps (a doorway, a window) can knock out a piece of wall on
  the gap's other side or over it, out of the blast's reach, and leave standing a piece the blast does reach. The
  Build makes the wall as the editor draws it, so the battle starts with the same pieces gone.
- **Since.** Made walls built broken (custom geometry editing plan, B5, November 2026).
- **Workaround.** Look at the drawing after each Break and set off another blast where a piece stayed, or undo and
  blast a little further from the gap.
- **Cause.** A piece goes when its saved centre lies within the blast's reach (`made_blasts.hidden`), and the pieces
  a gap cuts one cell into all keep that cell's seed as their centre, which lies in one of them at most. A wall with
  posts at its joints has each such piece centred on itself (`frac_wall.cells`); the same for every wall would change
  the mesh of every made wall with a gap, so it waits for a change that rebuilds them anyway.
- **Finding.** None: read from the code (a review of the holding floors branch, its finding 5, asked whether gaps on
  main do as its strips did).

### KB-59: A hold area on a floor the project adds shows no floor tiles in the EXALT view

- **What happens.** Pick a data recovery's hold area that stands on floor the project adds (a made floor, a copy of a
  floor piece, an invisible floor on a cleared map): its panel and its face handles' drag count only the map's own
  floor tiles, and the view highlights none of the added ones. The panel can say no unit can stand in it while the
  Build counts the added floor and plays it.
- **Since.** The hold area's floor tiles in the EXALT view (EXALT missions plan, 5 December 2026).
- **Workaround.** Trust the compile's checks over the panel's count: the compiler counts the added floors, and warns
  (mission-capture) only where a hold area has no floor tile left.
- **Cause.** `holdTilesOf` (exalt_wiring.js) reads the export's `tactical.floorTiles` alone, while the compiler
  (`mission_edits` capture check) adds the project's floors (`floor_edits.added_floors`, `floor_now`).
- **Finding.** None: read from the code (the EXALT branch's Codex review, its finding 14).

### KB-60: On plain EW, a kept Skyranger can be silent in a battle at a map's second or third landing

- **What happens.** On a map with several landings of its own (the Farm, the Barrens), with the Skyranger kept on the
  map ("Stays on the map"), a plain Enemy Within battle at landing 2 or 3 shows landing 1's Skyranger, but its engine
  sound can stay off: that group's end of the intro still switches off the sound of landing 1's Skyranger, as the
  map's script did when each landing had its own.
- **Since.** The Skyranger kept on the map (the Skyranger place plan, stage 1, 6 December 2026).
- **Workaround.** Leave "Stays on the map" unticked (the default), or play under Long War, which plays landing 1's
  group every time.
- **Cause.** native_spawns.share_skyranger puts the kept Skyranger and its dust in each group's object list, but
  leaves the other groups' sound toggles as the map has them.
- **Finding.** F-355 (read in the Skyranger branch's Codex review, its finding 13; not played).

### KB-61: A made shape's roof can stay undrawn in the game

- **What happens.** A made shape (a piece of kind `shell`, which a script writes) set as the roof of a made building,
  listed on the upper floor alone, was not drawn in the battle at all: the rooms under it stood open to the sky from
  every place the cursor was put, while its collision was there (the cursor stopped on its top). The editor drew it,
  and hid and showed it with the floors as meant. Seen on one build, a ship made wholly of made shapes on the blank
  stage; a made roof on another build (a corner block) drew and hid as meant.
- **Since.** Made shapes (December 2026).
- **Workaround.** None known. Look at a made roof in the game before relying on it.
- **Cause.** Not known: whether the roof is built hidden or not drawn, and whether its floor list, the building's
  boxes or the mesh is at fault, has not been read from the built map.
- **Finding.** [F-315](research/findings-register.md).

### KB-62: A copied power core gave no cover beside it

- **What happens.** The game's power core (an XComCollectible filling four tiles) copied into a building gave cover 0
  on two of its sides in the battle.
- **Since.** Not known; seen in December 2026.
- **Workaround.** Put a cover block where the core should give cover.
- **Cause.** Not known: whether the game's own power core gives cover where its maps place it, or the copy lacks a
  flag it needs, has not been read.
- **Finding.** [F-316](research/findings-register.md).

### KB-63: A made ground shape on a backdrop piece is in no building's floor list

- **What happens.** A ground shape made from numbers on a donor that collides with nothing (a backdrop plane, a
  decoration) and standing inside a building is not put on that building's floor lists by the Build, so the game's
  cutaway never hides it with its floor. A made shape (kind `shell`) is listed by its own collision; the older ground
  kind still goes by its donor's.
- **Since.** Ground shapes (November 2026). Read from the code; not played.
- **Workaround.** Make the ground shape on a donor that collides.
- **Cause.** `native_copy.list_made_walls` hands `buildings.rule` the donor, whose collision the rule tests; a ground
  shape's own copy always collides. A made copy set to hide with its floor (`hidesWithFloor`) is also measured by
  its donor's mesh at the copy's pose rather than its own box (`native_copy.list_forced`).
- **Finding.** None: read in the made shapes branch's outside review (its finding 11's neighbours).

### KB-64: A made piece on a sized donor whose mesh is set off from its actor is drawn beside where it is built

- **What happens.** A wall, floor, ground shape or made shape made on a donor actor that is itself sized, and whose
  mesh component is set off from the actor, stands in the editor at the offset times the actor's size, and in the
  built map at the plain offset: the two differ by the offset times the size less one. The compiler's box for it keeps
  the component's own size, which the Build sets to one. Nearly every donor has a mesh that is not set off, and then
  nothing differs.
- **Since.** Made pieces at scale 1 whatever their donor's (November 2026). Read from the code; not played.
- **Workaround.** Make the piece on a donor that is not sized, or whose mesh is not set off from its actor.
- **Cause.** The page's `unscaled()` keeps the actor-scaled component offset and `compiler_tables.world_box` the
  component's `Scale3D`; the Build's `frac_walls.piece_matrix` with `unscale` keeps neither. A prefab's measured
  bounds follow the Build.
- **Finding.** None: read while fixing the made shapes branch's outside review (its finding 13).

### KB-65: In a map building the project leaves alone, the editor hides a made wall, floor or ground shape by its donor's floors

- **What happens.** In the editor's cutaway, a made wall, floor or ground shape standing in one of the map's own
  buildings that the project does not change hides and shows with the floors its donor piece was listed on, not with
  the floors its own box stands in. The Build lists it by its own box, so the game's cutaway can hide it on other
  floors than the editor showed. A made shape (kind `shell`) is drawn by its own box.
- **Since.** Made pieces in the map's buildings (November 2026). Read from the code; not played.
- **Workaround.** Trust the built map. In a building whose boxes the project changes (the Buildings view) the editor
  lists the piece by its own box.
- **Cause.** `floor_listings.js` `mapListings` gives an added copy its donor's saved listings, while
  `native_copy.list_made_walls` applies the rule to the piece's own box.
- **Finding.** None: read while fixing the made shapes branch's outside review (its finding 14).

### KB-66: A copied backdrop piece with Blocks walking on can be walked through

- **What happens.** A piece copied from outside its own map's play area (a boundary fence panel, a far wall) can be
  stood in and walked across in the game though Blocks walking is on in its panel: the editor shows the flag as on
  and Build now warns once per suspect mesh.
- **Since.** Copies of any piece of a map (the first versions). Met on 7 December 2026 with URB_ResearchOutpost_EWI's
  chain-link fence panels along a ledge.
- **Workaround.** Lay a Blocker (a cover block that gives no cover) along the piece, as thin as the piece: units can't stand in it or cross it, and it is seen and shot past.
- **Cause.** The original fence has collision switched off on both the actor and its component.
  Its hull can count toward offline occupancy. The exact in-game difference is unresolved.
- **Finding.** F-357.

### KB-68: A map imported while All maps is reading the maps lends nothing until they are read again

- **What happens.** A map imported while the Add panel's All maps is reading the maps (its first reading, or Read
  them again) is not listed there when the reading ends: its pieces don't show, and the panel's foot says the maps
  have changed since they were read.
- **Since.** The version after 0.9.0, where imported maps lend their pieces.
- **Workaround.** Click **Read them again** in All maps' foot once the reading has ended.
- **Cause.** An import lists the new map's pieces by a scan of it alone, started only when no scan runs
  (`library.LibraryRunner.merge`); the scan running took the maps it reads when it began.
- **Finding.** None: the import map lending plan's L1, where an import that meets a running scan leaves the index to
  say it is out of date, the plan's fallback.

### KB-126 · From Git Bash, a workspace's mapmaker.cmd fails on a quoted argument with a space when the workspace's path has one

- **What happens.** `./mapmaker.cmd new URB_Bar "Named walls" --key named`, run from Git Bash in a workspace whose
  folder has a space in its path, prints `'<the path up to its first space>' is not recognized as an internal or
  external command` and does nothing. The same line from PowerShell or cmd works, and so does one with no quoted
  argument from Git Bash.
- **Since.** Found 19 December 2026 (stage M2's acceptance run); the launcher is older.
- **Workaround.** Run it from PowerShell, or call the editor's Python on `tools\mapmaking\mapmaker.py --workspace
  <workspace>` directly, or keep the workspace in a folder without spaces.
- **Cause.** Not settled: cmd's rule for a command line that starts with a quote and holds more quotes (the launcher's
  first word is the quoted Python path, and Git Bash passes the quoted argument on) strips the outer pair.
- **Finding.** [F-655](research/findings-register.md).
