### A bundle's model whose slot material is missing imports as the preview says

**KB-179.** A bundle whose model's slot named a material from pictures it did not carry passed the import's preview,
which said the slot is drawn in its file's own material until that material is imported, and then the import failed
with `slot-material` and wrote nothing: `AssetStore.commit_many` held the slot to the rule of an ordinary save. A slot
naming a material the receiving library holds at an earlier revision failed the same way, though the preview said the
library's one is taken. Now the import does what its preview says:

- A material the bundle names without carrying it, which the library holds, is taken at the library's revision by
  every slot, zone and look that names it ([asset_exchange.py](../../tools/viewer/asset_exchange.py) `resolve`,
  `_named_materials`).
- One the library lacks stays named: [`commit_many`](../../tools/viewer/asset_store.py) notes it
  (`slot-material-missing`, "a Build draws the slot in its file's own material until a material ... is imported")
  rather than refusing it, and the import's answer gives each written row its write's notes (a wreck the library lacks
  too, which `commit_many` had dropped). An ordinary save of a model still refuses a slot naming a material the
  library lacks, as before.

[editor-contracts.md](../../research/editor-contracts.md) section 27e says it.

Checked with the new [test_bundle_missing_materials.py](../../tools/viewer/tests/test_bundle_missing_materials.py),
both of whose cases failed with the review's 422 before the change: a crate bound to a deleted material comes in with
its slot naming it, the note on its row through `import_bundle`, a Build's capture naming the material missing and
taking it once one is saved; and a slot, a prefab's ground zone and a look naming revision 3 of a material the library
holds at revision 1 take revision 1. The viewer suite's exchange, look bundle, break, two-library and store tests pass.

Agent use: `mapmaker asset import <bundle.zip>` writes such a bundle too, and its `missing` warnings say what the
Build draws; nothing an agent types changed.
