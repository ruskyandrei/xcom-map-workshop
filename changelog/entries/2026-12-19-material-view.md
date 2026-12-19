### Materials from pictures in the editor: the material view, the Assets side, the picker's Mine and a model's slot

A material made from the user's pictures is now made, seen, saved and used in the editor itself (stage L4b of the
asset library plan, its 10.6 and section 40; the mock design 5B):

- **The material view** ([material_view.js](../../tools/viewer/web/material_view.js), its rules in
  [material_view_rules.js](../../tools/viewer/web/material_view_rules.js), its stage in
  [material_stage.js](../../tools/viewer/web/material_stage.js)): pictures dropped on the view or the Open window's
  Assets side, or chosen by its Import…, open at once as a draft not saved, in the asset view's frame (the map put
  aside and back, its stage, floor and light: [asset_view.js](../../tools/viewer/web/asset_view.js) `frame`). The
  panel says what was read of each picture and why, each refusal with its remedy and what was left out; the uses that
  work (said, not chosen); each picture's slot, a drop target with Replace…, Clear, a normal map's green and the
  sizes with what each costs a map; the surface, shine, glow strength and tint; the repeat (numbers, Keep its shape,
  both ways or along and fitted once up); the test light, the weight and the notes. The stage draws a wall panel with
  its foot band, a floor's patch and a ground patch in the Game look as the Build writes the material, each with one
  repeat's box whose white dot sizes the repeat under the Snap setting (Snap off: continuous, nothing rounded). Every
  edit is an undo step; Save, Save as new…, Export and Close are in the header's Material menu, and leaving a draft
  not saved is asked first (it says a draft not saved is not kept). The Views list shows Normal alone, its switch the
  repeat boxes.
- **The Assets side** ([asset_library.js](../../tools/viewer/web/asset_library.js),
  [asset_words.js](../../tools/viewer/web/asset_words.js)): the Materials chip lists the user's materials as cards
  (the sample drawn in the Game look: [material_cards.js](../../tools/viewer/web/material_cards.js); repeat, pictures,
  surface, star), with Rename, Duplicate, Export, Delete (saying what in the open map names it), Restore and Open; All,
  Favourites, In this map (a made piece naming it) and Deleted take them too; Import… and a drop take pictures as well
  as models and bundles.
- **The picker's Mine side** ([material_picker.js](../../tools/viewer/web/material_picker.js),
  [material_side.js](../../tools/viewer/web/material_side.js), [zone_rows_wiring.js](../../tools/viewer/web/zone_rows_wiring.js)):
  the offer's `mine` rows as cards, the project's first, then the user's ("Yours"), then the game's; a card's tooltip
  and the status line give its repeat, mapping, weight and the uses that work; one that can't serve the zone is listed
  apart with why. Choosing one names `{asset, revision}` on the zone in one undo step (a mapping the zone had for a
  game material left out: the material brings its repeat), and a zone naming an older revision than the library holds
  offers "Update to revision n" in its row ([zone_rows.js](../../tools/viewer/web/zone_rows.js) `newer`). The game's
  parent materials themselves (BLDG_Enterable and the like) are grouped apart, last, under their own heading
  ([material_offer.py](../../tools/viewer/material_offer.py) marks them `parent`): they are real choices, so they stay
  listed, but not among the textured instances a user looks for first.
- **A model's slot** ([asset_slot_materials.js](../../tools/viewer/web/asset_slot_materials.js)): each slot of the
  asset view's Materials fold has Choose… (the picker opened on Mine: the Build makes a slot only in the file's own
  material or one of the user's, so no game material is offered) and Reset; the stage draws it at once, and Save
  writes `slots[k].material`.

Checked with the node suite's new `material_view_test` (the draft from a reading, a picture on a slot, the request,
what Save sends, the dot's drag with Snap off and on, the words) and the updated `material_side_test` (Mine's rows,
groups and words, the parent materials, a newer revision, a choice of the user's) and `asset_words_test` (the Materials
chip's cards and counts), and on a test server headless: a draft from two generated pictures drawn in the Game look,
saved, chosen under Mine on a made wall's face and drawn there, and a model's slot bound, drawn and saved. The browser
check of the whole follows in this stage.

Agent use: the routes are the contracts' section 27i; `mapmaker shots asset <material id>` gives the material view's
pictures in a following change of this stage.
