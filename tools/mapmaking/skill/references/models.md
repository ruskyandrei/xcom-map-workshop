# Models: bringing a model made outside the game into the workspace

Read this when a map or a prefab needs a thing the game's pieces don't give and a model of it exists as a file (a
`.glb` exported from Blender or another tool), or when the user hands you one. The workspace keeps its own models,
materials and saved looks in its assets store (`.mapmaker/assets`), and its builds take their models from there.
The user's own asset library is read with `mapmaker asset list --editor` and `mapmaker asset fetch <id> --editor`, and
a model reaches it only by an offer written on the user's yes (below).

## The commands

- `mapmaker asset import <file> --preview` reads the file through the editor's checked reader and says what it would
  be: its id, triangles, slots (one for each material its triangles take) and size in metres. It writes nothing.
  A `.gltf` comes with its files: `mapmaker asset import <model.gltf>` reads the files of its folder that it names
  (or give its folder, or the `.gltf` and its files one after another); the workspace keeps them under the asset's
  `source/` and builds from one `.glb` made of them.
- `mapmaker asset import <file>` copies it in as a new model (`--name`, `--id`, `--tag`, `--licence` and `--credits`
  give what the file can't say). The workspace keeps its own copy: the original can be moved or deleted afterwards.
- `mapmaker asset show <id>` gives the model's size in tiles (96 game units across), levels (64 up) and storeys
  (three levels) at its size and pivot, its slots (each one's kind as its file reads it and as it is built, its base
  and backs), collision and light, each import limit beside what the model comes to, its revision, its content digest
  and each file's SHA-256.
- `mapmaker asset set <id> --collision boxes --cell 12` (or `--solids <file.json>` for boxes of its own, below; and
  `--density <texels a unit>`, `--charts auto|second|first|split`,
  `--detail <level>|all`, `--glow <slot>=<strength>`, `--backs <slot>=on|off`, `--base <slot>=<base>`,
  `--reset-slot <slot>`, and how it breaks: `--breaks`, below) changes what the model is built as, in a new revision;
  `--preview` says what would change.
  Nothing changes by itself: set a mode, a cell, a level or a base when a check says one would serve better.
- `mapmaker asset check <id>` checks its files against their hashes, reads the model again with the import's limits
  and makes again what the cache keeps of it where that is missing, and says each slot's kind as read and as built,
  warning of a cut-out, glass or backs built otherwise than its file draws them. Run it after copying a workspace, or
  when a command says an asset is damaged.
- `mapmaker asset list [<words>] [--type model|material|look]` lists the assets, any newer or unreadable ones said.

## From Blender

In Blender, select the parts and their `UCX_` or `UBX_` collision helpers in Object Mode.
The editor ships `tools/blender/export_for_workshop.py` and a guide, `Models from Blender.md`.
The script exports temporary copies with modifiers applied, triangles, tangents and an optional lightmap UV set.
It preserves the parts' world positions. Place the model's intended pivot at the scene origin before exporting.
Bake procedural materials to pictures first.

## What a file must be

A self-contained glTF binary (`.glb`), everything inside the one file, its pictures included, or a `.gltf` with the
files it names beside it. The reader refuses, naming the node, slot or file and what to do, rather than guessing:

- a `.gltf` naming a file that is not given, a web address, an absolute, drive or parent path, or two files whose names
  differ only in case: export again with the files beside it, or as glTF Binary (`.glb`);
- skins (an armature) or shape keys: apply them and export the evaluated mesh;
- compressed or sparse geometry, points or lines only, strips and fans, and extensions it can't read: export with
  compression off and the mesh as triangles;
- several scenes and none chosen as the default: export only the scene you mean;
- more than 250,000 triangles (each instance of a reused mesh counted), more than 16 materials, a picture more than
  4,096 pixels a side, or a file over 256 MiB: the message gives the model's number and the limit.

Triangles of no area are dropped and counted, never drawn. The file's metres come in as the game's units: `(x, y, z)`
metres are `(x, z, y) * 64` units, so a model exported with +Y up stands up, a 1 m cube is two thirds of a tile across
and one level high. Size 1 keeps it as exported; a model of the wrong size is fixed in its source file, not by guessing
a scale.

## Reading the answers

`--json` gives one object: `data.facts` (`box` and `size` in game units, `tiles`, `levels`, `storeys`, `triangles`,
`slots`), `data.limits` (`found`, `limit`, `within` for triangles, slots, picture and bytes), `data.digest` (the asset's
content: it changes when its file or its size, pivot, slots, collision or light change, and not when only its name or
tags do), and `revision`. A refusal ends with status `failed`, `data.code` (for example `morph`, `skin`, `external`,
`limit-triangles`) and `data.where`. A damaged asset (its file is not the one its record names) is a `conflict` with
code `damaged`: say so and don't import it again over the top.

## Levels of detail

A file that holds one thing at several levels of detail, its nodes named `<name>_LOD0`, `<name>_LOD1` (or `.lod1`),
is imported building its finest level: the import's note (`detail-levels`) and `mapmaker asset show <id>`'s
`data.detail` list each level with its triangles, and the nodes with no level are built at every level. Another level
is the asset's `detail` (`mapmaker asset set <id> --detail 1`, or `--detail all`); one the file does not name is
refused. Nothing is left out without a note saying so.

## Its materials

Each of the file's materials is a slot, drawn with its own pictures on a game material of the older kind (colour,
normal, one shine and one glow mask). `mapmaker asset import` and `mapmaker asset show <id>` say for each slot
(`data.materials`: each row's `alpha` as the file reads it, `built` as it is built, `base`, `route`, `cutoff`, `backs`,
`bases` that serve it, and its `notes`) what the conversion changes or leaves out:

- **Glow** (`slot-glow`): the game's glow is the colour texture times the glow mask, so where a slot glows its colour
  becomes the glow's hue, lit by the map's light too; the note gives the share that glows and the colours. An
  emission brighter than 1 is clipped (`slot-glow-bright`, with the glow strength that keeps it): `mapmaker asset set
  <id> --glow <slot>=<strength>` sets it, `--reset-slot <slot>` gives the file's own back.
- **Vertex colours** are multiplied into the colour once (`slot-vertex-colour`); faces that share texels and have other
  colours are averaged there (`slot-vertex-colour-shared`). A cut-out's vertex alpha is in its coverage as glTF has
  it (the picture's alpha times it), and a normal picture's scale (glTF's `normalTexture.scale`) is kept.
- **Metal** keeps its colour, with a white highlight and no reflections (`slot-metal`).
- **Its base**, by default: an opaque slot on `PROP_Objects` (or on `PROP_DifEms_Nrm`, lighter, with `--base
  <slot>=PROP_DifEms_Nrm`); a cut-out (alpha mode MASK) on `PROP_DifOpc_Nrm`, cut by its colour picture's alpha at the
  colour's size, its cutoff kept (`slot-cutout`: a cutoff of 0 keeps every texel, one past 1 none, as glTF's does; one
  below 0 is no glTF and the import refuses it); `--base <slot>=PROP_Objects` cuts it by the packed mask instead (at
  most 512 a side) and keeps its glow and its shine texel by texel. A double-sided slot is drawn from its front only
  (`slot-one-sided`) unless `--backs <slot>=on` gives it backs (`slot-backs`: twice its triangles and light).
- **Glass** (BLEND) builds on `PROP_Glass`. It has one tint from the base colour factor, the picture's average
  colour and the mean vertex colour. The game fixes opacity at 0.1, so a shaded pane can be hard to see.
  Picture detail, texture and vertex alpha, normal maps, highlights and glow are lost. Check the slot's read and
  built modes with `mapmaker asset show <id>` and the `slot-glass` warning with `mapmaker asset check <id>`.
  If the pane is a single sheet that needs to show from behind, enable backs. For an opaque surface, bind a
  material made from pictures. This leaves the source file intact.
- **A material from the user's pictures** in place of the file's own: `mapmaker asset set <id> --material
  <slot>=<material>` builds the slot from one of the workspace's materials made from pictures, opaque on
  `PROP_Objects` (`slot-library` says so), and `--material <slot>=file` gives the file's own back
  ([materials from pictures](materials-from-pictures.md)).
- **Left out or drawn otherwise**, each said: the occlusion picture (`slot-occlusion`). When the look matters and the
  slot's base is not offered, fix it in the file (bake the cut-out's leaves as geometry, give a fence real bars) and
  import again.

## Its collision

What a soldier walks into, stands on and takes cover behind is the model's collision, made by its mode:

- **The file's own** (`given`), which an import takes when the file has collision helpers: a node named
  `UBX_<part>_<n>` is a box and `UCX_<part>_<n>` a convex hull for the drawn node `<part>`, never drawn themselves
  (at most 64). A helper of no volume or with no part of that name is named and left out.
- **Filled boxes** (`boxes`), which an import takes otherwise: the cells of a grid of 24 units (12 or 48 can be set)
  that the model's triangles touch, filled inside and joined into boxes. A doorway or passage narrower than a few
  cells can be closed by them (`collision-closed`, a warning that says where); a hollow open through a gap is filled
  only where the flood can't reach (`collision-leak`, a note).
- **A hull round each part** (`hulls`): one convex shape a part (a node of the file, whatever materials it is drawn
  in), which swallows a part's hollows and low steps.
- **Boxes of its own** (`own`): boxes given for it, each where it was asked for.
  `mapmaker asset set <id> --solids <file.json>` (or `mapmaker asset import <file> --solids <file.json>`) reads them
  from a JSON list of
  `{"box": [min X, max X, min Y, max Y, min Z, max Z]}` in game units from the model's pivot at size 1 (X and Y across,
  Z up), with `"turn": <degrees>` for one turned about the up axis through its middle; a kit's file keyed by its
  models' names (`{"<Name>": {"solids": [...]}}`) is read by the model's name, or by `--solids-for <name>`. The
  boxes stay on the mesh when its size or pivot changes, are kept when another mode is set (`--collision own` takes
  them back), and a box turned off a quarter is built as the hull of its corners. A tree's trunk, a gateway's posts and
  lintel, a statue's plinth: give the parts a soldier should meet and leave the rest open. A box that fills a space the
  drawing leaves open is warned of (`collision-own-closed`): a passage there is closed. The user edits the same boxes
  in the asset view's Collision view (My boxes).
- **None** (`none`): scenery walked and seen through.

`mapmaker asset show <id>` gives the collision (`data.collision`: mode, cell, pieces, leaks, closed spaces; its own
boxes in `data.solids`, as `--solids` takes them) and what one
placement at its pivot on a tile corner does to the tiles (`data.tiles`: the tiles it fills, the cover it gives each
way, the tiles a side 32 to 56 units into its tile leaves without cover), from the Build's own tile rule; `mapmaker
asset check <id>` warns of a closed passage and such a cover gap. A different place on the grid, a turn or a scale
change the gaps: the compile and `mapmaker check project <key>` forecast each placement where it stands. A forecast
looks at no more than 131,072 tiles round the collision: one past that (a box given in centimetres or metres for game
units, a model sized a hundred times) is refused at once with both numbers (`limit-forecast-tiles`, an error of
`asset show` and `asset check`, a note of the compile; `check project` skips that placement's forecast, saying why),
and the placement is built as any: check its boxes' sizes. A plant whose
boxes fill it (a cactus, a shrub) is a cover piece: turn it by quarter turns, as [placement](placement.md) says of
every cover piece, and get the natural scatter from where plants stand, not their turn; cacti turned 40 and 120
degrees left tiles beside them with no cover (`mapmaker check cover <key>`: `side-no-cover`). A tree that collides by
its trunk alone turns freely. A doorway the
boxes close wants a finer cell (`mapmaker asset set <id> --cell 12`) or the file's own collision objects; a model that
should be walked through, `--collision none`.

`mapmaker asset show <id>` also says how its lightmap is laid out (`data.mesh`: the method that served, `second` for
the file's second texture coordinates, `first` for its texture's islands or `split`, with why the others could not)
and its vertices with identical corners joined. A file's own unwrap in pieces too thin to light at the asset's light
density (more than a quarter of its surface in charts under 2 texels across) is passed over where its texture's
islands do better, and said where kept (`light-charts-tried`, `light-charts-thin`): its baked light would show
blotches. Export the second unwrap in larger pieces, or raise the density (`mapmaker asset set <id> --density 0.4`).

## Placing a model

A placed model is a made piece of kind `model`: the game draws it in its own textures, on a copy of a plain piece of
the map being built (its donor, which the compiler chooses again at every compile: the record's `from` is only a
hint, so neither a project nor a prefab asks for a map because of a model). A generator places one with `d.model`
(a prefab's with `p.model`); `mapmaker api model` gives both. The asset's id is the one `mapmaker asset list` shows.

<!-- api -->
```python
def generate(ctx):
    d = ctx.doc
    stall = d.model('market-stall', d.x(8), d.y(5), d.z(0), deg=90, tag='stall')
    d.model('market-stall', d.x(12), d.y(5), d.z(0), scale=[-1, 1, 1], tag='stall mirrored')
```

- **Its pivot** is shared by all parts. For a prop that stands on the ground, put its contact point at world
  (0, 0, 0) in Blender or adjust the asset's pivot after import. Check the box relative to that pivot with
  `mapmaker asset show <id>`. The placement puts the pivot at (x, y, z) and turns about it by `deg`.
- **Its size** is the asset's own; `scale=[sx, sy, sz]` is the placement's on top of it, each 0.01 to 100 across. A
  negative factor mirrors that axis (a mirrored stall faces the other way). Each scale is a mesh of its own in the
  build: two placements at one scale share one. A model made at the wrong size is fixed in its source file and
  imported again, not by scaling every placement.
- **Its flags** (`flags={'cover': False}`, `{'floor': True}`) go over the asset's own roles. A model that collides
  with its Floor on is a deck: the build gives the cursor a floor on its top, as on a made floor.
- **In a building** it hides with the floor it stands in, listed by its own box as a made shape is, where it
  collides; `hides=True` lists one whose collision is `none` too (a rug, a sign on a wall).
  `mapmaker check build <key> --only floors` reads the built floor lists.
- **It breaks in battle as its asset says** (below), or stays whole where its asset does. `durability=` (`'default'`,
  `'indestructible'` or 1 to 2147483647 HP) goes over the asset's hit points for that placement; on a model whose
  asset stays whole it does nothing, and the compile and `mapmaker check` warn of it.
- **A refusal names its reason** when the generator runs: an id the workspace has not (with the ids it has), a scale
  out of range, a map with no plain piece to copy it on.
- **A change list** adds one with `model` and changes its asset or scale with `model-set`; `move`, `rotate`, `flags`
  and `delete` work on it as on any made piece (`mapmaker patch apply --help`).

## A model that breaks

A model's asset can break in battle as a game prop does: it takes damage, and at its hit points it goes, leaving
nothing or another model of the workspace as its wreck where it stood, with an effect and a blast if it is given them.

- `mapmaker asset set <id> --breaks nothing --hit-points 60` makes it break leaving nothing (its tiles freed);
  `--breaks wreck=<wreck id>` leaves that model where it stood (`--wreck-offset move=<x>,<y>,<z>`, `turn=<degrees>`,
  `size=<s>`, again for each, place it against the model, pivot on pivot); `--breaks off` makes it stay whole again.
- `--effect <preset>` and `--blast <preset>` name what it shows and sounds as it breaks and its explosion, as the
  game's own props play them; `none` takes one out. Offered: the effects `dust` (shown as Rubble: chunks of rubble
  and the sound of falling stone; `mapmaker asset set <id> --effect rubble` names it too), `metal`, `splinters`,
  `glass`, `sparks` and `fire`, and the blasts `small`, `car` and `large`. `--burns-first on|off` says whether a blast
  burns a turn before it explodes. `mapmaker asset show <id>` says each preset's state (`data.breakPresets`: name,
  label, offered, words); a name the editor does not offer is kept in the record and built without it, and the compile
  says so (`break-preset-waits`).
- **Fire after loading a save.** Car and Large burn first by default. If the model burns before
  exploding, loading a later save can restart the fire and looping sound. The game may replay blast damage.
  Check for `model-burn-replay` with `mapmaker asset check <id>`. To avoid the returning fire use
  `mapmaker asset set <id> --burns-first off`. The model then explodes when it breaks.
- A file can hold the model and its wreck together: its top-level objects named `<name>_wreck` or `<name>_destroyed`
  (any case) beside the others. `mapmaker asset import <file>` then makes both, written together: the model from the
  others, breaking at 90 hit points and leaving the wreck, and its wreck (`<id>-wreck`, named "<name> wreck") from those,
  standing where the file puts it. Its result says so (`data.pair`: the wreck's id and revision, the objects each was
  made from, the model's `breaks`; a `pair` note) and `--preview` says it first. `mapmaker asset import <file> --as-one`
  imports the whole file as one model instead; `--pair` asks for the pair and stops (`no-pair`) on a file holding none.
  Name the wreck's objects so in Blender before exporting: an object below the top level is part of whatever holds it.
- A placement can start the battle already broken: `d.model('<id>', x, y, z, state='destroyed')` in a generator, the
  `model` change's `"state": "destroyed"`, or `{"op": "damage", "target": "added:<id>", "state": "destroyed"}` (and
  `"restore"`) on one placed. It is then built as its asset leaves it: its wreck alone where the model leaves it (no
  blast, effect or sound, nothing left to break; its tiles and cover the wreck's, its top a floor; lit by the bake as
  any model), or nothing where its asset leaves nothing. A model whose asset stays whole is refused with the reason
  (`mapmaker asset set <id> --breaks nothing` or `--breaks wreck=<id>` first). `mapmaker check project <key>` counts it as its wreck, and the
  compile says `model-built-broken`.
- A wreck is built with no baked light of its own: the scene lights it, flat and dark, as the game's alien cover is.
- `--baked-shadow none` makes a breaking model cast no baked shadow, before it breaks or after: as the game's own
  props do, a model that is gone leaves its baked shadow on the ground (`--baked-shadow kept`, the default), which is
  plain to see under a large one that leaves nothing. It is still lit itself. `mapmaker asset show <id>` says which
  (`data.bakedShadow`), and `mapmaker compile <key>`'s note on each placement of it says it casts no baked shadow.
- A wreck is a plain model: it breaks no further (a wreck that breaks is refused, and so is a break on a model that is
  another's wreck), and the build makes it one mesh at each placement's scale.
- `mapmaker asset show <id>` says how it breaks, its hit points, its presets, a blast's reach in tiles, and the tiles
  its wreck leaves (`data.wreckTiles`): a low wreck is a floor units stand on, its edges cover for the tiles beside it.
- A model that breaks into a wreck has its Floor on by default (`data.roles`), the whole model's top a floor as well:
  the game keeps a prop's flags when it swaps its mesh, so its wreck's top is a floor only where the whole model's is,
  as the game's own props that leave a wreck to stand on are made. With a placement's `flags={'floor': False}` neither
  is a floor (built broken, its wreck neither), and a unit's tile on the wreck is the ground's under it.
- A blast hurts soldiers and aliens and breaks what stands in reach: keep a model with one away from where the squad
  starts and from objectives (`mapmaker check project <key>` warns, `model-blast-near`). `mapmaker asset check <id>`
  and the compile's `model-blast` say how far it reaches past the model's sides (`beyond`): the small blast is counted
  from the model's sides (half a tile past its farthest side, from the middle of its collision box at the placement's
  scale), the car's and the large blast's are their own places and radii, so a large model reaches less past its sides
  than a small one with those.
- Its wreck goes with it in a bundle (`mapmaker asset export <id>`); an offer to the user's library carries one model,
  so offer the wreck too (`mapmaker asset import <wreck id> --editor --proposal`): the offer's preview names it.

## What to check

- `mapmaker check project <key>`: its box is its asset's at its scale; it is in the support and doorway lists by
  that box, and in the overlap list by what it collides with (a tree with boxes of its own by its trunk: a crown over
  a wall or another plant is listed only to judge, `overlap-drawn`, so look at it in a picture), and a model whose
  asset the workspace lacks is named (`model-missing`) with the ids it has. Its `models`
  part forecasts each placement's tiles from its collision and warns of a cover gap (`cover-gap`) before any build,
  and of a breaking model's wreck the workspace lacks (`model-wreck-missing`), a slot bound to a material from
  pictures the workspace lacks (`model-slot-material-missing`: the Build builds that slot in its file's own until the
  material is back), a durability on a model that stays whole (`durability-model-whole`) and a blast in reach of the
  squad's start or an objective (`model-blast-near`).
- `mapmaker compile <key>`: the models are captured from the workspace's assets as a Build captures them; the
  compile's notes say which revision each took and how it was cut.
- `mapmaker check cover <key>` on a quick build: a model is judged as one thing over its built collision. A side
  that ends 32 to 56 units into a tile (`cover-gap`) fills that tile, and the tile beyond is too far for cover: move or
  scale the model so its face is within 32 units of a tile line or 56 or more into the tile.
- `mapmaker shots asset <id>` looks at the model before it is placed: the editor's asset view in the Game look from
  the battle camera (the game's own zoom, and near), in the Source look (the file as a glTF viewer draws it: where the
  two differ, the Build changed it, and the Notes of `mapmaker asset show <id>` say how) and in the Collision, Tiles
  and Lightmap views (the charts the Build lays its light on, at the model's density). `--baked` also lights it by a
  Bake preview: the Build's own relight of the model alone on the blank stage, which takes a Build's time once and is
  kept for the same inputs. Its pictures approximate the game's light. The Tiles picture then shows the build's
  own tiles. `--light map` with `--map <map>` takes them under that map's light. A Bake
  preview then bakes the map's sun and indirect sky light on the blank stage. The map's scenery, its shade and its
  lamps stay off the stage.
  `--wreck` also takes the Wreck view of a model that leaves a wreck (`wreck.png`): the wreck where it stands against
  the model by its offset (`mapmaker asset set <id> --wreck-offset turn=<degrees>`), the whole model as an outline, and the
  wreck's tiles and cover on the floor.
  The shot list (`shots.json`) gives each picture's look, view, camera and light. The page opens over a prepared
  map, the blank stage first: a new map's blank base (`mapmaker blank`'s) opens only with its project, so in a
  workspace begun with `mapmaker blank` run `mapmaker prepare CB2_MP_Blank` first; the command says so at once.
- `mapmaker asset show <id>` says what one placement would add to the map on disk and in the game's memory, before
  any build; `mapmaker check size <key>` says what the build's models did add ("Your assets"). Custom textures stay
  in the game's memory all battle.
- `mapmaker build <key>` names the models it was built with (`data.assets`). Every check of that build compares them
  with the workspace's assets: a model, its wreck or a material from pictures changed or deleted since makes the
  build stale (`stale-assets`), and the check says which; build again.
- `mapmaker needs <key>` lists the assets a project places beside its maps; `mapmaker needs <key> --editor` also
  says what the user's library holds of each, with the step for each it lacks.

## The user's models

- `mapmaker asset list --editor [<words>]` lists the user's own library through their editor, only reading there:
  each model's id, name, tags, revision, content digest, size in tiles and storeys, triangles, what one placement adds
  to a map, and what the workspace holds of it (`data.models[].here`: the same model, an older copy of it, another model
  of its id).
- `mapmaker asset fetch <id> --editor` copies one of them into the workspace whole (its record and every file), keeping
  its revision, dates and origin, so its content digest is theirs; `--as <id>` keeps it under another id. It never
  writes over a model of the workspace's own of that id. Place it, check it and build with it as with any model here.
- A project fetched from the user's editor that places their models says so in its needs: `mapmaker fetch` and
  `mapmaker needs <key> --editor` name `mapmaker asset fetch <id> --editor` for each model the workspace lacks.

## Giving a model to the user's library

A map or prefab that places a model of the workspace reaches the user's editor only once their library holds that
very model: `publish`, `put` and `prefab import` refuse it until then (`assets-not-in-library` for one it lacks,
`assets-older-in-library` for one it holds at an older revision than the workspace's), naming the step for each. The
order of work, after the map is checked and built in the workspace:

1. `mapmaker publish <key> --editor` (or `put`, or `prefab import`): its refusal names each model and its step.
2. `mapmaker asset import <id> --editor --proposal` writes a proposal (`data.proposal`, its file under
   `.mapmaker/asset-transfers/model-<id>/proposals`) saying exactly what would be written: a new model, or a new
   revision over the user's revision N that the workspace's copy came from; what differs (`data.differs`: its name
   and tags, every field its content digest covers, such as size, pivot, collision, light, slots and how it breaks,
   its files and their pictures); what a placement adds to a map. Nothing is written there. Tell the user what it
   says.
3. Only on the user's yes for that model: `mapmaker asset import <id> --editor --proposal <reference> --apply`. The
   editor writes it only while their library is as the proposal found it (the same revision, no unsaved changes of it
   in a page), and logs that an agent offered it. A changed library refuses it (`changed-since-review`): preview again.
4. `mapmaker publish <key> --editor`, then with its reference `--apply`, as for any map.

Their model is never written over: one of that id that is another model (`id-taken`) or one they saved since the
workspace took it (`theirs-changed`) stops the offer with nothing written, and `--as <new id>` offers the workspace's
under another id (the workspace keeps a copy under that id: point the map's placements at it, by the generator's
`d.model` or a `model-set` change, before publishing). A model made from a `.gltf` travels with its kept `source/`
files. Offer a model's wreck and the materials its slots name before the model. Each library numbers its own
revisions, so a material that is revision 2 here can be the user's revision 1: an offer names, in what it sends, the
user's revision of each asset their library holds as the workspace does (`reference-as-theirs`, and the proposal's
`record` shows it), a fetch names the workspace's (`reference-as-ours`), and the two are judged one model after. An
offer or a fetch cut short (an answer lost and the library not read back after, `unknown-outcome`; an
answer that came but the library not read back, `not-read-back`) stays under way until
`mapmaker asset recover <id> --editor`, which checks the original library and explains what it found. Use
`--apply` to settle the transfer without sending it again. For `other-library`, point the command at the editor
serving the original assets folder. For `workspace-changed`, review any local edits made after the offer separately.

## Asset packs

To share saved workspace assets without a map or prefab, use `mapmaker asset list` to find IDs. Select each
asset by kind and ID. For example, a model, a material and a saved wall look can travel in one Workshop ZIP.

1. Run `mapmaker asset export --select model/crate --select material/paint --select look/brick --preview --json`.
   Inspect `data.selected`, `data.contents` and `data.zipBytes`. Each row has a revision, byte count and
   `requiredBy` list. Shared materials, wrecks and the materials on wrecks travel once. Missing or damaged
   dependencies stop export. Repair the named asset or remove the selection that needs it.
2. Run `mapmaker asset export --select model/crate --select material/paint --select look/brick --stamp <stamp>
   --out yard.zip`, using `data.stamp` from the preview. If any file or setting changed, preview again. Without
   `--stamp`, export uses the current saved selection. The default file is `<workspace>/bundles/Asset pack.zip`.
3. The user drops the ZIP on the Open window's **Assets** side or uses **Import...**. For a second workspace, run
   `mapmaker asset import yard.zip --preview --json`. Check the conflicts and any game resources in
   `data.plan.gameAssets`, then import as described below. Use `data.imported` for the final IDs. Verify with
   `mapmaker asset check crate`, `mapmaker asset check paint --type material` and
   `mapmaker asset check brick --type look`, substituting those IDs.

The ZIP carries saved settings, model files, retained sources, pictures, licences and credits. The manifest
records sizes and SHA-256s. Game materials and wall meshes still come from the recipient's installation.
Packs can include up to 256 assets counting dependencies, with at most 4,096 ZIP entries and 1 GiB each for
the archive and its expanded contents. Split larger selections. Several wall looks together require an editor
that reads version 2 bundles. A pack with at most one look uses version 1.

## Single assets, prefabs and ZIP imports

- `mapmaker asset export <id> [--out <file>]` writes a model's bundle (default `<workspace>/bundles/<name>.zip`).
  Use `--type material` for a material, `--type look` for a saved look and `--preview` to check first.
  Check `left-out` for missing dependencies. Use `--select` to require a complete pack even for one asset.
- `mapmaker prefab export <prefab> --with-assets` writes a prefab with its models, their wrecks and the materials
  from pictures used by model slots and made surfaces. Check `left-out` for anything missing. Without
  `--with-assets` the JSON references each asset by ID and the recipient needs it in their own library.
- `mapmaker asset import <bundle.zip> --preview` checks a bundle whole and says what each asset is to the workspace
  (`data.plan`): `add`, `same` (nothing written), `reuse` (the same content under another ID here) or
  `conflict` (another asset of its ID here). Without `--preview` it writes all of it together, or
  none. A conflict stops it (`bundle-conflict`, nothing written) until `--keep-both` (the incoming one under a new id,
  `keepAs`, with incoming references updated) or `--replace` (the workspace's next revision of it, the one before
  kept). A larger revision number never decides it. Before replacing a model or picture material, check the
  conflict's `uses.projects` and `uses.prefabs` for affected saved work. For a material, `uses.models` lists the
  models using it, including through their wrecks. Each piece counts once, even with several matching slots or zones.
- A bundle can name materials and models it leaves to the receiving library. If a dependency
  changes during import, the write stops. Check the local files and preview the bundle again.
- A bundle with a path outside itself, a file larger than it may be, cut short or whose digests differ is refused
  whole (`bundle-name`, `bundle-size`, `bundle-zip`, `bundle-digest`) with what to do in `next`; one made by a newer
  editor is `bundle-newer`.

A bundle is for the user to import themselves, or for another workspace. An agent offers its models to the user's
library one at a time, as above (`mapmaker asset import <id> --editor --proposal`), and a prefab with
`mapmaker prefab import <prefab> --editor`: no command offers a whole bundle through the editor.
