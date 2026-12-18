### mapmaker asset set changes what a workspace's model is built as; show and check say all of it

The asset library's stage L1c, item 10: the map maker keeps up with the stage.

- **`mapmaker asset set <id>`** ([asset_commands.py](../../tools/mapmaking/asset_commands.py) `run_set`) changes, in
  a new revision through the store's own checks: `--collision given|boxes|hulls|none`, `--cell 12|24|48`, `--density`,
  `--charts auto|second|first|split`, `--detail <level>|all`, `--glow <slot>=<strength>` (a slot by name or number) and
  `--reset-slot <slot>` (the file's own material and glow). It says each change (`data.changes`, before and after),
  then the collision and its tile forecast as `asset show` does; `--preview` writes nothing; a mode, cell or level is
  only ever the one given.
- **`mapmaker asset show`** gives the collision with its pieces, leaks and closed spaces (`data.collision`), the tile
  and cover forecast (`data.tiles`), the detail levels (`data.detail`), the mesh's vertices before and after joining
  and its light chart method with why the others could not serve (`data.mesh`), and each slot's binding and notes
  (`data.materials`); `asset check` warns of a closed passage and a cover gap; `asset import` takes a `.gltf` and its
  files. The skill's [SKILL.md](../../tools/mapmaking/skill/SKILL.md) and
  [models page](../../tools/mapmaking/skill/references/models.md) show the commands, held to the parser by
  [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py).

**For agents.** `mapmaker asset set --help`; each answer's `data` as above.

**Checked** by [test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py): a preview writing
nothing, a cell, density, chart method and glow set in one revision with its collision reported, a slot reset and the
method back to auto, nothing to change said, each refusal (an unknown slot, a glow without a slot, a cell without
boxes, a level that is no number or that the file lacks, a density out of range) leaving the revision as it was, and
every command's help.

**Gaps.** A slot's library material is set by the store's record only (the Build does not bind one yet).
