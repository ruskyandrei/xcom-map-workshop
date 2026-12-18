# Asset library A5: a fracturing piece's `DestroyedMaterials`

Read on 18 December 2026 from `<LWR install>` (the settings' game install, Long War Rebalance) by
[`tools/upk/audit_destroyed.py`](../../tools/upk/audit_destroyed.py), a research tool that does not ship:

```
python -B tools/upk/audit_destroyed.py --out <scratch folder> --jobs 10
```

It reads the 152 base maps and streams the install's map list names that Firaxis cooked (as L0's audits) in about 10
seconds and writes `destroyed.json`, kept here as
[asset-library-a5-destroyed-materials-2026-12-18.json](asset-library-a5-destroyed-materials-2026-12-18.json). Names,
counts and sizes only. The game's code was read in a copy of the game's executable kept in the lab folder (`<lab>`),
read-only, with the disassembler helpers in `tools/re`; nothing was run in the game. Findings F-590 to F-593 in the
[register](../findings-register.md); the plan's audit A5.

## Who declares, writes and reads it

- **Declared** on `Engine.FracturedBaseComponent` (Enemy Within's engine adds it, the stock engine has none), an
  array of material references, beside the bit flags `bUseVertexColorDestruction` (1), `bPreventChunkRemoval` (2),
  `bRequiresVertexColorInit` (4) and `bUsesDestroyedMaterials` (8) and the arrays `VisibleFragments`,
  `EditorPaintedVisibleFragments` and `DestroyedChunks` (read from the script packages' property chain:
  `tools/upk/schema.py`). In chain order it lies at the component's +0x334 (its count at +0x338), between
  `DestroyedChunks` (+0x328, the place `research/native/frac-hold.md` found) and `NumResourceIndices`.
- **Saved** only by `FracturedStaticMeshComponent`s: no other class of the 152 packages saves it. 1,328 placed
  components save one (828 of `XComDecoFracLevelActor`, 500 of `XComFracLevelActor`), 123 more take one from their
  archetype, and 89 archetypes (prefabs' pieces, not placed) save one.
- **Switched on** by the component's `bUsesDestroyedMaterials`: on in the class default of
  `XComDecoFracLevelActor`'s component (with `bUseVertexColorDestruction`), off in `XComFracLevelActor`'s and the
  engine's. Placed: all 959 deco pieces have it on (916 with a list); of 2,639 plain fracturing pieces, 535 save it on
  (all with a list). 43 components have it on with no list.
- **Read in the battle** (measured in the code): the component's `GetMaterial(slot)` (its vtable's +0x2C0, at
  `0x00450EB0` in the copy read; the one-argument call the renderer makes, its +0x22C, jumps there) returns
  `DestroyedMaterials[slot]` when `bUsesDestroyedMaterials` is on, the slot is inside the list, the list's entry is set
  and **any fragment is hidden** (its fragment count, +0x318, differs from its visible count, +0x31C, which counts the
  set entries of `VisibleFragments`). Otherwise it returns the component's `Materials[slot]`, else the mesh's own
  material for that element (the engine's `UStaticMeshComponent::GetMaterial`). So at the first break every slot of
  the whole piece swaps to its destroyed material where it has one; a slot without one keeps its intact material. The
  piece is attached again after a break (frac-hold.md), which makes the renderer ask again.
- **Written by the editor**, not by the battle (inferred: medium). One function (`0x00850950`) empties the list and
  makes it again element by element: for an element whose material has a static switch `Damaged`, it finds
  `<material>_Destroyed` beside it (or makes a `MaterialInstanceConstant` of that name, parented to the material, with
  `Damaged` switched on); a material already named `_Destroyed` is kept; one without the switch gives the material
  itself where it is an instance (none for a `Material`). When the engine says it can't make objects (a cooked game)
  it logs "Incorrect destruction materials ... Unable to recreate" and leaves the list empty. Its one caller walks every
  fracturing component and actor (it also resets each actor's health); nothing in the executable's code or tables
  points at that caller, so in the battle it is not reached. A second function (`0x00A812A0`, no caller found) clears
  two object flags on each listed material: editor upkeep.
- **The scripts** neither read nor write it: the decompiled `XComGame` scripts name only the class default above.

## What the game's own maps hold

Over the 3,599 placed fracturing components (their slots counted by element, as `GetMaterial` reads them):

| A slot's destroyed material | Slots | All on components with the flag on |
| --- | --- | --- |
| A **twin**: the intact material's name with `_Destroyed`, in the same group, an instance whose parent is the intact one, with `Damaged` switched on | 4,209 | yes |
| The **same** object as the intact one | 1,390 | yes |
| **Another** material | 20 | yes |
| **None** | 3,986 | 195 on |

- Every twin (229 distinct ones, all `MaterialInstanceConstant`, 221 with a permutation of their own) is a child of its
  intact material with `Damaged` on: BLDG_Enterable (102), BLDG_Accessories (67), BLDG_Floors (45) and a few PROP
  bases. 222 of them serve one intact material, 7 serve two.
- "The same" is the rule for what has no `Damaged` switch: the inside faces' destruction material
  (`GEN_MaterialParents.Destruction.Building_Fracturable_InteriorFaces`, 1,097 slots, its own destroyed material), and
  PROP_* instances (PROP_DifOpc_Nrm 100, PROP_DifEms_Nrm 69, PROP_Objects 59). "Another" is 20 slots of the commercial
  column's core, whose list names its column material where the mesh's slot draws the destruction master.
- By the intact material's root: BLDG_Enterable 2,584 twins, 10 the same, 99 none; BLDG_Accessories 1,287, 1, 32;
  BLDG_Floors 338, 7, 16. Glass (`M_Glass_Breakable`, 585), every ALIEN base (1,750 in all), VEH_Objects (49) and the
  alien machinery masters have none.
- **The list's length.** As long as the mesh's elements on 1,415 components; one shorter on 122 (always the last
  element left out); none on 2,062. No list is longer.
- 44 of the 152 maps hold a list; the other 108 (UFOs, the alien base, open country) have none.

## What the editor's Build writes today

From the code (read, not built): a made wall, floor or roof is a clone of its donor's actor
(`native_copy.clone_assembly`), and `frac_walls.add_walls` writes its mesh, columns, light and paint but never touches
`DestroyedMaterials`, so the copy keeps its donor's list and its donor's `bUsesDestroyedMaterials`. A made wall in a
look of the donor's own slots therefore swaps at its first break to the donor's `_Destroyed` twins, as the game's own
walls do. A face that shows another look's side has that look's slots appended to `Materials` only
(`wall_faces.materials_list`): those slots lie past the donor's list and keep their intact material after a break.
EXP-110 saw exactly that: the wall broke with both faces keeping their look round the break. A ground shape or made
shape is a plain `StaticMeshComponent`, which has no such list.

**The hazard this sets for a material by name.** If a Build put a named material in `Materials[slot]` and left the
donor's list as it is, that slot would show the named material until the first break and the donor's twin after it:
the wall would change its look at the first grenade. The recommendation below avoids it; the trial (EXP-193) builds
the hazard beside it on purpose.

## What a break shows with no destroyed material

The intact material (the code's fallback, above): the slot looks after the break as it did before, round the hole
and the inside faces the hole shows. What a twin adds is its `Damaged` permutation: on BLDG_Enterable that blends in
`Damage_Diffuse` and `Damage_Normal` by the base texture's alpha (L0's A7). Whether the vertex colours the game paints
round broken fragments (`bUseVertexColorDestruction`) confine that damage to the break's surroundings was not read
here (inferred from the flags' names and frac-hold.md; the slice of the twin's program would say).

## Recommendation for a made piece's slot given a material by name (stage M2's Build)

Write the slot's entry of `DestroyedMaterials` with it, always (never leave the donor's):

1. the material's own twin where the game's maps give it one (the material index's `twin`, from the uses on
   fracturing components): the same look with `Damaged` on, as the game's walls break;
2. otherwise none (the list's entry empty, the list grown to the slot with empty entries): the material is kept after a
   break, as "the same" does in the game's maps (both draw the intact material; none brings nothing more into the map).

The list stays at least as long as the slots it names. The component's `bUsesDestroyedMaterials` stays its donor's. A
twin is a material by name like any other: found and brought by the same rule (`tools/bake/material_source.py`).

## On plain Enemy Within

Everything here is of the Firaxis maps, which Long War Rebalance does not change, and of a copy of the game's
executable (its asserts name Firaxis's Enemy Within build). The class default that switches the list on is in
`XComGame.upk`, which Long War Rebalance replaces: read from the install's, and the same in the lab's decompiled
scripts and in the class's source kept with the lab's UDK reference (`bUsesDestroyedMaterials=true` and
`bUseVertexColorDestruction=true` on `XComDecoFracLevelActor`'s component), so nothing here looks Long War's own. A
plain install would need its `XComGame.upk` default and its executable's `GetMaterial` read the same way
(`audit_destroyed.py` reads the default).
