### What a bundle's Replace changes is counted through slots and wrecks

**KB-180.** The plan's `uses` (what a Replace changes beyond the bundle) counted only the pieces placing a model and
the made pieces whose zones name a material. A material bound to a placed model's slot, or to the slot of its wreck,
and a model used only as another placed model's wreck, were counted as used by nothing, so the Import window could say
that nothing saved places it. [`asset_exchange.uses_of`](../../tools/viewer/asset_exchange.py) now reads the library's
model records (`_users_of`) and counts, in saved prefabs and projects (maps), each piece once: a placement of the model
or of a model leaving it as its wreck; for a material, a piece whose zones name it and a placement of a model whose
slots, or whose wreck's slots, are bound to it. The plan passes the store for both models and materials.
[editor-contracts.md](../../research/editor-contracts.md) sections 27e and 27g say so.

Checked with the new [test_bundle_replace_uses.py](../../tools/viewer/tests/test_bundle_replace_uses.py): a material
bound to a placed crate's slots, one bound to the slots of a placed crate's wreck (with a zone naming it, counted
once), and a model used only as a placed cart's wreck are each counted in the prefab and the project (all three
failed before the change, reporting nothing or the zone alone), and a material bound to a model placed nowhere is
still used by nothing. The viewer suite's exchange tests pass.

Known gap: the window's count of what is open (the page's `placements`, `model_wiring.js`) still counts a model's own
placements alone; written up as KB-195 in [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Agent use: `mapmaker asset import <bundle.zip> --preview` gives the same `uses` on each conflict in `data.plan`.
