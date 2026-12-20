### Placed models follow their asset after a save, a delete, a restore or a reimport

Fixes KB-187 and KB-188.

- **KB-187.** A placed model deleted from its card on the Open window's Assets side stayed drawn as it was until the
  document was opened again; restored, or reimported from its card, it kept its old drawing. The card's delete and
  restore now tell the page ([asset_library.js](../../tools/viewer/web/asset_library.js) `onChanged`, through
  [map_menu.js](../../tools/viewer/web/map_menu.js) to [app.js](../../tools/viewer/web/app.js)'s assets), which reads
  the asset again and draws every placement of it anew: a missing box while it is deleted, its mesh once it is back. A
  reimport does the same whether or not the model is open in the asset view
  ([asset_view.js](../../tools/viewer/web/asset_view.js) `reimported`).
- **KB-188.** After a save in the asset view the placements' mesh followed, but their Durability, Flags and collision
  still described the earlier revision (no hit points and walking blocked after the asset was set to break at 22 and
  to block no walking). Reading an asset again now also brings each placement's template up to the record, as a
  template made then would be ([model_wiring.js](../../tools/viewer/web/model_wiring.js) `followRecord`: its `model`
  with the break, flags and collision, whether it collides, and the flags it is planned on), and the panel of a
  picked placement is drawn again.

**Checked:** the `assets` browser run (headless, on test servers of their own with scratch folders), with new steps:
the placed Smoke barrel set to break at 22 hit points and to block no walking and saved, its placement's Durability
then "Default (22 HP)", its Model section "Breaks at 22 HP" and its Flags group's Blocks walking off, then its
collision None and saved, the placement colliding no more; deleted from its card, the placement drawn as a missing box,
and restored, in its mesh again; a crate placed, then reimported from its card, its placement drawn in the new file's
mesh. Before the fix the first step failed with the Durability still "Stays whole" and Blocks walking on, and with that
step left out the delete's missing box never came. The run passes with the fix.

**For agents:** no change in the map maker: the editor's own drawing of placements follows the library, as a reopened
document already did. An agent's `mapmaker` commands read the saved records (`mapmaker asset show <id>`), which were
always current, and a Build reads the library as it is.
