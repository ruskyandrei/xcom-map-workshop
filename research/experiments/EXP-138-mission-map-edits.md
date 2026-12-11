# EXP-138. What can change for one mission on a shared map?

11 December 2026. **Offline only**, using the LWR v3 lab copy and the editor at `67edb3ac`. Nothing installed or
played. The question is whether a mission's own streamed level can remove the map's fog pods **and** their vapour
for data recovery alone, and what a separate Build of that layout would change. See F-379.

## Which record loads the change?

The game loads a record's streams by its display name ([EXP-10](EXP-10-variant-stream-slot.md)). A map name can
therefore have records with different streams. An additional check in memory used the two landed records of
`LLrgScout_CreepyForest` and an added crash of a large scout. [config_lines](../../tools/editor/build.py) gave
three distinct display names and `recordMissions` of `[[0], [1], ["Crash"]]` under one map name.
[build_record](../../tools/viewer/installs.py) picked each of the three. Adding a **placeholder name** with
[mapsini.add_stream](../../tools/viewer/mapsini.py) to the crash line only, after dropping Long War's levels,
left it on that line alone in all four `rotation_plan` results (beside or replacing, direct or pack).
This checks record selection and rewriting. No package was made for the placeholder.

## Three records on Fast Food

Quick Builds in temporary folders, without the last compression step. Use `URB_FastFood`'s abduction record
and both added EXALT kinds, with their own landings and placed objectives, arrays and reinforcement points
([EXP-127](EXP-127-exalt-kinds-added.md) describes the two donors). Both EXALT levels have a copy. The map's three
fog pods are `XComLevelActor_0`, `_14` and `_16`. The three `P_Alien_Vapor_Constant_Unlit` effects are
`Emitter_98`, `_97` and `_96` respectively. None lists the pod as its carrier. Keep `Emitter_22`, a steam effect
near the last pod. A choice by distance alone would take that steam before the vapour.

1. **Ordinary Build.** Read the package with [read_package](../../tools/viewer/installs.py) and the actors
   listed in each level with [level_actors](../../tools/bake/native_copy.py). The three pods carry
   `MapWorkshopKept` (F-343, F-373) and their vapour carries `Emitter`. Both EXALT levels still have the
   two removals on load (F-328). The one for `deleteme` lets the donor's landing play.
2. **Hand edit in scratch.** On a copy of the built map, use [retag](../../tools/bake/native_spawns.py) with
   [Grower](../../tools/upk/package_grow.py) to give just the six actors the unused tag `MWRecoveryOnly`.
   On a copy of the built `URB_PoliceStation_CNH` level give that tag to its `SeqAct_RemoveActor` that reads
   `FogPod`. Find it by class, tag, reach from `SeqEvent_LevelLoaded` and absence of a direct or linked target
   ([Script](../../tools/upk/audit_missions.py)). Leave the `deleteme` action alone. The other donor,
   `URB_ResearchOutpost_CovExt`, stays as built. This uses the name property on the action in a one-off
   experiment. The editor offers no such edit.
3. **Read back.** Compared export payloads by index. Six changed in the map and one in the data recovery level.
   The map's world data container was byte-identical. No map actor remained tagged `FogPod`, and no actor of
   the streamed levels in these records carried that tag or the new one. Read the removal actions of the levels
   on each record again and match their tags against the map's listed actors.

| Mission | Tags selected by those actions | Of the six | Other map actors matched |
| --- | --- | ---: | ---: |
| Abduction | None | 0 | 0 |
| Data recovery | `deleteme`, `MWRecoveryOnly` | 6 | 10 |
| Covert extraction | `deleteme`, `FogPod` | 0 | 10 |

The ten are the existing `deleteme` matches. The steam matched none. The game's action shuts down an emitter
and tries to hide and destroy a level actor ([EXALT reads, A-R1](../exalt-missions-reads.md)). These are
**matches in files**. A tag is world-wide. Reusing this action on an arbitrary map could lose intended removals,
hit other actors or interfere with another script reading a changed tag.

## Controls with the pieces taken out at Build time

- **Hold the missions fixed.** Make two quick Builds with the same map name and all three missions. Give the
  second six ordinary `deleted` overrides of the above base actors. The records were equal and the intro and
  both mission copies had identical hashes across the two Builds. The map differed. Decode the container with
  [world_grid](../../tools/upk/world_grid.py), compare present elements by tile and mask off the seed bit of the
  static flags. **44 tiles** had different static flags. Of the 541 cover entries before and 532 after, ten were
  present only before, one only after, and two changed at tiles with cover in both. Two tiles gained floor
  entries, `(8,35,0)` and `(19,5,0)`. A change in an entry's presence is independent of any actor renumbering.
- **Separate the layouts.** Make a Build with abduction and covert extraction, and one with data recovery and
  the six deletions. In each keep just its donors' overrides, additions and landing assignments alongside the
  map's own edits. Read back the package hashes, records and level lists. All six actors were listed in the
  first map and absent from the second. The steam was listed in both. Each record streamed the right donor
  copy or neither. These were two ordinary Builds, with no combined installer.

## What is still open

A record can select a change and leave another mission alone. Getting a walk, cover, the initial placement of
units and baked light right is a separate question. The battle can read the stored tiles before its rebuild
(F-157), and a rebuild can erase diagonal cover (F-149). The tag edit alone left those stored tiles unchanged.
Compare both EXALT missions and abduction against the ordinary Builds in the game, at the start, after the
rebuild and on loading a save. Check the landing, pod collision, cover, vapour and the nearby steam. Until then
the tag edit is only a candidate for further tests.
