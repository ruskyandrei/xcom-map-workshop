### Preserve missing asset references and protect reviewed offers through recovery

Follow-up to KB-164, KB-165, KB-178, KB-179 and KB-183. In a bundle import, models and looks waiting for different
pictures, or models awaiting different wrecks, retain their own bindings. Keep both reserves the ids of missing
dependencies too. This prevents a model from becoming its own wreck or a ground from picking up an unrelated
picture during a conflict. The [bundle planner](../../tools/viewer/asset_exchange.py) and
[wreck comparison](../../tools/viewer/asset_breaks.py) serve both the Import window and
`mapmaker asset import <bundle.zip> --preview`.

[Asset offers](../../tools/mapmaking/asset_transfers.py) now require the [store](../../tools/viewer/asset_store.py)
to check the reviewed content digest under its write lock on an update. Recreating a model at the same revision
during the upload stops the offer. A lost reply followed by a disappearing upload leaves the outcome pending.
`mapmaker asset recover <id> --editor` checks the original assets folder and keeps the link to the workspace
revision actually sent, so a later fetch protects local edits made before recovery. See the
[agent guidance](../../tools/mapmaking/skill/references/models.md) and [contract](../../research/editor-contracts.md).

**Checked.** Three [missing dependency cases](../../tools/viewer/tests/test_bundle_missing_materials.py) and two
[offer cases](../../tools/mapmaking/tests/test_offer_fidelity.py) failed before the fixes and pass now. The latter
used two scratch servers and a proxy to change a target during an upload and lose a reply. Targeted bundle,
store, transfer, recovery, workspace geometry, needs and skill checks passed. The optional pre-release map build
was outside this selection. No game was started.
