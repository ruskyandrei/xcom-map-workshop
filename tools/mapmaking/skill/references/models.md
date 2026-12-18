# Models: bringing a model made outside the game into the workspace

Read this when a map or a prefab needs a thing the game's pieces don't give and a model of it exists as a file (a
`.glb` exported from Blender or another tool), or when the user hands you one. The workspace keeps its own models,
materials and saved looks in its assets store (`.mapmaker/assets`); nothing here reaches the user's own asset
library, and nothing here places a model in a map.

## The commands

- `mapmaker asset import <file> --preview` reads the file through the editor's checked reader and says what it would
  be: its id, triangles, slots (one for each material its triangles take) and size in metres. It writes nothing.
- `mapmaker asset import <file>` copies it in as a new model (`--name`, `--id`, `--tag`, `--licence` and `--credits`
  give what the file can't say). The workspace keeps its own copy: the original can be moved or deleted afterwards.
- `mapmaker asset show <id>` gives the model's size in tiles (96 game units across), levels (64 up) and storeys
  (three levels) at its size and pivot, its slots, collision and light, each import limit beside what the model comes
  to, its revision, its content digest and each file's SHA-256.
- `mapmaker asset check <id>` checks its files against their hashes, reads the model again with the import's limits
  and makes again what the cache keeps of it where that is missing. Run it after copying a workspace, or when a
  command says an asset is damaged.
- `mapmaker asset list [<words>] [--type model|material|look]` lists the assets, any newer or unreadable ones said.

## What a file must be

A self-contained glTF binary (`.glb`): everything inside the one file, its pictures included. The reader refuses,
naming the node, slot or file and what to do, rather than guessing:

- a `.gltf` with its buffers or pictures beside it: export as glTF Binary (`.glb`);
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
