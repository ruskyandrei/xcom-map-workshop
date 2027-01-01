# EXP-270 · Lights and emitters after a prop breaks

1 January 2027 · Enemy Within with Long War Rebalance · F-1083 and F-1084

## Why the checkbox is grey

[The group panel](../../tools/viewer/web/groups.js) counts the group's own
breakable props, cover blocks and made walls. A prop with just a light or an
emitter has one eligible member. Even a saved `breakTogether` flag from a
map or prefab cannot make that pair work. [The compiler](../../tools/editor/group_edits.py)
skips lights, effects and sounds before counting members. For a single prop
it records `group-unbreakable`. With two props it can make a valid break
group and silently skip the effects.

The [native writer](../../tools/bake/native_copy.py) uses `AffectedChildren`
to pass damage states between destructibles. A separate effect needs a
one-way action on the prop's `DestroyedEvents`. This distinction matters for
a car that smokes when damaged and loses its headlights only when destroyed.

## What the stock maps use

Read the 152 packages selected by [library_donors](../../tools/viewer/library_donors.py).
For each destructible, friendly destructible and collectible in the persistent
level, walk the effective destroyed list as in [audit_breaking](../../tools/upk/audit_breaking.py).
Count an enabled action only when its effective target is an actor directly
under that level. This excludes empty slots and references to archetypes.
The [earlier survey](../evidence/asset-library-b0-breaking-props-2026-12-18.md)
also counts actions without a placed target and treats collectibles separately.

| Action and target | Links | Distinct targets | Packages |
| --- | ---: | ---: | ---: |
| `ToggleEffect.Emitter` | 1,437 | 1,305 | 88 |
| `ToggleLight.Light` | 23 | 23 | 11 |
| `ToggleSoundCue.Sound` | 501 | 469 | 62 |

- On `LSmallScout_River`, power core `XComCollectible_14` targets `Emitter_4`
  (`P_Power_Core_Persistent`) and `AmbientSound_1`. Navigation computer
  `XComDestructibleActor_74` targets `Emitter_1` (`P_Alien_Hologram_Nav`).
  The nearest emitter to the computer in plan is actually `Emitter_82`.
  Choosing by distance would pick the wrong one.
- On `AlienBase01`, console `XComDestructibleActor_163` targets `Emitter_110`
  directly. It also fires `HoloSmash_033`. The matching Kismet listener
  `SeqEvent_RemoteEvent_2` leads through a boolean and a delay to
  `SeqAct_Toggle_52` on another emitter, `Emitter_95`. Copying a named event
  can reach an existing listener. It does not make a private copy of that script.
- On `URB_Bar`, SUV `XComDestructibleActor_14` targets the live
  `SpotLightToggleable_2`, two beam effects (`Emitter_24` and `Emitter_46`)
  and `AmbientSoundSimple_3`. Its spotlight has nine shadow receivers and
  no lightmap entries. Seven ordinary spots targeted on `CSmallScout_Roadhouse`
  have 16 to 26 lightmap entries each. Switching an actor cannot erase
  lighting already stored in a surface's lightmap (F-182).

## What Build writes

Use the prepared scenes, the [compiler](../../tools/editor/compiler.py) and
`native_split`. Stage foreign pieces with [transplant](../../tools/bake/transplant.py),
run `native_copy.build` without baking, reopen the package and follow each
copy's destroyed actions to the actual level actors. Compare the power core
and computer above, each grouped with its emitter, the core also with its
sound. Translate all by 960 units along X. In separate groups the compile
specifications were identical with the flag on and off.

| Edit | Readback |
| --- | --- |
| Move both original sets on River | Both emitters and the sound keep their identities, move 960 units and remain the action targets. The computer's emitter also has a mission link. |
| Copy both sets on River | The copies still name the originals' `Emitter_4`, `Emitter_1` and `AmbientSound_1`. New actors `Emitter_110`, `Emitter_109` and `AmbientSound_3` are in the level. |
| Put both copies in one break group | The two props link. The emitter and sound targets still point at the originals. |
| Copy both sets into Bar | Staging records all three external references as cut. The final actions have empty targets even with all three new actors present. The names `PowerCore0` and `HoloSmash_002` survive. |
| Copy the SUV with its glass, beams and sound on Bar, adding a recipe spotlight | The body and glass form a car assembly. The body still targets all four original actors. The added spotlight has no link. |

`clone_assembly` remaps references within an assembly. [Effects](../../tools/bake/native_effects.py)
and sounds are made separately. Cross-map staging cuts a prop's references
to other level actors outside its assembly before those actors are placed.
Moving an original effect in place preserves its identity. Moving a linked
set still needs a check of its script and any trigger volumes.

## Controlled comparison

Place two instances of each River pair in the southwest street on Bar.
Keep the original rotations and relative emitter offsets. Use the native
quick build with the map's landings intact. In a private test copy, change
only the two `Emitter` object references in the second pair's existing
`ToggleEffect` actions with [package_edit](../../tools/upk/package_edit.py).
Reopen and verify both references. Leave meshes, lightmaps, other actions
and event names alone.

| Group | Prop and location | Effect | Target at destruction |
| --- | --- | --- | --- |
| A | `XComCollectible_1` at (−1800, −816, 4) | `Emitter_83` | Empty |
| A | `XComDestructibleActor_529` at (−1560, −912, 4) | `Emitter_81` | Empty |
| B | `XComCollectible_2` at (−1032, −816, 4) | `Emitter_84` | `Emitter_84` |
| B | `XComDestructibleActor_530` at (−792, −912, 4) | `Emitter_82` | `Emitter_82` |

In a fresh LWR 3 battle on `URB_Bar_FX270`, all four props started at
110 health. Both consoles showed an amber projection and both cores had
green rays. All four particle components reported `bIsActive=True`. Use
`ExplodeIt 245 1 1000` at each pair and check the wrecks once the blast clears.

- **A, tile (11, 11).** Both props reached zero health. The hologram floated
  over the broken console and the bright green effect remained over the
  core's empty base. Both actions reported `bActivated=True`. Emitters 81
  and 83 were still active. B was intact.
- **B, tile (19, 11).** Both props reached zero health and both actions
  activated. Only wreckage remained. Emitters 82 and 84 disappeared from
  the particle component listing while 81 and 83 were still active.

The action flag alone cannot establish that the target went away. In this
pair of examples, reconnecting the existing actions was sufficient. The
test changed a private package only.

## The stock SUV in the same battle

The first aim on the SUV picked the roof at Z 213. No blast was fired
there. A blast on the pavement at (1487, −337, 64) took the SUV from
500 health to zero. The headlight beam and the pool of light on the
street disappeared. Both beam actions activated and the two beam
components dropped out of the particle list. The light action activated
and `SpotLightToggleable_2.SpotLightComponent_60.bEnabled` changed from
true to false. This checks the map's own wiring. The editor still makes
ordinary static lights.

## What an editor change would need

1. **Keep each copy independent.** Record the source action and target
   identities before staging. Resolve them to the final placed actors
   within each copy or prefab instance. Rebind the copy's own actions
   without changing the source or a shared archetype. Flag ambiguous
   or missing targets. Check named events separately against the destination.
2. **Allow explicit links.** Let a single breakable prop own several effects.
   An effect should stop on destruction without sharing hit points. Reuse
   a matching action once. Where none exists, the writer would need to add
   one while preserving the existing event list, timings, wreck and loot.
   Keep ordinary movement groups and existing projects unchanged.
3. **Handle live lights separately.** The native `ToggleLight` action inverts
   the enabled bit. A second action can turn the light back on. Use a single
   owner for an initially lit target and guard scripted lights. [Recipe lights](../../tools/bake/light_factory.py)
   are static. A switchable light needs a live component and a bake that
   leaves its illumination out of static lightmaps. Check both the point
   and spot classes. On Furies four `PointLightToggleable` actors are
   currently classified as static (F-1084).

Still to test for an implementation are repeated prefab placements,
save and reload, same-map isolation in battle, pre-broken props, sound
shutdown, freshly created actions and lights, and a full lighting bake.
An emissive mesh or a scripted multi-part display needs its own check.
