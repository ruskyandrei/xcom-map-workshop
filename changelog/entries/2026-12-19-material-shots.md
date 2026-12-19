### `mapmaker shots asset` takes a material from pictures in the material view

`mapmaker shots asset <id>` now takes a material made from pictures as well as a model
([material_shots.py](../../tools/mapmaking/material_shots.py), dispatched by
[asset_pictures.py](../../tools/mapmaking/asset_pictures.py); `--type model|material` where both kinds share an id):
the editor's material view on its three samples as the Build writes them (a wall panel with a band at its foot, a
floor slab, a ground patch), in the Game look from the battle camera (`game.png`, `game-close.png`), near each sample
(`wall.png`, `floor.png`, `ground.png`, the view's new `closeOn`) and in the Neutral look (`neutral.png`), with
shots.json (each picture's look and camera, the material's repeat, mapping and weight) and a contact sheet.
`--baked` and `--wreck` are a model's and are refused for a material.

The skill's [materials from pictures](../../tools/mapmaking/skill/references/materials-from-pictures.md) says how to
look at one before naming it, what the user does in the editor (a drop opens the material view; Mine in the picker;
"Update to revision n"), and that a band's end returns turn the corner with it. The contracts' section 27i
([editor-contracts.md](../../research/editor-contracts.md)) writes down stage L4b's routes, the material view, the
Assets side's materials, Mine and a slot's binding; [ARCHITECTURE.md](../../ARCHITECTURE.md) gains the new modules'
rows.

Checked with the mapmaking suite's `test_asset_pictures` (the parser's `--type`, the six pictures, a model's options
refused, a material's id sent to the material view) and `test_skill_texts`; the command's page steps run in the
`material-view` browser check on a test server (opened, made ready, a picture from the battle camera and one near the
wall). Not run through a workspace of its own: its server and the page steps are those the model's pictures use.

Agent use: `mapmaker shots asset --help` says it; an agent takes the pictures and reads shots.json.
