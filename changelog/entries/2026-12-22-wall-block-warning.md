### Explain when a drawn wall cannot remove a cover block

[Group compilation](../../tools/editor/group_edits.py) reports the props linked to dependent
blocks as `blockParents`. When a drawn wall or slab and its blocks have no such prop, the warning
names the group and affected blocks. [Prefab tests](../../tools/editor/prefab_stage.py) use their
own names. The [panel](../../tools/viewer/web/groups.js), [tooltip](../../tools/viewer/web/index.html),
[confirmation](../../tools/viewer/web/app.js), [Build log](../../tools/bake/native_copy.py)
and [guide](../../tools/release/guide/guide.html#groups) no longer promise removal by a wall alone.
Saved groups and package links are unchanged.

Use `mapmaker compile <key> --json` to find `group-block-no-parent`. The [patch help](../../tools/mapmaking/project_patch.py)
and [cover audit](../../tools/mapmaking/skill/references/cover-audit.md) explain how a linked prop
can remove a block. The pair-cover command still rejects walls. The [generator check](../../tools/mapmaking/tests/test_map_doc.py)
exercises `mapmaker api d.group` and compiles both generated and edited groups. Compiler, model, prefab, mapmaker
compile, group edit, pair-cover, skill text, Node durability and bake group tests passed.
Independent browser review covered the group with and without a direct prop, toggling, tooltip
and undo, including narrow and short windows. It caught an unconditional confirmation. Both
on and off confirmations were corrected and checked again.

An isolated high-block trial in Bar reopened in Quick and baked form with one hidden, meshless
helper in the same three columns, one child link to its invincible block and no reverse link.
That check cannot establish which damage reaches the helper in a battle. No automatic helper
ships. KB-1 remains open pending controlled destruction, movement, cover and reload checks.
