# Saved looks

A saved look is a made wall's look kept as an asset: everything a wall shows (its base look, what each face shows,
the materials named on its zones, its trims, its body and its mapping) without what each wall keeps of its own (its
size, place, gaps, break pattern, joins and cap dimensions). Give one look to many walls of a map or a prefab
so a building's walls match without naming each zone again. The user sees the same looks on the Open window's
Assets side (Looks) and under Yours in a made wall's look picker.

## Keeping one

Dress one made wall first (its look, `sides`, the `material` operations or a generator's `materials=`), save the
project, then keep its look:

`mapmaker asset new look brick-look --from <key> --piece added:<id> --name "Brick look" --setting Industrial --preview`

says what it would keep, line by line, and writes nothing; run it again without `--preview`. `mapmaker inspect <key>`
lists the map's targets (`added:<id>`); `--prefab <prefab>` takes the wall from a prefab of the workspace's library
instead of a map. `mapmaker asset show brick-look --type look` says it again, with each material it names; a material
made from pictures is named by reference, and one the workspace lacks is warned of.

## Giving it

In a generator, the look stands in place of a wall look: the wall is made in the look's base look, then takes the
look. `sides=` and `materials=` given beside it go over the look's.

Each wall keeps its own [joined cap](pieces.md#a-cap-that-breaks-with-its-wall). A look can change
the trim material on that cap. It never adds, resizes or removes the cap, even if saved from a
capped wall. Use `cap=` on the wall itself to specify one in a generator.

<!-- api -->
```python
d = ctx.doc
brick = ctx.assets.look('brick-look')
d.wall(brick, x, y, z, 0, 384, openings=[dict(x0=96, x1=192, z0=0, z1=200)])
d.wall(brick, x, y + 384, z, 90, 192)
```

What does not fit is said by `mapmaker generate` as a warning and given as near as it can be: a face showing a side
of another look that this wall is too thin for shows the wall's own side there, its zones kept.

In a project, the change list's `apply-look` operation gives the look to made walls. Each keeps its size, place,
gaps, joined cap dimensions and break pattern. A wall whose base look changes becomes a copy of the new
base look's donor.

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy": {"sha256": "4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5", "revision": 9},
 "operation": "brick-hall", "snap": "off",
 "changes": [
   {"op": "apply-look", "targets": ["added:00000000-0000-4000-8000-000000000010",
                                    "added:00000000-0000-4000-8000-000000000011"], "look": "brick-look"}]}
```

Each wall holds its own copy of what the look set: changing or deleting the look later changes no wall, and a map
or prefab passed on needs nothing of the look.

## Passing it on

`mapmaker asset export brick-look --type look` writes a bundle with the look and the materials from pictures
it names. Game assets travel by name. For several looks, preview
`mapmaker asset export --select look/brick-look --select look/dock-look --preview --json` and follow the
[asset pack steps](models.md#asset-packs). The recipient needs a version 2 bundle reader for multiple looks.
`mapmaker asset import <bundle.zip>` takes a ZIP into a workspace. The user imports it on the Open window's Assets
side. To put a look in the user's own library, preview the offer and run the line it gives only on the user's yes.

`mapmaker asset import brick-look --editor --type look --proposal`

The offer carries the look alone: a material from pictures it names that the user's library lacks is warned of, with
the offer that brings it (`mapmaker asset import <material> --editor --type material --proposal`).
