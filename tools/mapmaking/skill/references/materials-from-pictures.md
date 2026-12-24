# Materials from your own pictures

A material made from the user's pictures goes where a game material goes on a made piece (a wall's face, its band,
its trim; a floor's or roof's top and underside; a ground shape's top) and on a model's slot. The Build writes its
textures once a map and one instance of the game's `PROP_Objects` master for it, so it draws and lights as the game's
own props do. Use it when no game material has the surface the brief asks for: a painted dado, a local stone, a
signboard's colour.

## Making one

Ask the user for the pictures, or use the ones they gave. A colour picture is enough; a normal map gives it relief,
and a packed mask (red the shine, green the glow, blue the metal) or grey shine, metal and glow pictures give it its
highlights. PNG, JPEG, TGA and 2D DDS are read, at most 4,096 pixels a side.

`mapmaker asset new material <id> --name "<name>" --colour <file> --normal <file> --preview`

says what it would be (each picture as read and as built, the uses it is built for, what it adds to a map at its
sizes and at each smaller one), and writes nothing. Run it again without `--preview` to make it. Then:

- `--repeat <u>[x<v>]` is one repeat in game units, along and up: 192 (two tiles) by default, 96 a tile, 64 a level.
  Measure the pictures against something the brief gives (a brick is about 20 units high, a door 130).
- `--fit-across` makes it repeat along only and fit once across a zone, its foot at the zone's foot: a band such as
  a dado or a skirting.
- `--normal-green directx|opengl` says which way the normal map's green runs. Without it, a name such as `_NormalDX`,
  `_NormalGL` or `_nrm` decides, else DirectX (the game's own). If its bumps look pressed in, it is the other one.
- `--surface stone|brick|plaster|sand|wood|metal|...` gives its physical material: bullet marks and footsteps.
- `--size <n>` caps each texture's longer side (64 to 1,024; the mask 512). A smaller size costs a quarter as much
  memory for each halving: `mapmaker asset show <id> --type material` lists each size's cost.

`mapmaker asset check <id> --type material` reads every picture whole and makes every texture, and
`mapmaker asset set <id> --type material --repeat 128x64` (or a picture given again) changes it in a new revision.
`mapmaker looks material --mine` lists the workspace's materials, each with its revision.

## Naming it

Picture materials replace a zone as a whole. [Ground paint](ground.md#paint-a-ground-patch)
requires the original supported dirt and grass look without a replacement.

On a zone, a material from pictures is `{'asset': <id>, 'revision': <n>}`; the Build takes the revision the
workspace holds and notes a different one.

<!-- api -->
```python
d = ctx.doc
w = d.wall(look, x, y, z, 0, 384, materials={'A': {'asset': 'limewash', 'revision': 1},
                                             'A.band': {'asset': 'blue-dado', 'revision': 1},
                                             'trim': {'asset': 'limewash', 'revision': 1}})
f = d.slab(floor_look, x, y, z + 192, 384, 384, materials={'top': {'asset': 'sandstone', 'revision': 1}})
```

In a project, the change list's `material` operation names one the same way:

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy": {"sha256": "4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5", "revision": 9},
 "operation": "blue-dado", "snap": "off",
 "changes": [
   {"op": "material", "target": "added:00000000-0000-4000-8000-000000000010", "zone": "A.band",
    "material": {"asset": "blue-dado", "revision": 1}}]}
```

On a model's slot: `mapmaker asset set <model> --material <slot>=<id>` builds that slot from it, opaque, and
`--material <slot>=file` gives the file's own back.

## The worked example: a dado

A limewashed wall with a blue tiled dado at its foot. Make the limewash to tile and the dado to run along and fit
once across:

`mapmaker asset new material limewash --name "Limewash" --colour <limewash colour> --normal <limewash normal> --repeat 256 --surface plaster`

`mapmaker asset new material blue-dado --name "Blue dado" --colour <dado colour> --normal <dado normal> --repeat 128x64 --fit-across --surface tile`

Name the limewash on the face (`'A'`) and the dado on its band (`'A.band'`). The band is the first of the face's
slots where the wall's look splits its face at a storey: on the CROWN outside wall it runs from 12 to 192 up a 384
wall, so a dado there is 180 high; a look whose face is one slot has no band (the compile says `zone-empty`), and
then the dado is a second low wall in front of the first, its whole face named. The dado's picture is fitted to the
band's height once, its foot at the wall's foot, and repeats along every 128 units. The wall's end returns in the
band's slot take the band's mapping too, so the dado turns the corner at the band's height.

## In the editor

The user can make one without you: pictures dropped on the editor's view open a draft in its material view at once
(each picture's reading, the normal's green, its repeat, Save). The Open window's Assets side lists them under
Materials. Select a made piece, even a plain one, and choose **Material...** then **Mine**. A model's slot
uses **Choose...** then **Mine**. For both wall faces use `both` in a material change or
`materials={'both': {'asset': 'limewash', 'revision': 1}}` in a generator.
A zone keeps the revision it
named when the material is saved again; its row offers "Update to revision n", and a Build takes the workspace's
revision either way.

A material the user made, or saved again since the workspace offered it, is in their library, not here:
`mapmaker needs <key> --editor` names `mapmaker asset fetch <id> --editor --type material` for each one a map names
that the workspace lacks or holds an older copy of, and that line copies it whole (its record and its pictures, its
revision and content digest theirs), only reading there. `mapmaker asset import <id> --editor --type material --proposal`
offers one of the workspace's to theirs.

For several workspace materials, preview `mapmaker asset export --select material/limewash
--select material/blue-dado --preview --json`. Follow the [asset pack steps](models.md#asset-packs) to
pass on a single ZIP with the pictures, saved settings and credits.

## What to check

- `mapmaker check project <key>` says each zone that names one and each it leaves to its look: a material the
  workspace lacks (`custom-material-missing`: restore it or make it again) is never an error, the zone keeps its
  look's own.
- `mapmaker needs <key>` lists each material from pictures a project names, and whether the workspace holds it.
- `mapmaker build <key>` writes it; `mapmaker check size <key>` gives what it added, once a map however many pieces
  name it, with the zones it went on.
- `mapmaker shots asset <id>` takes it in the editor's material view, on the samples the Build writes it for (a wall
  panel with a band at its foot, a floor slab, a ground patch): the Game look from the battle camera (`game.png`,
  `game-close.png`), near each sample (`wall.png`, `floor.png`, `ground.png`) and the Neutral look (`neutral.png`),
  listed in `shots.json` with its repeat, mapping and weight. `--light map --map <map>` lights it as that map does.
  They are the editor's preview, not the game: look at them before naming it on a map.
- A broken wall keeps the material: it has no damaged twin.
- `mapmaker asset delete <id> --type material` says what names it first, and moves it into the deleted assets.
