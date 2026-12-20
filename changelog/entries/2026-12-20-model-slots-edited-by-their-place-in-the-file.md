### A model's slots are edited and saved by their place in the file

Fixes KB-176. A model whose file has two materials named alike (two slots "Metal", sources 0 and 1) showed a glow or a
binding given to one of them on both in the asset view's Materials fold, and the save kept it on the last of them
alone. Each slot is now named by its place in the file throughout:

- [asset_writes.py](../../tools/viewer/asset_writes.py) `_slot_of`: a change of `PUT /assets/models/<id>.json`'s
  `changes.slots` names its slot by `source`, the file's material it is (no two slots share one; null for the
  triangles with none), a `name` beside it checked against it. A name alone still names a slot where no other has it;
  one two slots share is a 400 asking for the source. The Bake preview's draft goes through the same merge.
- [asset_page.py](../../tools/viewer/asset_page.py): the page record gives each slot its `source`, and its own glow,
  binding and file's own material by its place, not by name; a card's picture key counts every bound slot's material.
- [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js): the edit keeps each slot's source; `glowWith` and
  `boundWith` take the slot's place; a changed slot is sent with its source.
  [asset_view.js](../../tools/viewer/web/asset_view.js) and
  [asset_slot_materials.js](../../tools/viewer/web/asset_slot_materials.js) draw and edit each slot's glow and binding
  by its place.
- [The contracts](../../research/editor-contracts.md) section 27 say the slot's `source`.

**Checked:** `viewer -k two_slots_named` (new, on a real server: a model with two slots named Metal; a glow of 2 sent
by the name alone saved on source 1 before the fix and is refused now, the same sent with source 0 is saved on it
alone, the page record shows 2 and 1 and the binding of source 1 on it alone), and `asset_view_test.mjs`'s twins (the
glow and the binding of one slot on it alone, sent with its source; it failed before). The `viewer -k asset`, `-k
material` and `node -k asset` selections pass.

**For agents:** no change in the map maker: `mapmaker asset set <id> --glow <slot>=<strength>` (and `--base`,
`--backs`, `--reset-slot`) already names a slot by its number from 1 or a name no other slot has, and refuses a shared
name with the slots' numbers (`asset_commands._slot_index`). An agent driving the editor's route sends `source`, as
the contracts now say, and reads each slot's `source` and its own glow and binding from `GET
/assets/models/<id>.json`.
