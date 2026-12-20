### A material deleted or restored from its card redraws what names it at once

A material from pictures deleted from its card on the Assets side left the made pieces naming it and the placed
models bound to it drawn in it, and restored, left them as they were, until the document was opened again (as KB-187
was for models). Seen headless: after the card's Delete, a made wall's face naming the material kept drawing it.

- [app.js](../../tools/viewer/web/app.js) `materialChanged`: what follows a material saved, deleted or restored, one
  place for all three: its card's sample and the zone rows' offers forgotten, the made pieces naming it asked their
  zones again (a gone material's drawn in their look's own, the row saying so), the models bound to it read again (a
  gone material's slots in their file's own), the saved looks' listing read again. The material view's save and the
  Assets side's `changed` both call it.
- [asset_library.js](../../tools/viewer/web/asset_library.js): a material's Delete tells `onChanged`, as a model's does;
  its Restore did already.
- The contracts' materials section says so ([editor-contracts.md](../../research/editor-contracts.md)).

Checked with the `material-view` browser run's new `check_card_delete`
([browser_material_view.py](../../tools/viewer/tests/browser_material_view.py)): the run's first material, named on a
made wall's face and a made ground's top and bound to a placed crate's slot, deleted from its card: each zone's row
says it is missing and no slot of either piece draws it, and the crate draws the slot in the file's own material the
server now names; restored from Deleted: all three drawn in it again; and the run's quick Build after it finds the
material on all three. Without the change the check stops with the wall still drawn in the deleted material.

Agent use: none changes. This is how the editor's page draws what is open after the user's own delete or restore; an
agent's `mapmaker asset delete` acts on its workspace's library, which no open page draws.
